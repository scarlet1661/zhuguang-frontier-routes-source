"""Trace the public loading page through the rack turn without touching simulation state."""
import sys
from journey import Trip, Cockpit

def follow(version, tag, crop):
    with Cockpit(version,tag,tag,1080,16) as c:
        t=Trip(c,'greenhouse' if crop else 'relief')
        t.fresh();t.seat();t.orders(True)
        t.press('一键装货')
        track={}
        c.deferred['handover.json']=track
        def capture(label):
            a=t.mark(label)
            track[label]={k:a.get(k) for k in ['onForks','palletRoots','payload','tool','cart','rackAngle','fork','freight','slot','stock','pending','time','frame']}
        for i in range(1 if crop else 2):
            prefix='a' if i==0 else 'b'
            def take(n,condition):
                t.wait(condition,prefix+n,26)
                capture(prefix+n)
            take('align',lambda a:a['busy'] and not a['returning'] and a['cart'][0]>24 and abs(a['rackAngle'])>35)
            take('insert',lambda a:a['fork']>.38 and not a['freight'])
            take('up',lambda a:a['freight'] and a['cart'][0]>26)
            take('back',lambda a:a['freight'] and abs(a['payload'][2])<1.1)
            take('turn',lambda a:abs(a['rackAngle'])<55)
            take('down',lambda a:abs(a['rackAngle'])<6)
            take('near',lambda a:a['cart'][0]<24)
            take('lane',lambda a:a['cart'][0]<15)
            take('apron',lambda a:a['cart'][0]<9)
            take('lift',lambda a:a['cart'][0]<6.47)
            take('deck',lambda a:a['cart'][0]<1)
            take('in',lambda a:a['slot'][i]>0)
            run=[track[prefix+k] for k in ('up','back','turn','down','near','lane','apron','lift','deck')]
            cargo=run[0]['onForks']
            assert all(item['onForks']==cargo for item in run)
            assert [b['u'] for b in cargo]==([4,1,1,1,1] if crop else [1]*(4 if i else 8))
            assert track[prefix+'in']['slot'][i]==sum(b['u'] for b in cargo)
            assert abs(run[0]['rackAngle'])>86 and abs(run[-1]['rackAngle'])<.5
            if track[prefix+'align']['palletRoots'] is not None:
                inventory=track[prefix+'align']['palletRoots']
                rack=[box for box in inventory if abs(box['at'][0]-(185 if not i else -185))<.1
                      and abs(box['at'][1]-2750.)<.1]
                assert len(rack)==1 and rack[0]['active'],inventory
                tid=rack[0]['root']
                for item in [track[prefix+'insert'],*run]:
                    versions=[box for box in item['palletRoots'] if box['root']==tid]
                    assert len(versions)==1 and versions[0]['collision']==rack[0]['collision'],item
                    assert versions[0]['active']
                    assert len(item['palletRoots'])==len(inventory)
                assert abs(versions[0]['at'][1])<100.
                print('rack to hold',prefix,tid,rack[0]['collision'],'same roots at',len(run)+2,'poses')
        t.wait(lambda a:not a['busy'],'park',18)
        t.pause(.6);t.mark('parked')
if __name__=='__main__':
    v,n,route=sys.argv[1:]
    assert route in ('greenhouse','relief')
    follow(v,n,route=='greenhouse')
