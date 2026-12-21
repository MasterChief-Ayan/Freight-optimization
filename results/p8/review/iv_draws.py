import pandas as pd, numpy as np, json, sys
d=sys.argv[1]; case=sys.argv[2]
S=json.load(open(f'{d}/P1_summary.json'))
fit=S['fit']; W_a=S['W_a']
grid=np.arange(20,1701,1.0)
East=[(0,50,7.14),(50,100,6.77),(100,200,4.51),(200,250,4.35),(250,750,4.35),(750,np.inf,2.62)]
Nat=[(0,50,7.14),(50,100,6.77),(100,200,4.51),(200,500,3.31),(500,1000,2.95),(1000,1500,3.06),(1500,np.inf,3.04)]
def br(x,sch):
    r=np.full(x.shape,np.nan)
    for lo,hi,v in sch: r=np.where((x>=lo)&(x<hi),v,r)
    return r
cls=1.0 if case=='cement' else 0.6137566137566137
dr=pd.read_csv(f'{d}/P3_draws.csv'); dr=dr[(dr['range']=='full')&(dr.group=='all')].sort_values('draw')
ivf=pd.read_csv(f'{d}/P3_rail_intervals.csv'); ivf=ivf[(ivf['range']=='full')&(ivf.key=='be_nonmetro_km')].set_index('draw')
F=fit['a']+fit['b']*grid
out=[]
for r in dr.itertuples():
    x=grid*r.k_rail
    if case=='cement':
        city=(r.small_share*11.03+(1-r.small_share)*3.61)*r.d_km
        rail=W_a+r.W_b+F+r.H+city; re=0.0
    else:
        rail=W_a+r.W_b+F+r.H; re=r.road_end
    road=r.lam*(cls*br(x,East)*x+re)+(1-r.lam)*(cls*br(x,Nat)*x+re)
    diff=rail-road
    cx=[]
    for i in range(1,len(grid)):
        a,b=diff[i-1],diff[i]
        if (a>0)!=(b>0): cx.append(grid[i-1]+(grid[i]-grid[i-1])*a/(a-b))
    # intervals where diff<=0
    start=None if not diff[0]<=0 else grid[0]
    ivs=[]; cur=start
    pos=diff[0]>0
    for c in cx:
        if pos: cur=c; pos=False
        else: ivs.append((cur,c)); cur=None; pos=True
    if not pos: ivs.append((cur,np.nan))
    n=len(ivs)
    widths=[(1700 if np.isnan(b) else b)-a for a,b in ivs]
    minor=sorted(widths)[:-1] if n>1 else []
    out.append(dict(draw=r.draw,n=n,max_minor_width=max(minor) if minor else np.nan, n_ge5=sum(w>=5 for w in widths)))
o=pd.DataFrame(out).set_index('draw')
print('n_intervals agree with CSV:', (o.n==ivf.n_intervals.reindex(o.index)).mean())
print('share >1 interval:', (o.n>1).mean(), ' share with >1 interval of width >= 5 km:', (o.n_ge5>1).mean())
print('minor interval width quantiles (draws with >1):', o.max_minor_width.dropna().quantile([.5,.9,.99,1]).round(2).to_dict())
