"""A full-resolution continuation, from the same checkpoint, with no capture or pictures."""
from flight_marker import Pilot,Cockpit,restore,load,OUT,ident,SLOT,store,digest,sys
from watch_stalls import observe,ThreadPoolExecutor,Event
import numpy as np

def run(build,run,src):
    record=load(OUT/'tests'/ident(src)/'marker.json')
    path=OUT/'profiles'/ident(src)/SLOT
    assert path.resolve()==path and digest(path)==record['source']
    assert not (OUT/'profiles'/ident(run)).exists()
    # Keep the identical sample channel and only turn off video, so we can
    # also separate restoration, light chart registration and gate stages.
    c=Cockpit(build,run,run,1080,0,live=False,perf=False)
    target=c.user/SLOT
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as copy:copy.write(path.read_bytes())
    assert digest(target)==record['source']
    stop=Event()
    with c,ThreadPoolExecutor(1) as pool:
        watch=pool.submit(observe,c,stop,c.user)
        try:
            p=Pilot(c);restore(p,record['port'])
            p.wait(lambda a:a['dock']==record['port'] and not a['docking'] and not a['move'],'full berthing',78)
            p.pause(.92)
            a=p.mark('berthed')
            assert a['credits']==0 and a['slot']==record['slot'] and not a['sound'][5]
        finally:stop.set()
        profile=watch.result()
    assert digest(path)==record['source']
    r=c.target
    store(r/'stalls.json',profile)
    assert load(r/'end.json')['exit']==0 and not load(r/'end.json')['videoFrames']
    samples=load(r/'samples.json')
    sts=load(r/'order.json')
    d=np.load(r/'frameclock.npy')
    base=sts['reloaded']['time']
    clock=np.array([a['time'] for a in samples])
    gate=next(a['time'] for a in samples if a['time']>base and a['leg']=='arrive')
    dock=next(a['time'] for a in samples if a['time']>gate and a['docking'])
    times=[base,gate,dock,sts['berthed']['time']]
    report={}
    for a,b,stage in zip(times,times[1:],('approach','home','lock')):
        frame=d[(d[:,0]>=a)&(d[:,0]<b),:2]
        peak=int(np.argmax(frame[:,1]));t=frame[peak,0]
        samp=samples[int(np.argmin(abs(clock-t)))]
        dt=[round(float(v),2) for v in np.percentile(frame[:,1]*1000,[50,95,99,100])]
        report[stage]={'frames':len(frame),'ms':dt,'long':int(np.sum(frame[:,1]>.05)),
          'worst_m':round(samp['scene']['inBay'][0]*.01,1),'peakAt':t-base,
          'writeDelta':min((abs(t-x[0]) for x in profile['changes']),default=None)}
    report['base']=record['source']
    report['district']=a0=[g for g in samples[-1]['scene']['district']['groups'] if g['near']]
    print(report)
    assert len(a0)==1 and a0[0]['id']==record['port'] and not a0[0].get('stale')
    store(r/'clock.json',report)

if __name__=='__main__':run(*sys.argv[1:4])
