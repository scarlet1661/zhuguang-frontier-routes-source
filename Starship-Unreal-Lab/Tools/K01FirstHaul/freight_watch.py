"""Inspect both loads in their live locations. Uses cabin input and the normal offer only."""
import sys
from pilot import Pilot,Cockpit,open_save
from rig import OUT, load, store, digest,ident
from flight_marker import SLOT

def cabin(build,name,route,roam=False):
    assert route in ('relief','greenhouse')
    c=Cockpit(build,name,name,1080,16)
    assert not any(c.user.iterdir())
    with c:
        t=Pilot(c,route)
        t.fresh()
        if roam:t.tour()
        else:
            t.walk(574,-54)
            t.sit()
        t.orders(True)
        t.press('一键装货')
        a=t.mark('load-start')
        assert a['pending']==sum(t.volume) and a['credits']==0
        t.pause(.8)
        if route=='relief':t.observe()
        else:
            t.to_lift(False)
            t.face(-9,-21,.54)
            t.wait(lambda a:a['carrying'] and a['cart'][0]<.2,'pallet over sill',32)
            t.mark('carrier')
            t.wait(lambda a:a['slot']==t.volume,'loaded cradle',24)
            t.pause(.66)
            t.face(-41,-23,.6);t.pause(.88);s=t.mark('bay-one')
            # The order is one pump set and a separate four-unit piping batch.
            terms=s['data']['contract_terms']
            assert terms['contract']=='greenhouse' and terms['batches']==['循环泵组件','配套管路与备件']
            assert sorted((i,u) for i,u,*_ in s['cases'])==[(0,1)]*4+[(0,4)],s['cases']
            assert len({tuple(p)for i,u,*p in s['cases']})==5 and s['slot']==[8,0,0,0,0]
            t.face(-67,-32,.69);t.pause(.84);t.mark('anchor')
            t.face(0,-13,.54);t.pause(.45);t.mark('through-hold')
            t.walk(-241,30);t.walk(575,-52);t.sit()
            t.wait(lambda a:not a['busy'],'return',30)
            t.press('作业')
            t.mark('loaded-hold')
        t.press('航行')
        t.pause(.76)
        a=t.mark('weigh')
        assert a['slot']==t.volume and not a['busy'] and not a['pending'] and a['dock']=='haven' and a['sit']
        c.key('Escape')
        a=t.wait(lambda a:a['paused'],'pause')
        t.pause(.48)
    assert load(c.target/'end.json')['exit']==0
    store(c.target/'sealed.json',dict(build=build,route=route,slots=t.volume,source=digest(c.user/SLOT)))

if __name__=='__main__':
    cabin(*sys.argv[1:4],roam='roam' in sys.argv)
