"""Report wall time per phase. No clock scaling. Distinguish full operation, return and idle observation."""
from isolate import *
import numpy as np, itertools, statistics

def analyse(tag):
    path=OUT/'tests'/tag
    assert path.resolve().parent==OUT/'tests'
    a=load(path/'samples.json');o=load(path/'order.json')
    pre=load(path/'start.json');post=load(path/'end.json')
    d=np.load(path/'frameclock.npy')
    assert post['exit']==0 and not post['exception'] and o['next']['credits']==1130
    assert all(v in pre['args'] for v in ('-ResX=1920','-ResY=1080','-RenderOffScreen'))
    first=lambda f: next(s['time'] for s in a if f(s))
    entry=o['title']['time']; start=o['start']['time']
    stop=o['next']['time']
    def frames(begin,end):
        w=d[(begin<=d[:,0])&(d[:,0]<end)]
        gap=w[:,1]*1000
        ts=round(float(w[gap.argmax(),0]-post['origin']),3)
        return dict(duration=round(end-begin,2),frames=len(w),median=round(float(np.median(gap)),2),
               p95=round(float(np.percentile(gap,95)),2),p99=round(float(np.percentile(gap,99)),2),
               max=round(float(gap.max()),2),maxAt=ts,over50=int((gap>50).sum()),over100=int((gap>100).sum()))
    report={'tag':tag,'source':pre['programme'],'recording':bool(post['videoFrames']),
            'preTitle':frames(post['origin'],entry),'during':frames(entry,stop)}
    for outbound,label in ((False,'load'),(True,'unload')):
        x=first(lambda s:s['busy'] and s['sending']==outbound)
        y=first(lambda s:s['time']>x and s['busy'] and s['returning'] and s['pending']==0)
        z=first(lambda s:s['time']>y and not s['busy'])
        rows=[p for p in a if x<=p['time']<z]
        seq=rows+[next(p for p in a if p['time']==z)]
        sums={}
        for key,f in [('yieldedToPlayer',lambda s:s['waiting']),('offSeat',lambda s:not s['sit']),
                      ('seatedAfterLastTransfer',lambda s:s['sit'] and s['pending']==0)]:
            sums[key]=round(sum(v['time']-u['time'] for u,v in zip(seq,seq[1:]) if f(u)),2)
        report[label]=dict(full=frames(x,z),firstView=frames(x-.07,x+1.25),toHandoff=round(y-x,2),
            toPark=round(z-y,2),maxSampleInterval=round(max(v['time']-u['time'] for u,v in zip(seq,seq[1:])),3),**sums)
    dep=first(lambda s:s['move'] and not s['dock'])
    door=first(lambda s:s['docking'])
    berth=first(lambda s:s['dock']=='relay' and not s['docking'])
    report.update(flight=frames(dep,berth),turnAndDock=frames(door,berth))
    if any(x.get('qPhase')=='cruise' for x in a):
        k=first(lambda x:x['qPhase']=='cruise');l=first(lambda x:x['time']>k and x['qPhase']!='cruise')
        report['cruise']=frames(k,l)
    return report

if __name__=='__main__':
    for tag in sys.argv[1:]:
        d=analyse(tag)
        path=OUT/'tests'/tag/'pace.json'
        if not path.exists():store(path,d)
        else:assert d==load(path)
        print(tag,{k:d['during'][k] for k in ('median','p95','p99','max','over100')},
            'loading',d['load']['full']['duration'],d['load']['firstView']['max'],'unloading',d['unload']['full']['duration'],
            'flight',d['flight']['duration'],d.get('cruise',{}).get('duration'))
