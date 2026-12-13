"""Check actual game-thread frames near Windows timestamps on the owned test save."""
from isolate import OUT,load,store
from edition import clean_name
import numpy as np
import sys

def measure(tag):
    d=OUT/'tests'/clean_name(tag)
    assert load(d/'end.json')['exit']==0
    s=load(d/'samples.json')
    start=next(a['time'] for a in s if a['move'] and not a['dock'])
    obs=load(d/'stalls.json')
    timings=np.load(d/'frameclock.npy')
    writes=[]
    previous=None
    for t,count,byte,mtime in obs['changes']:
        if mtime and mtime!=previous:
            previous=mtime
            writes.append(t-start)
    t=timings[:,0]-start
    seconds=timings[:,1]
    def stats(q):
        return {k:round(float(x),2) for k,x in zip(('median','p95','max'),np.percentile(q,[50,95,100]))}
    def leg(a,b):
        hit=np.array([u for u in writes if a<=u<=b])
        if len(hit)<(b-a)//2:raise AssertionError('too few genuine writes')
        dist=np.min(np.abs(t[:,None]-hit[None,:]),axis=1)
        near=[max(seconds[abs(t-u)<.13])*1000 for u in hit]
        between=seconds[(t>=a)&(t<b)&(dist>.23)]*1000
        return dict(writes=len(hit),maxRealSpacing=round(float(max(np.diff(hit))),3),
            nearMs=stats(near),typicalMs=stats(between),writeSeconds=hit.round(3).tolist(),
            nearPeakMs=[round(float(x),2) for x in near])
    assert s[0]['time']<start
    return dict(profile=tag,sampledPending=sum(1 for a in s if a.get('pilotBuffer',0)>0),
        deviceGPU=stats(np.array(obs['deviceWideGPU'])[:,1]),cruise=leg(14,32),approach=leg(38,55),
        whole=load(d/'pace.json')['during'])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('need checks')
    print('Actual write count; peak frame times within 130 ms; frames over 230 ms away')
    for name in sys.argv[1:]:
        m=measure(name)
        print(name,m['sampledPending'],m['deviceGPU'])
        for k in ('cruise','approach'):
            v=m[k]
            print(k,v['writes'],v['maxRealSpacing'],v['nearMs'],v['typicalMs'])
        store(OUT/'tests'/name/'write-windows.json',m)
