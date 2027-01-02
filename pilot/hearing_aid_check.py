import re
src=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'bias_checks.py'),encoding='utf-8').read().split("if job=='floor'")[0].replace('job=sys.argv[1]','job="x"').replace("sys.argv[1]=='x'","False")
exec(src)
import pyreadstat
sub=np.minimum(lo,25)/10; Z=np.c_[base,X[:,4],X[:,5],sub]; ever=(x.AUQ146==1).values
def run(name,m):
    global w,st,cl
    W,S,C=w,st,cl; w=W[m]; st=S[m]; cl=pd.factorize(C[m])[0]
    for lab,y in [('>=half',x.y3.values),('>=seldom',(x.AUQ110<=4).astype(float).values)]:
        r=sh(Z[m],y[m],(4,5)); r0=sh(X[m],y[m],(4,5)); print(f'{name} n={m.sum()} {lab}: share {r0[0]:.2f} z{r0[1]:.1f} | adjusted {r[0]:.2f} z{r[1]:.1f}')
    w,st,cl=W,S,C
run('all',np.ones(len(x),bool)); run('never used aid/implant',~ever)
print('2011-12 ever used aid/implant',int(ever.sum()),'of',len(x),'| among better-ear impaired',int((ever&(X[:,4]>0)).sum()),'of',int((X[:,4]>0).sum()))
for dm,a,q,v,lo_,hi_ in [('DEMO_I','AUX_I','AUQ_I','AUQ146',20,69),('P_DEMO','P_AUX','P_AUQ','AUQ147',70,150)]:
    z=R(dm).merge(R(a)[['SEQN']],on='SEQN').merge(pyreadstat.read_xport(f'data/nhanes/{q}.xpt',usecols=['SEQN',v])[0],on='SEQN'); z=z[z.RIDAGEYR.between(lo_,hi_)]; print(q,v,'yes',int((z[v]==1).sum()),'of',len(z),'(device item only)')
