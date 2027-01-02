import pyreadstat
import os; os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,warnings,numpy as np,pandas as pd
from scipy.stats import t as T
warnings.filterwarnings('ignore'); R=lambda n,c:pyreadstat.read_xport(f'data/nhanes/{n}.xpt',usecols=c)[0][c]; K=4
LOW={'500':'5C','1K1':'1K1','2K':'2K','3K':'3K'}; HIGH={'4K':'4K','6K':'6K','8K':'8K'}
def survey(demo,aux,wt,lo,hi,extra=None):   # closed answers are requested for the pilot only
    a=pd.read_sas(f'data/nhanes/{demo}.xpt')[['SEQN','RIDAGEYR','RIAGENDR','SDMVSTRA','SDMVPSU',wt]].merge(pd.read_sas(f'data/nhanes/{aux}.xpt'),on='SEQN')
    if extra: a=a.merge(R(*extra),on='SEQN')
    a=a[a.RIDAGEYR.between(lo,hi)&(a[wt]>0)].copy()
    th=lambda s:s.replace(888,np.nan).mask(lambda z:z==666,125)
    def pta(e,F,skip): return pd.concat([th(a[f'AUXR{r}{e}']).combine_first(th(a[f'AUXU{h}{e}'])) for h,r in F.items()],axis=1).mean(axis=1,skipna=skip)
    for e in 'RL': a['p'+e]=pta(e,LOW,False); a['h'+e]=pta(e,HIGH,True)
    a=a.dropna(subset=['pR','pL']); better_r=(a.pR<=a.pL)
    a['l']=np.where(better_r,a.pR,a.pL); a['h']=np.where(better_r,a.pL,a.pR); a['hl']=np.where(better_r,a.hR,a.hL); a['hh']=np.where(better_r,a.hL,a.hR)
    a['hl']=a.hl.fillna(a.l); a['hh']=a.hh.fillna(a.h); g=lambda p:np.clip(1.5*(p-25),0,100)/15
    a['B']=g(a.l); a['W']=g(a.h); a['w']=a[wt]/a[wt].mean(); a['ag']=(a.RIDAGEYR-45)/10; a['sex']=(a.RIAGENDR==1)*1.; return a.reset_index(drop=True)
pos=lambda v,k:np.maximum(v-k,0)
def cols(d,kind):
    I=(5*d.B+d.W)/6; J=(5*d.l+d.h)/60; H=(5*d.hl+d.hh)/60
    if kind=='planned': return [np.minimum(d.l,25)/10,d.B,d.W]
    s=[I,pos(I,.25),pos(I,1),pos(I,3)]
    if kind=='index only': return s+[d.W]
    return s+[np.minimum(J,2.5),np.minimum(J,1.0),H,pos(H,3),d.W]
def design(d,kind,old): return np.column_stack(([d.ag,d.sex] if old else [d.ag,d.ag**2,d.sex])+cols(d,kind)).astype(float)
def fit(X,L,d,it=12):
    n,p=X.shape; w=d.w.values; cl=pd.factorize(d.SDMVSTRA*10+d.SDMVPSU)[0]; st=d.SDMVSTRA.values; q=K+p; b=np.zeros(q); b[:K]=[-1,-2,-3,-4]
    Y=(L[:,None]>np.arange(K)).astype(float)
    for _ in range(it):
        P=1/(1+np.exp(-(X@b[K:])[:,None]-b[:K])); r=w[:,None]*(Y-P); v=w[:,None]*P*(1-P); g=np.r_[r.sum(0),X.T@r.sum(1)]
        H=np.zeros((q,q)); H[:K,:K]=np.diag(v.sum(0)); H[:K,K:]=v.T@X; H[K:,:K]=H[:K,K:].T; H[K:,K:]=(X*v.sum(1)[:,None]).T@X; H+=1e-5*np.eye(q); b=b+np.clip(np.linalg.solve(H,g-1e-5*b),-3,3)
    S=np.c_[r,X*r.sum(1)[:,None]]; U=np.zeros((cl.max()+1,q)); np.add.at(U,cl,S); h=np.zeros(cl.max()+1); h[cl]=st; M=0
    for k in np.unique(h): u=U[h==k]; n_=len(u); M=M+(n_/(n_-1)*(u-u.mean(0)).T@(u-u.mean(0)) if n_>1 else 0)
    Hi=np.linalg.inv(H); return b,Hi@M@Hi
def contrast(b,V,kind):
    c=np.zeros(len(b)); c[-1]=5 if kind=='planned' else 1
    if kind=='planned': c[-2]=-1
    return c@b,c@V@c
G=survey('DEMO_G','AUX_G','WTMEC2YR',20,69,('AUQ_G',['SEQN','AUQ110','AUQ191','AUQ136'])); G=G[G.AUQ110.between(1,5)].reset_index(drop=True); LG=(5-G.AUQ110).astype(int).values

def Xs(d,s0,old,extra=()):   # spline of the index at candidate share s0, plus the worse ear
    I=(1-s0)*d.B+s0*d.W; return np.column_stack(list(extra)+([d.ag,d.sex] if old else [d.ag,d.ag**2,d.sex])+[I,pos(I,.25),pos(I,1),pos(I,3),d.W]).astype(float)
def z(X,L,d,it=10): b,V=fit(X,L,d,it); return b[-1],V[-1,-1]
if sys.argv[1]=='pilot':
    nodev=(pd.read_sas('data/nhanes/AUQ_G.xpt').set_index('SEQN').AUQ146.reindex(G.SEQN)!=1).values
    tin=(G.AUQ191==1).astype(float); inf=(G.AUQ136==1).astype(float); cr=T.ppf(.975,17)
    for nm,ex in [('tinnitus',[tin]),('infections',[inf]),('both',[tin,inf])]: c,v=z(Xs(G,1/6,False,ex),LG,G); print('index test with',nm,'t=%.2f'%(c/v**.5))
    H=G[nodev].reset_index(drop=True); c,v=z(Xs(H,1/6,False),LG[nodev],H); print('no device users n',len(H),'t=%.2f'%(c/v**.5))
    for j in range(4):
        y=np.where(LG>j,4,0); pass
    grid=np.arange(0,1.001,.02); t=np.array([(lambda r:r[0]/r[1]**.5)(z(Xs(G,s0,False),LG,G)) for s0 in grid]); ok=np.abs(t)<cr
    print('pilot shares kept at 95%:',np.round(grid[ok],2)); print('t at 0,.1,.16,.3,.5,.7,.9,1:',np.round(np.interp([0,.1,.1667,.3,.5,.7,.9,1],grid,t),2)); raise SystemExit
truth,share,seed,N=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); rng=np.random.default_rng(seed)
def effect(d):
    I=(1-share)*d.B+share*d.W; return {'linear':[I],'pilotcurve':[I,pos(I,.25),pos(I,1),pos(I,3)]}[truth]
base=lambda d:[np.minimum(d.ag,2.4),np.minimum(d.ag,2.4)**2,d.sex]; b0,_=fit(np.column_stack(base(G)+effect(G)).astype(float),LG,G,15)
S=[survey('DEMO_I','AUX_I','WTMEC2YR',20,69),survey('P_DEMO','P_AUX','WTMECPRP',70,150)]; eta=[np.column_stack(base(d)+effect(d)).astype(float)@b0[K:] for d in S]; cr=T.ppf(.975,40); cand=[.35,.5]; A=[[Xs(d,s0,i==1) for i,d in enumerate(S)] for s0 in cand]; n=np.zeros(2)
for _ in range(N):
    L=[]
    for i,d in enumerate(S):
        cl=pd.factorize(d.SDMVSTRA*10+d.SDMVPSU)[0]; e=eta[i]+rng.normal(0,.2,cl.max()+1)[cl]; u=rng.logistic(size=len(d)); L.append(sum((b0[j]+e>u).astype(int) for j in range(K)))
    for m,X in enumerate(A):
        (c1,v1),(c2,v2)=[z(X[i],L[i],S[i],9) for i in (0,1)]; n[m]+=(c1/v1+c2/v2)/(1/v1+1/v2)**.5<-cr
print(truth,'true 5:1; chance of ruling out a share of',dict(zip(cand,n/N)))
