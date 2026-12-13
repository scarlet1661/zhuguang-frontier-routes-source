"""Replay an opening free-look at the table, then look back and repeat. Real time."""
from pilot import Pilot,Cockpit
from isolate import load,store,OUT
import sys, numpy as np

def swings(v,name):
    c=Cockpit(v,name,name,1080,0,perf=True)
    with c:
        p=Pilot(c)
        p.fresh()
        for index in range(3):
            p.face(48,-23,.78 if not index else 1.49)
            p.pause(.86)
            p.mark('table'+str(index),False)
            p.face(-72,-9,1.49)
            p.pause(.82)
            p.mark('galley'+str(index),False)
        assert p.record['start']['at']==p.record['galley2']['at']

def analyse(name):
    base=OUT/'tests'/name
    a=load(base/'samples.json')
    o=load(base/'order.json')
    m=load(base/'end.json')
    assert not m['videoFrames'] and m['exit']==0 and not m['exception']
    d=np.load(base/'frameclock.npy')
    rows=[]
    for k in (['start','table0','galley0','table1','galley1','table2','galley2'] if 'galley2' in o else ['start','table','galley']):
        if k=='start':
            t=o[k]['time']
            continue
        data=d[(d[:,0]>t)&(d[:,0]<=o[k]['time'])]
        time,dt,world=data[data[:,1].argmax()]
        sample=min(a,key=lambda p:abs(time-p['time']))
        row=dict(destination=k,yaw=round(sample['yaw'],2),pitch=round(sample['pitch'],2),frame=sample['frame'],
            seconds=round(time-m['origin'],3),longestGapMs=round(dt*1000,2),
            simulationMs=round(world*1000,2),p99ms=round(np.percentile(data[:,1],99)*1000,2))
        rows.append(row)
        print(name,k,row['yaw'],row['longestGapMs'],row['p99ms'])
        t=o[k]['time']
    store(base/'first_turn.json',rows)
if __name__=='__main__':
    if sys.argv[1]=='report':
        for tag in sys.argv[2:]:analyse(tag)
    else:
        swings(*sys.argv[1:3])
        analyse(sys.argv[2])
