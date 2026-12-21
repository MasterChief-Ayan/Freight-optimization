import pandas as pd, numpy as np, sys, json
d=sys.argv[1]; IDLE=float(sys.argv[2]) if len(sys.argv)>2 else 3000.0
DAYS=1704; YEARS=56/12; CR=1e7
sw=pd.read_csv(f'{d}/P5_sweep.csv'); sh=pd.read_csv(f'{d}/P5_sheds.csv')
TPR=sh.load_today_t.sum()/(sh.lam_avg.sum()*DAYS)
print('TPR derived',TPR)
def env(t,idle):
    st=t[t.stable].sort_values('lam'); c=st.demurrage+idle*st.dwell_h
    pts=[(0.0,0.0)]+list(zip(st.lam,st.lam*c)); hull=[]
    for p in pts:
        while len(hull)>=2:
            (x1,y1),(x2,y2)=hull[-2],hull[-1]
            if (y2-y1)*(p[0]-x1)>=(p[1]-y1)*(x2-x1): hull.pop()
            else: break
        hull.append(p)
    return np.array([h[0] for h in hull]),np.array([h[1] for h in hull])
def Fe(xs,ys,lam):
    if lam<=xs[-1]: return float(np.interp(lam,xs,ys))
    sl=(ys[-1]-ys[-2])/(xs[-1]-xs[-2]); return float(ys[-1]+sl*(lam-xs[-1]))
res={}
for view,idle in (('system',IDLE),('payer',0.0)):
    for pkg in ('today','A'):
        tot=0; over=[]
        for r in sh.itertuples():
            t=sw[(sw.lines==r.lines)&(sw.package==pkg)]
            xs,ys=env(t,idle); lam=r.load_today_t/TPR/DAYS
            if lam>xs[-1]+1e-9: over.append(r.shed)
            tot+=DAYS*Fe(xs,ys,lam)
        res[f'{view}_{pkg}']=tot/CR/YEARS
        print(view,pkg,round(tot/CR/YEARS,4),'over',over)
for L in sorted(sw.lines.unique()):
    for pkg in ('today','A'):
        t=sw[(sw.lines==L)&(sw.package==pkg)]
        if len(t): print('lines',L,pkg,'last stable lam',t[t.stable].lam.max(),'first unstable',t[~t.stable].lam.min())
print(sh.groupby('lines').size().to_dict(), 'max lam_peak', sh.lam_peak.max(), sh.loc[sh.lam_peak.idxmax(),'shed'])
