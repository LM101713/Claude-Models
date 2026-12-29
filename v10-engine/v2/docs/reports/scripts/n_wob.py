"""Chance that a finished engine rubs in the centre catch (gap 0.40), by the wobble that the gauge lets pass. 300,000 random engines.
The crank lies on strip S1 at ONE angle while the end plates are tightened: half its wobble goes into the place of the bearings, then it turns round that place."""
import numpy as np
rng=np.random.default_rng(3); N=300000; G=.40; s=.70710678
def run(tir,strip=.03,cap=.05,aged=0.0,up=.038,dn=.028,test=None):
    e=tir/2; a=rng.uniform(0,2*np.pi,N)
    # on the strip the round middle sits right (error strip): bearing line = -e*(direction of the wobble at that moment)
    off=rng.normal(0,strip,(N,2))-e*np.c_[np.cos(a),np.sin(a)]
    rr=e+aged/2+np.clip(rng.normal(0,.04,N),-.08,.08)
    capo=np.c_[rng.normal(0,cap,N),rng.normal(0,cap,N)]            # cap's own place: set by eye, printed height
    rib=np.max([off@np.array(v)+rr+a_ for v,a_ in(((s,s),up*s),((-s,s),up*s),((1,0),0),((-1,0),0))],0)
    th=np.radians(np.arange(-62,63,4)); v=np.c_[np.sin(th),-np.cos(th)]
    cp=np.max((off-capo)@v.T,1)+rr+dn
    q=np.maximum(rib,cp)
    # the guide's test: 0.2 strip through both ends of the cap's arc at one random angle of the crank
    b=rng.uniform(0,2*np.pi,N); now=off+e*np.c_[np.cos(b),np.sin(b)]; fr=np.max((now-capo)[:,None,0]*np.array([[.7,-.7]])-(now-capo)[:,None,1]*.7,1)
    good=G-fr>.2
    return 100*(q>G).mean(),100*((q>G)&good).sum()/max(1,good.sum()),np.percentile(q,99)
print('wobble on the gauge   rubs somewhere in a turn   rubs although the thin strip went in left and right   99 % need')
for t in(.0,.1,.2,.3,.4): a,b,c=run(t); print(f'{t:.1f} mm ({t/.2:.1f} teeth)      {a:5.1f} %                     {b:5.1f} %                                             {c:.2f} mm')
print('0.2 mm new, 0.1 more after some years: %.1f %%'%run(.2,aged=.1)[0], '| 0.4 new, 0.1 more: %.1f %%'%run(.4,aged=.1)[0])
# better way: same crank, end plates tightened with the crank at the angle that splits the wobble? = turn it a quarter, put strip again, take the middle of 4 angles
for t in(.2,.3,.4):
    e=t/2; off=rng.normal(0,.03,(N,2)); rr=e+np.clip(rng.normal(0,.04,N),-.08,.08); q=np.max([off@np.array(v)+rr+u for v,u in(((s,s),.027),((-s,s),.027),((1,0),0),((-1,0),0),((0,-1),.028))],0); print(f'if the bearings sat in the middle of the wobble: {t:.1f} mm -> {100*(q>G).mean():.2f} % rub')
