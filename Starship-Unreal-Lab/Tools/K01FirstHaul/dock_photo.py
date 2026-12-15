"""One offscreen look at the docked vessel, using the web study's exact camera
and a hashed isolated save. No flight, no player campaign, no world mutation.
"""
from flight_marker import Pilot,Cockpit,load,OUT,ident,SLOT,store,digest,sys,open_save

VIEWS=('fore','aft','pier','joint','drive','nacelle','leaves','bus','lift','port','cap','gear','pump','stencil','top','stairfoot','threshold','servicewell')

def photograph(build,tag,views=VIEWS,src='pier101'):
    p=OUT/'profiles'/ident(src)/SLOT
    witness=load(OUT/'tests'/ident(src)/'aboard.json')
    assert p.resolve()==p and digest(p)==witness['source']
    assert set(views)<=set(VIEWS)
    assert not (OUT/'profiles'/ident(tag)).exists()
    c=Cockpit(build,tag,tag,1080,9)
    dest=c.user/SLOT
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb')as f:f.write(p.read_bytes())
    with c:
        t=Pilot(c,witness['route'])
        c.image('boarding',1.19)
        t.wait(lambda s:not s['cover'] and s['title'],'opening',65)
        t.pause(.95)
        t.mark('resume')
        a=open_save(t)
        assert a['sit'] and a['dock']=='haven' and a['slot']==witness['slots'] and not a['outside']
        for pose in views:
            c.action('redFrame',pose)
            t.pause(.92)
            s=t.mark(pose)
            assert s['sit'] and s['slot']==a['slot'] and s['dock']==a['dock']
        c.action('redFrame','pilot')
        t.pause(.6)
        c.key('V');t.pause(1.13)
        assert t.mark('ready')['outside']
        c.key('V');t.pause(1.05)
        assert not t.mark('seat')['outside']
    assert load(c.target/'end.json')['exit']==0 and digest(p)==witness['source']
    store(c.target/'photographs.json',dict(build=build,prototype=witness['source'],poses=views,client=c.settings['programme']))
if __name__=='__main__':photograph(sys.argv[1],sys.argv[2],sys.argv[3:] or VIEWS)
