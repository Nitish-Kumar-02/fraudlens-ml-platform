import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, average_precision_score

def dataset(n=6000, seed=42):
    r=np.random.default_rng(seed)
    x=np.column_stack([r.lognormal(7,1.5,n),r.integers(0,24,n),r.binomial(1,.12,n),r.binomial(1,.18,n),r.poisson(2,n),r.exponential(80,n)])
    z=-5+1.2*(x[:,0]>15000)+1.4*(x[:,1]<5)+2*x[:,2]+1.5*x[:,3]+.35*x[:,4]+.002*x[:,5]
    y=r.binomial(1,1/(1+np.exp(-z)))
    return x,y
x,y=dataset(); a,b,c,d=train_test_split(x,y,test_size=.25,random_state=42,stratify=y)
model=RandomForestClassifier(n_estimators=100,min_samples_leaf=12,random_state=42,n_jobs=1).fit(a,c)
p=model.predict_proba(b)[:,1]
metrics={'roc_auc':round(float(roc_auc_score(d,p)),3),'average_precision':round(float(average_precision_score(d,p)),3),'test_rows':len(d),'prevalence':round(float(d.mean()),3)}
def score(features): return round(float(model.predict_proba([features])[0,1])*100,1)
