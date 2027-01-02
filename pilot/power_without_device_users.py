import os; os.environ["OPENBLAS_NUM_THREADS"]="1"
import pyreadstat
import pandas as pd,numpy as np,sys,warnings
warnings.filterwarnings('ignore'); d='data/nhanes'; R=lambda n:pd.read_sas(f'{d}/{n}.xpt')
x=R('DEMO_G').merge(R('AUQ_G'),on='SEQN').merge(R('AUX_G'),on='SEQN'); x=x[x.RIDAGEYR>=20].copy()
c=lambda s:s.replace(888,np.nan).mask(lambda z:z==666,125)
F={'500':'5C','1K1':'1K1','2K':'2K','3K':'3K'}
for e in 'RL': x['p'+e]=pd.concat([c(x[f'AUXR{r}{e}']).combine_first(c(x[f'AUXU{h}{e}'])) for h,r in F.items()],axis=1).mean(axis=1,skipna=False)
S=lambda p:(1.5*(p-25)).clip(0,100)/15
x=x.dropna(subset=['pR','pL']); x['B']=S(x[['pR','pL']].min(axis=1)); x['W']=S(x[['pR','pL']].max(axis=1))
x['y1']=(x.AUQ054>=3).astype(float).where(x.AUQ054<=6); x['y2']=(x.AUQ100<=3).astype(float).where(x.AUQ100<=5); x['y3']=(x.AUQ110<=3).astype(float).where(x.AUQ110<=5)
x=x.dropna(subset=['y1','y2','y3']).reset_index(drop=True); ag=(x.RIDAGEYR-45)/10
X=np.c_[np.ones(len(x)),ag,ag**2,x.RIAGENDR==1,x.B,x.W].astype(float); w=(x.WTMEC2YR/x.WTMEC2YR.mean()).values
st=x.SDMVSTRA.values; cl=pd.factorize(x.SDMVSTRA*10+x.SDMVPSU)[0]
def fit(X,y,w,it=12):
    b=np.zeros(X.shape[1])
    for _ in range(it):
        p=1/(1+np.exp(-X@b)); H=(X*(w*p*(1-p))[:,None]).T@X+1e-4*np.eye(len(b)); b=b+np.linalg.solve(H,X.T@(w*(y-p))-1e-4*b)
    return b,np.linalg.inv(H),p
def vc(X,y,w,p,Hi,st,cl):
    s=X*(w*(y-p))[:,None]; U=np.zeros((cl.max()+1,X.shape[1])); np.add.at(U,cl,s); h=np.zeros(cl.max()+1,int); h[cl]=pd.factorize(st)[0]; M=0
    for k in np.unique(h):
        u=U[h==k]; n=len(u); M=M+(n/(n-1))*((u-u.mean(0)).T@(u-u.mean(0))) if n>1 else M
    return Hi@M@Hi
k=np.array([0,0,0,0,-1,5.])
0 and print('n',len(x),'better-ear impaired',int((x.B>0).sum()),'worse-ear impaired',int((x.W>0).sum()),'worse only',int(((x.W>0)&(x.B==0)).sum()))
bs={}
for n in ['y1','y2','y3']:
    b,Hi,p=fit(X,x[n].values,w); V=vc(X,x[n].values,w,p,Hi,st,cl); bs[n]=(b,V); z=k@b/np.sqrt(k@V@k)
    0 and print({'y1':'general','y2':'noise','y3':'frustration'}[n],'events',int(x[n].sum()),'bB %.3f bW %.3f share %.2f  test share=1/6: z=%.2f'%(b[4],b[5],b[5]/(b[4]+b[5]),z))

# stacked cumulative splits = proportional-odds working model, cluster-robust variance
from scipy.stats import t
K=4; lev=(5-x.AUQ110).astype(int).values   # 0 never .. 4 always; 2011-12 only
def stack(X,lev,w,cl,st):
    n=len(lev); Xs=np.vstack([np.c_[np.repeat(np.eye(K)[[j]],n,0),X[:,1:]] for j in range(K)])
    return Xs,np.concatenate([(lev>j).astype(float) for j in range(K)]),np.tile(w,K),np.tile(cl,K),np.tile(st,K)
c5=np.zeros(K+5); c5[-2]=-1; c5[-1]=5
def est(X,lev,w,cl,st,it=10):
    Xs,ys,ws,cs,ss=stack(X,lev,w,cl,st); b,Hi,p=fit(Xs,ys,ws,it); V=vc(Xs,ys,ws,p,Hi,ss,cs); return b,c5@b/np.sqrt(c5@V@c5)
b0,z0=est(X,lev,w,cl,st,15); tot=b0[-2]+b0[-1]
if sys.argv[1]=='x': print('ORDINAL 2011-12 levels',np.bincount(lev),'bB %.3f bW %.3f share %.2f z %.2f'%(b0[-2],b0[-1],b0[-1]/tot,z0))

lo=x[['pR','pL']].min(axis=1).values; hi=x[['pR','pL']].max(axis=1).values; base=X[:,:4]; job=sys.argv[1]


truth,share,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); rng=np.random.default_rng(seed); N=250
def design(demo,aux,wt,amin,amax,auq,v):   # hearing levels and demographics only; no questionnaire answers are read
    a=R(demo).merge(R(aux),on='SEQN'); a=a.merge(pyreadstat.read_xport(f'data/nhanes/{auq}.xpt',usecols=['SEQN',v])[0],on='SEQN'); a=a[a[v]!=1]; a=a[(a.RIDAGEYR>=amin)&(a.RIDAGEYR<=amax)&(a[wt]>0)].copy()
    for e in 'RL': a['p'+e]=pd.concat([c(a[f'AUXR{r}{e}']).combine_first(c(a[f'AUXU{h}{e}'])) for h,r in F.items()],axis=1).mean(axis=1,skipna=False)
    a=a.dropna(subset=['pR','pL']); l=a[['pR','pL']].min(axis=1).values; h=a[['pR','pL']].max(axis=1).values; g=lambda p:np.clip(1.5*(p-25),0,100)/15
    ag=(a.RIDAGEYR.values-45)/10; n=len(a)
    return dict(ag=ag,sex=(a.RIAGENDR==1).values.astype(float),l=l,h=h,B=g(l),W=g(h),w=(a[wt]/a[wt].mean()).values,cl=pd.factorize(a.SDMVSTRA*10+a.SDMVPSU)[0],st=a.SDMVSTRA.values,n=n)
D=[design('DEMO_I','AUX_I','WTMEC2YR',20,69,'AUQ_I','AUQ146'),design('P_DEMO','P_AUX','WTMECPRP',70,150,'P_AUQ','AUQ147')]
def stk(X,L,w,cl,st):
    n=len(L); return np.vstack([np.c_[np.repeat(np.eye(K)[[j]],n,0),X] for j in range(K)]),np.concatenate([(L>j).astype(float) for j in range(K)]),np.tile(w,K),np.tile(cl,K),np.tile(st,K)
pair=(lambda l,h,B,W:(B,W)) if truth=='formula' else (lambda l,h,B,W:(l/10,h/10))
P=pair(lo,hi,X[:,4],X[:,5]); A=stk(np.c_[X[:,1:4],P[0],P[1]],lev,w,cl,st); b0,_,_=fit(A[0],A[1],A[2],15); tot=b0[-2]+b0[-1]
b=b0.copy(); b[-2]=tot*(1-share); b[-1]=tot*share; new=np.c_[X[:,1:4],P[0],P[1]]@b[K:]
for j in range(K):
    a,z=-15,15; tg=(w*(lev>j)).sum()
    for _ in range(50):
        m=(a+z)/2; a,z=(m,z) if (w/(1+np.exp(-(m+new)))).sum()<tg else (a,m)
    b[j]=m
M={'formula':lambda d:[d['B'],d['W']],'formula+adj':lambda d:[d['B'],d['W'],np.minimum(d['l'],25)/10],'dB':lambda d:[d['l']/10,d['h']/10]}
H={m:[0,0,0] for m in M}; E={m:[] for m in M}
for _ in range(N):
    out={m:[] for m in M}
    for d in D:
        ag=np.minimum(d['ag'],2.4); q=pair(d['l'],d['h'],d['B'],d['W']); e=np.c_[ag,ag**2,d['sex'],q[0],q[1]]@b[K:]+rng.normal(0,.2,d['cl'].max()+1)[d['cl']]
        u=rng.logistic(size=d['n']); L=sum((b[j]+e>u).astype(int) for j in range(K)); old=d['ag'].min()>2.4
        for m,f in M.items():
            cov=[d['ag'],d['sex']] if old else [d['ag'],d['ag']**2,d['sex']]
            Z=stk(np.column_stack(cov+f(d)),L,d['w'],d['cl'],d['st']); hh,Hi,p=fit(Z[0],Z[1],Z[2],9); V=vc(Z[0],Z[1],Z[2],p,Hi,Z[4],Z[3]); i=K+len(cov); v=np.zeros(len(hh)); v[i]=-1; v[i+1]=5
            out[m].append((v@hh,v@V@v))
    for m in M:
        (c1,v1),(c2,v2)=out[m]; cr=t.ppf(.975,15); H[m][0]+=c1/v1**.5>cr; H[m][1]+=c2/v2**.5>t.ppf(.975,20); H[m][2]+=(c1/v1+c2/v2)/(1/v1+1/v2)**.5>t.ppf(.975,30)
print(truth,share,[d['n'] for d in D],'B>0',[int((d['B']>0).sum()) for d in D],{m:[round(h/N,2) for h in H[m]] for m in M})
