"""T0033. Use the real freight controls on two independent synthetic saves.
An observer copy runs the identical mechanical path against finite footprints.
Only normal player inputs affect the rendered pilot, truck and ledger.
"""
import sys,math,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from frontier.dock_trial305 import checkpoint,Trial,menu,open_save,Cockpit

def trial(n,mode):
    assert __debug__ and mode in ('load','unload')
    tag='give'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(tag,flush=True)
    c=Cockpit('crossing'+n,tag,tag,1080,15,timeout=160)
    port=checkpoint(c,mode)
    out=mode=='unload'
    track={}
    with c:
        t=Trial(c);t.port=port
        def record(name,photo=False):
            s=c.action('state')
            c.deferred.pop('state-%03d.json'%c.ask,None)
            row={k:s[k]for k in ('id','time','frame','at','yaw','pitch','dock','stage','slot','stock','sit',
                                  'cargo','busy','returning','pending','credits','serial','lift','retract','clamped','cart',
                                  'travel','waiting','transfers','truckInShip','carrying','cartVisible','message')}
            row['paid']=s['data']['paid']
            row['receipt']=s['data'].get('receipt',{})
            row['bill']=s['data'].get('order_key')
            if name in track:raise RuntimeError(name)
            track[name]=row
            c.deferred['path.json']=track
            if photo:t.photo(name)
            print(name,round(s['time'],3),s['cargo'],s['pending'],s['slot'],s['credits'],flush=True)
            return row
        a=open_save(t)
        assert a['dock']==port and a['sit'] and not a['busy'] and not a['credits']
        if not out and not any('一键装货'in m for m in menu(a)):
            t.hit('F2')
            if not any('一键装货'in m for m in menu(t.pull())):t.hit('委托2')
        if out and not any('交付并卸货'in m for m in menu(a)):t.hit('F3')
        record('before')
        t.hit('交付并卸货'if out else '一键装货',.28)
        a=record('begin')
        assert a['busy'] and a['credits']==(1130 if out else 0)
        packet=c.action('state','yield342')
        c.deferred['sweeps.json']=packet['yield342']
        c.deferred.pop('state-%03d.json'%c.ask,None)
        print('probes',list(packet['yield342']),flush=True)
        if not out:
            t.to_lift(True)
            t.face(0,-22,.91)
            record('watch')
            t.wait(lambda s:s['waiting'],'cart must stop',37)
            t.pause(.51)
            b=record('blocked',True)
            t.pause(1.95)
            d=record('held',True)
            assert b['waiting'] and d['waiting'] and not d['sit']
            assert all(b[k]==d[k] for k in ('cart','lift','slot','stock','travel','pending','credits','retract','transfers','clamped'))
            assert math.dist(b['at'],d['at'])<.8
            t.walk(-615,17,-14)
            t.wait(lambda s:not s['waiting'],'resume',8)
            t.face(0,-18,1.18)
            t.pause(.28)
            record('clear',True)
            t.wait(lambda s:0<s['pending']<12,'one pallet',22)
            record('arrived',True)
        else:
            t.hit('F1',.21);c.key('E')
            t.wait(lambda s:not s['sit'],'leave')
            t.pause(.28)
            t.walk(-613,15,-10)
            t.face(0,-18,1.15)
            t.pause(.25)
            record('watch',True)
            t.wait(lambda s:0<s['pending']<12 and not s['waiting'],'first receipt',39)
            record('receive')
        t.wait(lambda a:not a['busy'],'final return',67)
        t.pause(.48)
        s=record('parked',True)
        assert not s['waiting'] and s['credits']==(1130 if out else 0)
        assert s['slot']==([0]*5 if out else [8,4,0,0,0])
        assert s['clamped']==(0 if out else 3) and s['pending']==0
        if out:assert s['stock']==[8,4,0,0,0]
        print(tag,s['stock'],s['slot'],s['credits'],flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
