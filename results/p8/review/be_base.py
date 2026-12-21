import json, numpy as np, sys
S=json.load(open(sys.argv[1]))
# args: summary, case(cement/coal)
case=sys.argv[2]
grid=np.arange(20,1701,1.0)
fit=S['fit']; a,b=fit['a'],fit['b']
East=[(0,50,7.14),(50,100,6.77),(100,200,4.51),(200,250,4.35),(250,750,4.35),(750,np.inf,2.62)]
def br(x):
    r=np.full(x.shape,np.nan)
    for lo,hi,v in East: r=np.where((x>=lo)&(x<hi),v,r)
    return r
W_a=S['W_a']; W_b=S['W_b_levels']['mid']; H=S['handling_levels']['base']
F=a+b*grid
if case=='cement':
    city=9.546*20; cls=1.0; k=S['road_over_rail']; road_end=0.0
    x=grid*k
    rail=W_a+F+H+W_b+city
    road_nm=cls*br(x)*x
    road_k=cls*br(x)*x+H+city
    curves={'nonmetro':rail-road_nm,'kolkata':rail-road_k}
else:
    cls=float(sys.argv[3]); k=float(sys.argv[4]); road_end=float(sys.argv[5])
    x=grid*k
    rail=W_a+F+H+W_b
    road=cls*br(x)*x+road_end
    curves={'plants':rail-road}
for name,d in curves.items():
    cx=[]
    for i in range(1,len(grid)):
        p,q=d[i-1],d[i]
        if (p>0)!=(q>0):
            cx.append((round(grid[i-1]+(grid[i]-grid[i-1])*p/(p-q),2),'rail cheaper beyond' if q<=0 else 'road cheaper beyond'))
    print(name,'rail cheaper at 20 km:',bool(d[0]<=0),'crossings',cx,'rail cheaper at 1700:',bool(d[-1]<=0))
