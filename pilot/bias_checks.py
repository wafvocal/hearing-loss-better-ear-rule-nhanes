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
def sh(Z,y,ix):
    b,Hi,p=fit(Z,y,w); V=vc(Z,y,w,p,Hi,st,cl); c=np.zeros(len(b)); c[ix[0]]=-1; c[ix[1]]=5
    return b[ix[1]]/(b[ix[0]]+b[ix[1]]), c@b/np.sqrt(c@V@c), b
if job=='floor':
    sub=np.minimum(lo,25)/10; subw=np.minimum(hi,25)/10
    ys={'general':x.y1.values,'noise':x.y2.values,'frustration>=half':x.y3.values,'frustration>=seldom':(x.AUQ110<=4).astype(float).values,'frustration>=usually':(x.AUQ110<=2).astype(float).values}
    for n,y in ys.items():
        a=sh(np.c_[base,X[:,4],X[:,5]],y,(4,5)); b=sh(np.c_[base,X[:,4],X[:,5],sub],y,(4,5)); c=sh(np.c_[base,X[:,4],X[:,5],sub,subw],y,(4,5)); d=sh(np.c_[base,lo/10,hi/10],y,(4,5))
        print('%-22s formula %.2f z%.1f | +better dB<25 %.2f z%.1f | +both dB<25 %.2f z%.1f | plain dB %.2f z%.1f'%(n,*a[:2],*b[:2],*c[:2],*d[:2]))
else:
    rng=np.random.default_rng(7); yb=x.y3.values; b0,_,_=fit(X,yb,w); tot=b0[4]+b0[5]
    be=b0.copy(); be[4]=tot*5/6; be[5]=tot/6; eta=X@be
    Zd=np.c_[base,lo/10,hi/10]; bd,_,_=fit(Zd,yb,w); td=bd[4]+bd[5]; bd[4]=td*5/6; bd[5]=td/6; etad=Zd@bd
    def adj(e):  # match observed weighted prevalence
        a,c=-9,9
        for _ in range(50):
            m=(a+c)/2; a,c=(m,c) if (w*(1/(1+np.exp(-(e+m))))).sum()<(w*yb).sum() else (a,m)
        return e+m
    eta=adj(eta); etad=adj(etad)
    for nm,e,sd in [('5:1 true, no error',eta,0),('5:1 true, 3 dB error',eta,3),('5:1 true, 5 dB error',eta,5),('5:1 in plain dB, no floor in truth',etad,0),('5:1 in plain dB + 3 dB error',etad,3)]:
        r=[];z=[];rd=[]
        for _ in range(200):
            y=(rng.random(len(e))<1/(1+np.exp(-e))).astype(float); q=x[['pR','pL']].values+rng.normal(0,sd,(len(e),2)) if sd else x[['pR','pL']].values
            l,h=q.min(1),q.max(1); g=lambda p:np.clip(1.5*(p-25),0,100)/15
            a=sh(np.c_[base,g(l),g(h)],y,(4,5)); r.append(a[0]); z.append(a[1]); rd.append(sh(np.c_[base,g(l),g(h),np.minimum(l,25)/10],y,(4,5))[1])
        from scipy.stats import t as T
        print('%-36s median share %.2f  false positives: formula %.3f, with better dB<25 added %.3f'%(nm,np.median(r),np.mean(np.array(z)>T.ppf(.975,15)),np.mean(np.array(rd)>T.ppf(.975,15))))
