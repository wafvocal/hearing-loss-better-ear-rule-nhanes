import pandas as pd,numpy as np,warnings,sys
from scipy.optimize import minimize
warnings.filterwarnings('ignore'); mode=sys.argv[1]; d='data/nhanes'; R=lambda n:pd.read_sas(f'{d}/{n}.xpt')
x=R('DEMO_G').merge(R('AUQ_G'),on='SEQN').merge(R('AUX_G'),on='SEQN'); x=x[x.RIDAGEYR>=20].copy(); x['w']=x.WTMEC2YR
NR=105 if mode=='base' else 125
c=lambda s:s.replace(888,np.nan).mask(lambda z:z==666,NR)
F={'500':'5C','1K1':'1K1','2K':'2K','3K':'3K','4K':'4K'}; use=['500','1K1','2K','3K'] if mode=='ama' else ['500','1K1','2K','4K']
T={}; need=pd.Series(False,index=x.index)
for h in use:
    u={e:c(x[f'AUXU{h}{e}']) for e in 'RL'}; r={e:c(x[f'AUXR{F[h]}{e}']) for e in 'RL'}
    g=u['R']-u['L']; lim=25 if h in('500','1K1') else 40
    need|=((g>=lim)&r['R'].isna())|((-g>=lim)&r['L'].isna())
    for e in 'RL': T[h+e]=r[e].combine_first(u[e])
for e in 'RL': x['p'+e]=pd.concat([T[h+e] for h in use],axis=1).mean(axis=1,skipna=False)
x['need']=need; x=x.dropna(subset=['pR','pL'])
if mode=='noretestgap': x=x[~x.need]
S=(lambda p:(1.5*(p-25)).clip(0,100)/15) if mode=='ama' else (lambda p:p/10)
x['B']=S(x[['pR','pL']].min(axis=1)); x['W']=S(x[['pR','pL']].max(axis=1))
x['whisper (better-ear item)']=(x.AUQ060==2).astype(float).where(x.AUQ060.isin([1,2]))
x['rated']=(x.AUQ054>=3).astype(float).where(x.AUQ054<=6)
x['noise']=(x.AUQ100<=3).astype(float).where(x.AUQ100<=5); x['frustration']=(x.AUQ110<=3).astype(float).where(x.AUQ110<=5)
x['male']=(x.RIAGENDR==1)*1.; x['age']=(x.RIDAGEYR-45)/10; x=x[x['whisper (better-ear item)'].notna()]
def fit(s,k):
    s=s.dropna(subset=[k]); A=np.c_[np.ones(len(s)),s.age,s.age**2,s.male,s.B,s.W]; y=s[k].values; w=(s.w/s.w.mean()).values
    f=lambda b:(w*(np.logaddexp(0,A@b)-y*(A@b))).sum()+1e-3*b@b; gr=lambda b:A.T@(w*(1/(1+np.exp(-A@b))-y))+2e-3*b
    b=minimize(f,np.zeros(6),jac=gr,method='BFGS').x; return b[5]/(b[4]+b[5])
rng=np.random.default_rng(1); G=[[h[h.SDMVPSU==u] for u in h.SDMVPSU.unique()] for _,h in x.groupby('SDMVSTRA')]
B=[pd.concat([q[i] for q in G for i in rng.integers(0,len(q),len(q))]) for _ in range(100)]
o=f'[{mode}] n={len(x)} incomplete retest={int(x.need.sum())}\n'
for k in ['whisper (better-ear item)','rated','noise','frustration']:
    s=[fit(z,k) for z in B]; o+=f'   {k}: worse-ear weight {fit(x,k):.2f} CI {np.percentile(s,[2.5,97.5]).round(2)}\n'
print(o)
