"""Reload the untouched relay save obtained in berth124, compare release and landing."""
from flight_marker import SLOT,OUT,ident,digest,open_save
from handoff_watch import *
def outbound(build,name,src='berth124',hash_saved='70d5206a28df9dcb1d3bea656550c84159e32b69e392d58b7a2fd3f3e47fdd59'):
    old=OUT/'profiles'/ident(src)/SLOT
    assert old==old.resolve() and digest(old)==hash_saved
    assert not (OUT/'profiles'/ident(name)).exists()
    c=Cockpit(build,name,name,1080,20)
    dest=c.user/SLOT
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write(old.read_bytes())
    assert digest(dest)==hash_saved
    c.deferred['restore.json']=dict(source=src,sha256=hash_saved)
    with c:
        t=Pilot(c);a=open_save(t)
        assert a['dock']=='relay' and a['stage']=='rendezvous' and a['clamped']==3
        trays=a['palletRoots']
        assert len(trays)==2
        def roots(s):
            return {r['root']:r['collision']for r in s['palletRoots'] if r['active']}
        t.press('作业')
        t.press('卸货并结算')
        t.wait(lambda s:s['busy'] and s['credits']==1130 and s['slot']==[8,4,0,0,0],'paid')
        t.to_lift(False)
        t.face(36,-27)
        t.mark('outside')
        t.wait(lambda s:s['stock'][0]==8,'delivered A',34)
        first=t.mark('first')
        assert first['clamped']==2 and roots(first)==roots(a)
        t.wait(lambda s:0<s['pawl1']<1,'release',30)
        t.photo('release')
        t.wait(lambda s:s['freight'] and s['clamped']==0,'gripped',3)
        hand=t.mark('take',False)
        assert roots(hand)==roots(a)
        t.photo('take');t.pause(.29)
        t.photo('clear');t.pause(.82);t.photo('clear2')
        t.wait(lambda s:s['stock']==[8,4,0,0,0],'delivered B',25)
        end=t.mark('at-rack')
        assert end['pending']==0 and end['busy'] and end['credits']==1130 and not any(end['slot'])
        assert roots(end)==roots(a)
        t.wait(lambda s:not s['busy'],'rest',20)
        assert t.mark('back-stop')['credits']==1130
        print('Both physical trays reached warehouse with collision unchanged',roots(end))
if __name__=='__main__':outbound(*sys.argv[1:])
