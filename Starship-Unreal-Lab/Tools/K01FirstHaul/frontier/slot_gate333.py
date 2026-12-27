"""T0006. A quotation may become available when a different pilot frees room.
Only a local test pier and an established non-player campaign are used.
"""
from slot_trial333 import version
from glass_views import Pier,seed,start,headroom,order_slot,snap
from contextlib import ExitStack
from tempfile import TemporaryDirectory
from flight_marker import digest,store
from through_trial import OUT,load
import sys,uuid

def gate(n):
    v,same=version(n)
    run='slotlock'+n+'-'+uuid.uuid4().hex[:6]
    print('profile',run,flush=True)
    with TemporaryDirectory(dir=OUT,prefix='slot-pier-') as home,ExitStack() as stack:
        pier=Pier(stack,home)
        other=headroom(pier)
        with pier.client(v,run,pier.captain,seed(),143) as c:
            assert not c.settings['osInput']and not c.settings['screenCaptured']
            t=start(c)
            t.press('靠港')
            t.click('交易')
            c.key('Two')
            t.pause(.35)
            t.click('石脊矿场')
            offer=snap(t,'short')
            assert offer['credits']==1027 and '收货仓缺 4 U' in offer['words']
            assert not any('接取委托' in w for w in offer['buttons'])
            position=order_slot(offer)
            with pier.server.lane.lock:other.now+=480
            t.read(lambda q:q['room']==8)
            ready=snap(t,'cleared')
            assert any('接取委托' in w for w in ready['buttons'])
            assert order_slot(ready)==position and ready['credits']==offer['credits'] and '收货仓缺 4 U' not in ready['words']
        end=load(c.target/'end.json')
        assert end['exit']==0 and end['requested']==end['ack'] and not end['exception']
        log=load(c.target/'events.json')
        pics={e['photo']:e['hash']for e in log if 'photo'in e}
        assert set(pics)=={'short','cleared'} and all(digest(c.target/(k+'.png'))==h for k,h in pics.items())
        store(c.target/'locks-ok.json',dict(events=digest(c.target/'events.json'),photo=pics,source=same,
            gap=4,balance=1027,positionStable=True,player=False,origin='local pier, synthetic pilots, stepped market'))
        print('verified',run,flush=True)
if __name__=='__main__' and len(sys.argv)==2:gate(sys.argv[1])
