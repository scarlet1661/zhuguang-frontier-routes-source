"""Compare the same public bend and the same service camera across a real market cycle."""
from flight_marker import Cockpit,restore,load,OUT,ident,SLOT,store,digest,sys
from harvest import Trip,cycle,enabled
def examine(build,run,src):
    record=load(OUT/'tests'/ident(src)/'marker.json')
    path=OUT/'profiles'/ident(src)/SLOT
    assert record['port']=='meadow' and path.resolve()==path and digest(path)==record['source']
    assert not (OUT/'profiles'/ident(run)).exists()
    c=Cockpit(build,run,run,1080,5,live=False,perf=False)
    target=c.user/SLOT
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as copy:copy.write(path.read_bytes())
    assert digest(target)==digest(path)
    with c:
        t=Trip(c,'greenhouse')
        def approach(prefix,kind):
            for d in (540,310,162):
                t.wait(lambda a:0<a['scene']['inBay'][0]<=100*d,'over threshold '+str(d),32)
                t.mark(prefix+'range'+str(d))
            t.wait(lambda a:a['docking'],'braking',34)
            for angle in (120,94,87,62,36,8):
                t.wait(lambda s:s['docking'] and abs((s['heading']+180)%360-180)<=angle+.32,'through plane',12)
                w=t.mark(prefix+'turn'+str(angle))
                assert w['data']['economy']['frontier']['phase']==kind
            t.wait(lambda a:a['dock']=='meadow' and not a['docking'] and not a['move'],'at wedge',60)
            t.pause(1.8)
            return t.mark(prefix+'arrived')
        def eye(tag,phase):
            c.action('overview','arm')
            t.pause(.94)
            snap=t.mark(tag)
            assert snap['data']['economy']['frontier']['phase']==phase
            c.action('overview','pilot')
            t.pause(.65)
        restore(t,'meadow')
        first=approach('','shortage')
        assert first['slot']==record['slot'] and not first['credits']
        eye('need','shortage')
        t.transfer(True)
        t.pause(1.2)
        t.refresh()
        t.pause(1.5)
        cycle(t.mark('repair'),1,'meadow',2)
        t.press('合作社收成回运')
        assert not enabled(t.mark('still-installing'),'接取委托')
        t.press('航行');t.pause(.84)
        assert c.latest['to']=='haven'
        eye('fit','restoring')
        if '--fit' in sys.argv[4:]:return
        c.key('C')
        t.wait(lambda a:a['move'],'leave',9)
        t.wait(lambda a:a['dock']=='haven' and not a['docking'],'return home',154)
        t.pause(1.78)
        cycle(t.mark('foreign'),2,'haven',10)
        t.press('本港委托');t.press('异地机会');t.press('查看航线 · 麦穗站');t.press('设为目的地',.81)
        t.press('启航 · C')
        t.wait(lambda a:a['qPhase']=='orbital_arrive','incoming',98)
        cycle(approach('return-','recovered'),3,'meadow',18)
        eye('established','recovered')
        t.press('本港委托');t.press('合作社收成回运')
        assert enabled(t.mark('eligible'),'接取委托')
    assert digest(path)==record['source'] and load(c.target/'end.json')['exit']==0
    print('Three phases observed on one record. No artificial cargo or progress calls.')
if __name__=='__main__':examine(*sys.argv[1:4])
