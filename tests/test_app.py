import os,tempfile
os.environ['DATABASE_URL']='sqlite:///'+tempfile.mktemp(suffix='.db')
from fastapi.testclient import TestClient
from app import app
from model import score,metrics
c=TestClient(app)
def account(email):
    d={'email':email,'password':'test-password'}; assert c.post('/api/register',json=d).status_code==200
    return {'Authorization':'Bearer '+c.post('/api/login',json=d).json()['token']}
def test_model():
    assert score([90000,2,1,1,10,1500])>score([300,12,0,0,1,2]);assert metrics['test_rows']==1500

def test_flow():
    a=account('a@example.com');b=account('b@example.com');assert c.get('/api/transactions').status_code==401
    t=c.post('/api/transactions',headers=a,json={'merchant':'Demo','amount':90000,'hour':2,'foreign':True,'new_device':True,'velocity':10,'distance':1500}).json()
    assert c.get('/api/transactions',headers=b).json()==[]
    assert c.patch('/api/transactions/'+t['id'],headers=b,json={'status':'confirmed'}).status_code==404
    assert c.patch('/api/transactions/'+t['id'],headers=a,json={'status':'confirmed'}).json()['status']=='confirmed'
    assert c.post('/api/simulate?count=3',headers=a).status_code==200
    assert len(c.get('/api/transactions',headers=a).json())==4
    assert 'Demo' in c.get('/api/export',headers=a).text
    assert c.post('/api/logout',headers=a).status_code==200
    assert c.get('/api/transactions',headers=a).status_code==401

def test_import():
    a=account('csv@example.com');data=b'merchant,amount,hour,foreign,new_device,velocity,distance\nCafe,200,12,false,false,1,2\n'
    assert c.post('/api/import',headers=a,files={'file':('sample.csv',data)}).json()['created']==1
    assert c.post('/api/import',headers=a,files={'file':('bad.csv',b'bad\n1')}).status_code==422
