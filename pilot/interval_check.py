# independent check: Rao-Wu rescaled bootstrap (n-1 PSUs per stratum) and Fieller interval for the pilot, 2011-12 only
import numpy as np,pandas as pd
from pathlib import Path
src=(Path(__file__).parent/'bias_checks.py').open(encoding='utf-8').read().split("if job=='floor'")[0].replace('job=sys.argv[1]','job="x"').replace("sys.argv[1]=='x'","False"); exec(src)
from scipy.stats import t as T
sub=np.minimum(lo,25)/10; m=(x.AUQ060.isin([1,2])).values; rng=np.random.default_rng(3); df=cl.max()+1-len(np.unique(st))
W=(x.AUQ060==2).astype(float).values
def boot(Z,y,mask,B=1000):
    Z,y,w0,s,c=Z[mask],y[mask],w[mask],st[mask],cl[mask]; out=[]
    for _ in range(B):
        mult=np.zeros(cl.max()+1)
        for h in np.unique(s):
            u=np.unique(c[s==h]); n=len(u); k=rng.integers(0,n,n-1); mult[u]=np.bincount(k,minlength=n)*n/(n-1)
        ww=w0*mult[c]; i=ww>0; b=fit(Z[i],y[i],ww[i],10)[0]; out.append((b[4],b[5]))
    return np.array(out)
def fieller(b,V,crit):
    a=np.array([0,0,0,0,0,1.]+[0]*(len(b)-6)); d=np.array([0,0,0,0,1.,1.]+[0]*(len(b)-6)); N,D=a@b,d@b; g=crit**2
    A=D*D-g*d@V@d; B=-2*(N*D-g*a@V@d); C=N*N-g*a@V@a; q=B*B-4*A*C
    return ('unbounded' if A<=0 or q<0 else [round(float(z),2) for z in sorted([(-B-q**.5)/(2*A),(-B+q**.5)/(2*A)])])
print('df',df,'B<=>whisper sample',m.sum())
for n,y in [('whisper fail',W),('general',x.y1.values),('noise',x.y2.values),('frustration',x.y3.values)]:
    for lab,Z in [('formula',X),('+better<25',np.c_[X,sub])]:
        mm=m; b,Hi,p=fit(Z[mm],y[mm],w[mm]); V=vc(Z[mm],y[mm],w[mm],p,Hi,st[mm],pd.factorize(cl[mm])[0]); s=boot(Z,y,mm,400); r=s[:,1]/s.sum(1); k=np.zeros(len(b)); k[4]=-1; k[5]=5
        print(f'{n:13s} {lab:10s} share {b[5]/(b[4]+b[5]):.2f} bootstrap {np.round(np.nanpercentile(r,[2.5,97.5]),2)} Fieller {fieller(b,V,T.ppf(.975,df))} contrast t {k@b/np.sqrt(k@V@k):.2f} boot-t {(k@b)/np.std(5*s[:,1]-s[:,0]):.2f}')
