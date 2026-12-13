"""Witness an uninterrupted launch. The fixture can only reload a real completed load job."""
from flight_marker import Pilot,Cockpit,load,OUT,ident,SLOT,store,digest,sys,open_save
def make(build,tag,route):
    c=Cockpit(build,tag,tag,1080,5)
    assert not any(c.user.iterdir()) and route in ('relief','greenhouse')
    with c:
        t=Pilot(c,route);t.fresh()
        t.walk(574,-54);t.sit()
        t.orders(True);t.transfer(False)
        t.pause(1.21)
        c.key('Escape')
        t.pause(.6)
        if not c.latest['paused']:c.key('Escape')
        t.wait(lambda x:x['paused'],'pause',8)
        t.pause(.84)
        a=t.mark('saved',False)
        assert a['dock']=='haven' and a['stage']=='rendezvous' and not a['busy']
        assert a['slot']==t.volume and a['sit'] and not a['credits']
    assert not load(c.target/'start.json')['existing'] and load(c.target/'end.json')['exit']==0
    f=c.user/SLOT
    store(c.target/'aboard.json',dict(route=route,slots=a['slot'],credits=a['credits'],source=digest(f)))
def sail(build,tag,src,args):
    p=OUT/'profiles'/ident(src)/SLOT
    witness=load(OUT/'tests'/ident(src)/'aboard.json')
    assert digest(p)==witness['source'] and p.resolve()==p
    assert not (OUT/'profiles'/ident(tag)).exists()
    c=Cockpit(build,tag,tag,1080,24,live='film' in args)
    dest=c.user/SLOT
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb')as f:f.write(p.read_bytes())
    with c:
        t=Pilot(c,witness['route'])
        a=open_save(t)
        assert a['sit'] and a['slot']==witness['slots'] and a['dock']=='haven'
        if 'outside' in args:c.key('V');t.pause(1.04)
        t.mark('ready')
        if 'drydock' in args:
            for key in ('wideLock','shuttle','track','ground','walk','shelf','crosswalk','portico','doorpost','corridor'):
                assert c.action('overview',key)['ack']=='overview'
                t.pause(.63);t.mark(key.lower())
            c.action('overview','pilot');t.pause(.6)
        if 'service' in args:
            for key in ('west','plaza','harbour','loft','east','under'):
                assert c.action('overview',key)['ack']=='overview'
                t.pause(.76);t.mark(key)
            c.action('overview','pilot');t.pause(.6)
        c.key('C')
        s=t.wait(lambda x:x['move'] and not x['dock'],'leave',16)
        start=s['time']
        for delta in (.68,1.3,2,3,4,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,10.5,11,11.5,12,12.3,12.6,13,13.2,13.45,14,14.5,15,15.5,16,16.6,17,18):
            t.wait(lambda x:x['time']>=start+delta,'flight',8)
            t.mark('d'+str(delta).replace('.','-'))
        end=t.mark('cruising',False)
        assert end['qPhase']=='cruise' and end['slot']==t.volume and not end['navFail'] and end['credits']==0
        assert end['sound'][5]==1
    assert digest(p)==witness['source'] and load(c.target/'end.json')['exit']==0
if __name__=='__main__':
    if sys.argv[1]=='make':make(*sys.argv[2:5])
    else:sail(*sys.argv[1:4],sys.argv[4:])
