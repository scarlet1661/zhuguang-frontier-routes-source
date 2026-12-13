"""Independent swept pass estimate using the recorded ship route, not a second
simulation. All metres. Centres at the emission housing. For the clearance
gate enclose the complete 54.4m lower vane, wings and housing in a 60m ball.
The measured position stream is sampled; not a manual-flight collision test.
"""
import sys
from isolate import OUT,load,store
import numpy as np,math
ports=dict(haven=([42e9,1.2e9+1200000.,-9e9-7500000.],[0.,1,0]),relay=([49e9,6e9,4e9],[-.2,.97,.1]),meadow=([42e9+7800000.,1.2e9+900000.,-9e9+1000000.],[.25,.96,-.1]))
def section(s):
 for x in s:
  a=x.get('scene') or {}
  k=a.get('local')
  if k not in ports or not a.get('lanes') or x.get('qPhase')!='orbital_arrive':continue
  orig,u=ports[k];z=u/np.linalg.norm(u);b=np.array([0.,0.,1])-z*z[2];b/=np.linalg.norm(b);v=np.cross(z,b)
  p=np.array(a['metres'])-orig
  yield x,k,np.array([-p@b,p@v,p@z])
def skim(s,fn):
   data=list(section(s));ls=[]
   for (x,k,p),(y,j,q) in zip(data,data[1:]):
    if k!=j or (y['time']-x['time'])>.86 or not 0.1<abs(p[0]-q[0])<5400:continue
    for i in range(max(0,math.floor((min(p[0],q[0])-1300)/1000)),min(49,1+math.ceil((max(p[0],q[0])-1300)/1000))):
        along=1300+i*1000
        for m in range(4):
            v,z=fn(k,i,m)
            a=np.array([along,v,z])
            t=max(0.,min(1.,np.dot(a-p,q-p)/np.sum((q-p)**2)))
            point=p+(q-p)*t
            d=np.linalg.norm(a-point)
            ls.append((float(d),k,i,m,[round(float(w),1) for w in point],x['qPhase']))
   return sorted(ls)
def base(k,i,m):
 h=65. if m<2 and i%3==0 else 212.132034
 return (1. if not m&1 else -1.)*math.sqrt(300**2-h*h),h if m<2 else -h

def lane114(port,i,j):
    channel={'relay':-384.,'meadow':270.,'haven':-218.}[port]
    portside=(j%2)==1
    sign=(-1. if portside else 1.)
    blend=min(1.,i/15)
    ramp=blend*blend*(3.-2.*blend)
    bend=(1.-max(0.,(i-4.)/46.))**1.55
    plate=i%3==0 and j<2
    r=(315. if plate else 232.)+(333. if plate else 242.)*ramp
    h=(77. if plate else 232.)+(62. if plate else 227.)*ramp
    return sign*r+(channel*bend if channel*sign>0. else 0.),(h if j<2 else -h)

def run(name):
    r=OUT/'tests'/name
    assert r.resolve().parent==OUT/'tests' and load(r/'end.json')['exit']==0
    s=load(r/'samples.json')
    banks=list(section(s))
    tally={}
    route=skim(s,lane114)
    before=skim(s,base)
    for port in sorted({x[1] for x in banks}):
        use=[z for z in route if z[1]==port]
        if not use:continue
        old=min(z for z in before if z[1]==port)
        near=use[0]
        # The estimate alone is insufficient for a continuous envelope.
        # Bound the WHOLE sideways trajectory and centre-line at the narrowest
        # section, independently of the sample period or longitudinal speed.
        # Below 8,300m the stern bends at most 378/264/212m. Beyond it the
        # port aperture expands. Check the entire chord between both lines.
        shift,up={'relay':(-378.,68.),'meadow':(264.,106.),'haven':(-212.,-84.)}[port]
        gap=1.e6
        for i in range(49):
            for j in range(4):
                y,z=lane114(port,i,j)
                u=np.clip((y*shift+z*up)/(shift**2+up**2),0.,1.)
                gap=min(gap,math.hypot(y-u*shift,z-u*up))
        assert gap>24+60+48, (port,gap)
        assert near[0]>gap-.2
        tally[port]=dict(oldLayoutMin=old[0],oldKilometre=1.3+old[2],newLayoutMin=near[0],
                          newKilometre=1.3+near[2],crossTrackBound=gap,
                          residualAfter24mShipAnd60mMark=gap-84.,
                          samples=sum(1 for x in banks if x[1]==port))
    assert tally
    print(name,tally)
    store(r/'channel.json',dict(assumptions='49 surveyed rings, cruise and straight corridors. Positions via origin and station basis. No manual deviation.',ports=tally))
if __name__=='__main__':
    for name in sys.argv[1:]:run(name)
