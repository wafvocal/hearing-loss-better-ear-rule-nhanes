import os; os.environ["OPENBLAS_NUM_THREADS"]="1"
import pyreadstat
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


def robust_fit(X,L,d,it=30):      # Newton steps with step halving; stops when the score is flat
    n,p=X.shape; w=d.w.values; cl=pd.factorize(d.SDMVSTRA*10+d.SDMVPSU)[0]; st=d.SDMVSTRA.values; q=K+p; sc=np.r_[np.ones(K),X.std(0)]; Xs_=X/sc[K:]
    Y=(L[:,None]>np.arange(K)).astype(float); m=(w[:,None]*Y).sum(0)/w.sum(); b=np.zeros(q); b[:K]=np.log(m/(1-m)); R=np.r_[np.zeros(K),np.full(p,1e-3)]
    ll=lambda b:(w[:,None]*(Y*(E:=(Xs_@b[K:])[:,None]+b[:K])-np.logaddexp(0,E))).sum()-.5*(R*b*b).sum(); cur=ll(b)
    for _ in range(it):
        P=1/(1+np.exp(-(Xs_@b[K:])[:,None]-b[:K])); r=w[:,None]*(Y-P); v=w[:,None]*P*(1-P); g=np.r_[r.sum(0),Xs_.T@r.sum(1)]-R*b
        H=np.zeros((q,q)); H[:K,:K]=np.diag(v.sum(0)); H[:K,K:]=v.T@Xs_; H[K:,:K]=H[:K,K:].T; H[K:,K:]=(Xs_*v.sum(1)[:,None]).T@Xs_; H+=np.diag(R)+1e-9*np.eye(q); step=np.linalg.solve(H,g); a_=1.
        while a_>1e-4 and ll(b+a_*step)<cur: a_/=2
        b=b+a_*step; new=ll(b)
        if new-cur<1e-6: break
        cur=new
    S=np.c_[r,Xs_*r.sum(1)[:,None]]; U=np.zeros((cl.max()+1,q)); np.add.at(U,cl,S); h=np.zeros(cl.max()+1); h[cl]=st; M=0
    for k in np.unique(h): u=U[h==k]; n_=len(u); M=M+(n_/(n_-1)*(u-u.mean(0)).T@(u-u.mean(0)) if n_>1 else 0)
    Hi=np.linalg.inv(H); return b/sc,(Hi@M@Hi)/np.outer(sc,sc),-2*cur
BANDS=[(10,20),(20,30),(30,45),(45,120)]; seg=lambda p:[(np.clip(p,a,b)-a)/10 for a,b in BANDS]
def null_terms(d,s0=1/6,ear=True,index=True):   # every column keeps the two ears at the ratio (1-s0):s0
    out=[]
    if ear: out+=[(1-s0)*u+s0*v for u,v in zip(seg(d.l),seg(d.h))]
    if index: I=(1-s0)*d.B+s0*d.W; out+=[I,pos(I,.25),pos(I,1),pos(I,3)]
    return out
EXTRA={'W':lambda d:d.W,'dB':lambda d:np.maximum(d.h-10,0)/10}
def mat(d,old,s0=1/6,extra='dB',**k): return np.column_stack(([d.ag,d.sex] if old else [d.ag,d.ag**2,d.sex])+null_terms(d,s0,**k)+([EXTRA[extra](d)] if extra else [])).astype(float)
MODELS={'index|W':dict(ear=False,extra='W'),'both|W':dict(extra='W'),'both|dB':dict(extra='dB'),'ear|dB':dict(index=False,extra='dB')}
if sys.argv[1]=='pilot':
    nodev=(pd.read_sas('data/nhanes/AUQ_G.xpt').set_index('SEQN').AUQ146.reindex(G.SEQN)!=1).values; tin=(G.AUQ191==1).astype(float); inf=(G.AUQ136==1).astype(float); H=G[nodev].reset_index(drop=True)
    for nm,k in MODELS.items():
        f=lambda X,L,d:(lambda r:r[0][-1]/r[1][-1,-1]**.5)(robust_fit(X,L,d)); X=mat(G,False,**k); o=[f(X,LG,G),f(mat(H,False,**k),LG[nodev],H),f(np.c_[tin,X],LG,G),f(np.c_[tin,inf,X],LG,G)]
        print(f'{nm:8s} all {o[0]:.2f} | no device {o[1]:.2f} | tinnitus {o[2]:.2f} | tinnitus+infections {o[3]:.2f} | null-model deviance {robust_fit(mat(G,False,**{**k,"extra":None}),LG,G)[2]:.1f}, with the worse ear {robust_fit(X,LG,G)[2]:.1f}')
    grid=np.arange(0,1.001,.05); cr=T.ppf(.975,17)
    for nm in ('both|dB','ear|dB'):
        t=np.array([(lambda r:r[0][-1]/r[1][-1,-1]**.5)(robust_fit(mat(G,False,s0,**MODELS[nm]),LG,G)) for s0 in grid]); print(nm,'shares kept',np.round(grid[np.abs(t)<cr],2),'t',np.round(t,1))
    raise SystemExit
if sys.argv[1]=='start':       # the index test rebuilt with a different level where impairment begins
    for f0 in (0,15,25,35):
        h=lambda p:np.clip(1.5*(p-f0),0,100)/15; I=(5*h(G.l)+h(G.h))/6; X=np.column_stack([G.ag,G.ag**2,G.sex,I,pos(I,.25),pos(I,1),pos(I,3),h(G.h)]).astype(float)
        b,V,D=robust_fit(X,LG,G); print(f'impairment starts at {f0} dB: worse-ear t {b[-1]/V[-1,-1]**.5:.2f}, deviance without the worse ear {robust_fit(X[:,:-1],LG,G)[2]:.1f}')
    raise SystemExit
truth,share,seed,N=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); rng=np.random.default_rng(seed)
def effect(d):
    mix=lambda p,q:(1-share)*p+share*q; I=mix(d.B,d.W); J=mix(d.l,d.h)/10; H=mix(d.hl,d.hh)/10; on=lambda f:[mix(pos(d.l/10,f/10),pos(d.h/10,f/10))]
    return {'linear':[I],'sqrt':[np.sqrt(I)],'pilotcurve':[I,pos(I,.25),pos(I,1),pos(I,3)],'dB':[J],'dBcurve':[J,pos(J,1),pos(J,2.5),pos(J,4)],'hfcurve':[I,pos(I,.25),pos(I,1),H,pos(H,3)],'onset15':on(15),'onset35':on(35),'earcurve':[mix(u,v) for u,v in zip(seg(d.l),seg(d.h))]}[truth]
base=lambda d:[np.minimum(d.ag,2.4),np.minimum(d.ag,2.4)**2,d.sex]; b0,_,_=robust_fit(np.column_stack(base(G)+effect(G)).astype(float),LG,G)
S=[survey('DEMO_I','AUX_I','WTMEC2YR',20,69),survey('P_DEMO','P_AUX','WTMECPRP',70,150)]; eta=[np.column_stack(base(d)+effect(d)).astype(float)@b0[K:] for d in S]; Z={k:[mat(d,i==1,**v) for i,d in enumerate(S)] for k,v in MODELS.items()}; hit=dict.fromkeys(MODELS,0); cr=T.ppf(.975,40)
for _ in range(N):
    L=[]
    for i,d in enumerate(S):
        cl=pd.factorize(d.SDMVSTRA*10+d.SDMVPSU)[0]; e=eta[i]+rng.normal(0,.2,cl.max()+1)[cl]; u=rng.logistic(size=len(d)); L.append(sum((b0[j]+e>u).astype(int) for j in range(K)))
    for k in MODELS:
        (c1,v1),(c2,v2)=[(r[0][-1],r[1][-1,-1]) for r in (robust_fit(Z[k][i],L[i],S[i],8) for i in (0,1))]; hit[k]+=(c1/v1+c2/v2)/(1/v1+1/v2)**.5>cr
print(f'{truth:10s} share {share:.2f} N={N} | '+' | '.join(f'{k} {v/N:.3f}' for k,v in hit.items()))
