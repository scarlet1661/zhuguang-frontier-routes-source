"""Contend the campaign file only during the last 170 ms before the port.
The saved bytes remain authoritative on failure; release the lock and resume with C.
"""
from flight_marker import Pilot,Cockpit,restore,load,OUT,ident,SLOT,store,digest,sys
from exceptions import saved,payload

def test(build,run,src):
    p=OUT/'tests'/ident(src)
    record=load(p/'marker.json')
    origin=OUT/'profiles'/ident(src)/SLOT
    assert origin.resolve()==origin and digest(origin)==record['source']
    assert not (OUT/'profiles'/ident(run)).exists()
    c=Cockpit(build,run,run,1080,0,live=False,perf=False)
    target=saved(c)
    assert target.resolve().is_relative_to(c.user.resolve()) and c.user.resolve()!=origin.parent
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as copy:copy.write(origin.read_bytes())
    assert digest(target)==digest(origin)
    with c:
        t=Pilot(c)
        restore(t,record['port'])
        s=t.wait(lambda x:x['qPhase']=='orbital_arrive' and 0<x['qDuration']-x['qClock']<.17,'approaching adoption',34)
        with target.with_suffix('.json.lock').open('a+b'):
            before=digest(target);prior=payload(c)
            a=t.wait(lambda x:x['navFail'],'retry prompt',6)
            stop=t.mark('refused')
            print('seam',s['qClock'],a['qClock'],a['qPhase'],stop['message'])
            assert stop['speed']==0 and stop['qPhase']=='orbital_arrive'
            assert stop['pilotBuffer']==0 and not stop['move'] and stop['navFail']
            assert digest(target)==before and not list(target.parent.glob('*.pending-*'))
            assert 'stellar_transfer' in prior['flight']
            for k in ('flight','economy','credits','loaded','paid','serial'):
                assert prior[k]==stop['data'][k],k
        c.key('C')
        t.wait(lambda a:a['leg']=='arrive' and not a['navFail'],'renew local approach',8)
        verified=t.mark('committed')
        after=payload(c)
        assert digest(target)!=before and not after['flight'].get('stellar_transfer')
        for k in ('economy','credits','loaded','paid','serial'):
            assert after[k]==prior[k]==verified['data'][k],k
        assert verified['slot']==record['slot'] and not verified['credits'] and not verified['dock']
        assert not verified['sound'][5] and not verified['navFail']
        t.wait(lambda a:a['dock']==record['port'] and not a['docking'],'dock',60)
        t.pause(.33)
        docked=t.mark('at-port')
        assert docked['slot']==record['slot'] and not docked['credits'] and not docked['sound'][5] and not docked['navFail']
    assert digest(origin)==record['source'] and load(c.target/'end.json')['exit']==0
    store(c.target/'retry-at-port.json',dict(fileBeforeRetry=before,
        at=record['port'],slots=docked['slot'],before=s['qClock'],retained=stop['qClock'],
        noPrematurePayment=True,oneResume=True,noReplayedCruise=True))
if __name__=='__main__':test(*sys.argv[1:])
