import os,csv,io,random,uuid
from datetime import datetime,timezone
from fastapi import FastAPI,HTTPException,Depends,Header,Response,UploadFile,File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from sqlalchemy import create_engine,Column,String,Float,Integer,Boolean,select
from sqlalchemy.orm import declarative_base,sessionmaker
from model import score,metrics
from pathlib import Path
import hashlib,hmac,secrets
engine=create_engine(os.getenv('DATABASE_URL','sqlite:///./fraudlens.db'))
Session=sessionmaker(bind=engine); Base=declarative_base()
class User(Base):
    __tablename__='users'; id=Column(String,primary_key=True); email=Column(String,unique=True); password=Column(String); token=Column(String,unique=True)
class Tx(Base):
    __tablename__='transactions'; id=Column(String,primary_key=True); owner=Column(String,index=True); merchant=Column(String); amount=Column(Float); hour=Column(Integer); foreign=Column(Boolean); new_device=Column(Boolean); velocity=Column(Integer); distance=Column(Float); risk=Column(Float); status=Column(String); created=Column(String)
Base.metadata.create_all(engine)
app=FastAPI(title='FraudLens API')
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=200); password:str=Field(min_length=8,max_length=128)
class Transaction(BaseModel):
    merchant:str=Field(min_length=1,max_length=100); amount:float=Field(gt=0,le=10000000); hour:int=Field(ge=0,le=23); foreign:bool=False; new_device:bool=False; velocity:int=Field(ge=0,le=100); distance:float=Field(ge=0,le=20000)
class Review(BaseModel):
    status:str

def db():
    with Session() as s: yield s

def password_hash(p,salt): return hashlib.pbkdf2_hmac('sha256',p.encode(),salt.encode(),300000).hex()
def auth(authorization:str=Header(default=''),s=Depends(db)):
    token=authorization.removeprefix('Bearer ')
    u=s.scalar(select(User).where(User.token==hashlib.sha256(token.encode()).hexdigest())) if token else None
    if not u: raise HTTPException(401,'Sign in required')
    return u.id
@app.post('/api/register')
def register(c:Credentials,s=Depends(db)):
    email=c.email.strip().lower()
    if '@' not in email: raise HTTPException(422,'Invalid email')
    if s.scalar(select(User).where(User.email==email)): raise HTTPException(409,'Account exists')
    salt=secrets.token_hex(16); s.add(User(id=str(uuid.uuid4()),email=email,password=salt+':'+password_hash(c.password,salt))); s.commit(); return {'ok':True}
@app.post('/api/login')
def login(c:Credentials,s=Depends(db)):
    u=s.scalar(select(User).where(User.email==c.email.strip().lower()))
    if not u or not hmac.compare_digest(u.password.split(':')[1],password_hash(c.password,u.password.split(':')[0])): raise HTTPException(401,'Invalid credentials')
    token=secrets.token_urlsafe(32); u.token=hashlib.sha256(token.encode()).hexdigest(); s.commit(); return {'token':token}
@app.post('/api/logout')
def logout(owner=Depends(auth),s=Depends(db)):
    s.get(User,owner).token=None; s.commit(); return {'ok':True}
def serialize(t): return {c.name:getattr(t,c.name) for c in Tx.__table__.columns if c.name!='owner'}
def insert(t,owner,s):
    risk=score([t.amount,t.hour,int(t.foreign),int(t.new_device),t.velocity,t.distance]); row=Tx(id=str(uuid.uuid4()),owner=owner,**t.model_dump(),risk=risk,status='pending' if risk>=50 else 'clear',created=datetime.now(timezone.utc).isoformat()); s.add(row); return row
@app.get('/api/transactions')
def transactions(owner=Depends(auth),s=Depends(db)):
    return [serialize(t) for t in s.scalars(select(Tx).where(Tx.owner==owner).order_by(Tx.created.desc()).limit(2000))]
@app.post('/api/transactions')
def create(t:Transaction,owner=Depends(auth),s=Depends(db)):
    row=insert(t,owner,s); s.commit(); return serialize(row)
@app.post('/api/simulate')
def simulate(count:int=10,owner=Depends(auth),s=Depends(db)):
    if not 1<=count<=100: raise HTTPException(422,'Count must be 1–100')
    for _ in range(count):
        unusual=random.random()<.3
        insert(Transaction(merchant=random.choice(['Metro Market','Orbit Travel','Nova Electronics','City Cafe','Swift Transfer']),amount=random.randint(18000,95000) if unusual else random.randint(100,5000),hour=random.randint(0,4) if unusual else random.randint(8,22),foreign=unusual,new_device=unusual,velocity=random.randint(5,12) if unusual else random.randint(0,3),distance=random.randint(300,1800) if unusual else random.randint(0,40)),owner,s)
    s.commit(); return {'created':count}
@app.patch('/api/transactions/{id}')
def review(id:str,r:Review,owner=Depends(auth),s=Depends(db)):
    t=s.get(Tx,id)
    if not t or t.owner!=owner: raise HTTPException(404,'Not found')
    if r.status not in ['pending','clear','confirmed']: raise HTTPException(422,'Invalid status')
    t.status=r.status;s.commit();return serialize(t)
@app.get('/api/model')
def model_info(owner=Depends(auth)): return metrics
@app.post('/api/import')
async def upload(file:UploadFile=File(...),owner=Depends(auth),s=Depends(db)):
    raw=await file.read(1000001)
    if len(raw)>1000000: raise HTTPException(413,'File too large')
    try:
        rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        if not 1<=len(rows)<=1000: raise ValueError('Expected 1–1000 rows')
        for row in rows: insert(Transaction(**row),owner,s)
    except (ValueError,TypeError) as e: raise HTTPException(422,str(e))
    s.commit();return {'created':len(rows)}
@app.get('/api/export')
def export(owner=Depends(auth),s=Depends(db)):
    out=io.StringIO(); fields=[c.name for c in Tx.__table__.columns if c.name!='owner']; w=csv.DictWriter(out,fieldnames=fields);w.writeheader()
    for t in s.scalars(select(Tx).where(Tx.owner==owner)):
        row=serialize(t)
        if row['merchant'].lstrip().startswith(('=','+','-','@')): row['merchant']="'"+row['merchant']
        w.writerow(row)
    return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=fraudlens.csv'})
@app.get('/health')
def health(): return {'status':'ok'}
app.mount('/',StaticFiles(directory=Path(__file__).parent/'static',html=True),name='static')
