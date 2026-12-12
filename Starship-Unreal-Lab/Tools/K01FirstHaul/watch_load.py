"""Identify actual position of truck and restart mid-transfer in an owned test campaign."""
from resume_load import *

def first(t):
    c=t.c
    assert not c.settings['existing']
    t.fresh();t.seat();t.orders(True)
    t.press('一键装货')
    t.wait(lambda s:s['busy'] and s['pending']==12,'on way')
    for j,second in enumerate((.55,1.2,2.1,2.9,3.6,4.4,5.7,6.6,7.6,8.3,9.6,10.7,11.5,12.6)):
        if j==0:begin=c.latest['time']
        t.wait(lambda s:s['time']>=begin+second,'watch')
        t.photo('transfer%02d'%j)
    t.press('航行');c.key('V')
    t.pause(1.5)
    t.mark('exterior-unladen')
    t.wait(lambda s:s['pending']==4 and s['carrying'] and 7.5<s['cart'][0]<15.,'second truck',20)
    t.mark('exterior-loaded')
    c.key('V');t.pause(.4);t.press('作业');t.pause(.28)
    s=t.mark('watch')
    assert s['pending']==4 and s['slot']==[8,0,0,0,0] and s['busy']
    c.key('Escape');t.pause(.42)
    if not c.latest['paused']:c.key('Escape');t.pause(.45)
    assert t.mark('stop')['paused']
if __name__=='__main__':
    v,n=sys.argv[1:3]
    with Cockpit(v,n+'a',n,1080,7) as c:first(Pilot(c))
    with Cockpit(v,n+'b',n,1080,6) as c:pickup(Pilot(c))
