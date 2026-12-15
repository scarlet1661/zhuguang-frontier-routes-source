"""Independent binomial CDF check of a packaged transfer, using its saved pilot telemetry.
Never use this numerical check as a substitute for examining the video or listening.
"""
import math,sys
import numpy as np
from isolate import OUT,load,store
from sailing_envelope import FRAME,ORIGIN

def integral(x,n):
    # Complement evaluated at the far end, independent of the C++ polynomial.
    if x>.5:return 1.-integral(1.-x,n)
    return math.fsum(math.comb(2*n-1,i)*x**i*(1.-x)**(2*n-1-i) for i in range(n,2*n))

def check(tag,route):
    root=OUT/'tests'/tag
    assert root.resolve().parent==OUT/'tests'
    assert load(root/'end.json')['exit']==0
    samples=load(root/'samples.json')
    gate={'relay':[290.,-26.,6.],'meadow':[234.,0.,198.]}[route]
    start=ORIGIN['haven']+FRAME['haven'].T@gate
    end=ORIGIN[route]+FRAME[route][0]*5e4
    axis=end-start
    length=np.linalg.norm(axis)
    T=15+length/2.5e9
    shelf=min(1.,145.*T**3/length)
    points=[]
    # The scene uses committed state (LocalSceneContext). The qClock and
    # instrument are already sampling the next fixed step (StellarSample).
    # Verify the actual change of local frame independently of the visual cue.
    first=next(i for i,x in enumerate(samples) if x['qPhase']=='cruise')
    before=samples[first-1]
    assert first>0 and before['qPhase']=='charge'
    assert before['scene']['local']=='haven' and before['scene']['lanes']>0
    edge=[]
    for i,p in enumerate(samples):
        if p['qPhase']!='cruise':
            if points:break
            continue
        sc=p['scene']
        assert sc['valid'] and p['sit'] and p['qEdge']==2
        if sc['local']=='haven':
            # No tolerance for carrying stale geometry into flight: only the
            # charge boundary, while still inside the gate, with the same lanes.
            assert i==first and p['qEvent']==2 and p['qClock']<=.05
            assert sc['lanes']==before['scene']['lanes']
            edge.append(float(np.linalg.norm(start-np.array(sc['metres']))))
            assert edge[-1] < .25 and samples[i+1]['scene']['local']==''
        else:
            assert sc['local']=='' and sc['lanes']==0
        assert abs(p['qDuration']-T)<1e-7 and 0<=p['qClock']<=T
        u=p['qClock']/T
        dist=shelf*integral(u,3)+(1.-shelf)*integral(u,8)
        at=start+axis*dist
        pred=np.linalg.norm(at-np.array(sc['metres']))
        speed=length/T*(30.*shelf*(u*(1.-u))**2+(1.-shelf)*51480.*(u*(1.-u))**7)
        actual=float(p['speed'])
        # External gauge uses float metres/s. Never test a round-trip to an
        # integer gauge as if it were navigation precision.
        points.append((u,pred,abs(actual-speed)/max(1.,speed),p['passage'][1],dist,float(p['time'])))
    arrived=samples[first+len(points)]
    assert arrived['scene']['local']==route and arrived['qPhase']=='exit' and arrived['scene']['lanes']>0
    assert len(points)>100
    u,miss,delta,lcd,ref,t=np.array(points).T
    stats=dict(originCommitHandoffM=edge,tag=tag,route=route,N=len(points),seconds=T,maxPositionErrorM=float(miss.max()),
               maxSpeedRelativeError=float(delta.max()),maxPassageError=float(abs(lcd-ref).max()),
               maxTimeStep=float(np.diff(t).max()),cruiseBegin=float(np.median(t-u*T)),
               chargeStart=min(s['time'] for s in samples if s['qPhase']=='charge'),
               release=next(s['time'] for s in samples if s['qPhase']=='exit'))
    print(stats,flush=True)
    assert u[0]<.02 and u[-1]>.98 and np.all(np.diff(u)>=0.)
    assert miss.max()<.003 and delta.max()<1.e-5 and abs(lcd-ref).max()<2e-6
    store(root/'span-proof.json',stats)
if __name__=='__main__':check(*sys.argv[1:3])
