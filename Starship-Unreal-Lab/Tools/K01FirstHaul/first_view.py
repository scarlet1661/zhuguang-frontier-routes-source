"""Reproduce the first manifest / live camera transition on a fresh, unassisted load."""
from journey import *
import numpy as np
def view(c):
    t=Trip(c)
    t.fresh()
    t.seat()
    if '--monitor-first' in sys.argv:
        t.press('作业')
        t.pause(1.)
        t.mark('hold-first')
        t.press('航行')
        t.pause(.67)
    t.orders(True)
    t.pause(.92)
    t.press("一键装货",.01)
    t.wait(lambda s:s['busy'] and not s['sending'],"first loading frame",4)
    start=c.latest['time']
    for i in [0,.14,.38,.81,1.6,2.1,3.4]:
        t.wait(lambda s:s['time']>=start+i,"readout",7)
        t.photo("pick-"+str(round(i*100)))
    assert sum(c.latest['slot'])==0 and c.latest['pending']==12
    t.pause(1.85); t.mark('lift')
    t.wait(lambda s:s['pending']==4,"first stack",25)
    t.pause(1.4)
    t.mark('second')
    t.press('航行');t.pause(.58)
    t.press('作业');t.pause(.13)
    t.mark('return')
    t.pause(.4)

def check(p):
    a=load(p/'samples.json')
    d=np.load(p/'frameclock.npy')
    t=next(x['time'] for x in a if x['busy'])
    play=next(x['time'] for x in a if x['title'] and not x['cover'])
    for k,lo,hi in (('title',d[0,0],play),('during',play,t-.07),('first view',t-.07,t+1.5),('motion',t+1.5,d[-1,0])):
        f=d[(d[:,0]>=lo)&(d[:,0]<hi)]
        print(k,'p95,max,over50',round(float(np.percentile(f[:,1],95))*1000,2),round(1000*max(f[:,1]),2),sum(f[:,1]>.05))

if __name__=='__main__':
    v,n=sys.argv[1:3]
    blind='--perf' in sys.argv
    with Cockpit(v,n,n,1080,0 if blind else 30,perf=blind) as c:view(c)
    check(c.target)
