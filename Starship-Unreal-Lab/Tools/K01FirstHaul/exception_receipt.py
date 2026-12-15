"""Replay a real arrival to check the conveyor, rack and failed warehouse receipt.
Never touch the player's profile or a previous test world.
"""
from exceptions import *
from flight_marker import SLOT
from meadow_glass import blake3

def run(version,trial):
    c=Cockpit(version,ident(trial),ident(trial),1080,6,timeout=122)
    source=OUT/'tests'/'safe174-2'
    ix=load(source/'order.json')['arrival']['id']
    origin=source/f'state-{ix:03}.json'
    data=load(origin)['data']
    assert data['flight']['dock']=='relay' and data['crew_view']['seated']
    assert data['stage']=='rendezvous' and data['state_schema']==9 and not data['credits']
    body=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    envelope=dict(engine='unreal',version=9,payload=body,blake3=blake3(body.encode()).hexdigest())
    path=c.user/SLOT
    assert path.resolve().is_relative_to(c.user.resolve()) and not any(c.user.iterdir())
    path.parent.mkdir(parents=True)
    with path.open('x',encoding='utf8') as f:json.dump(envelope,f,ensure_ascii=False)
    c.deferred['checkpoint.json']=dict(name=origin.name,sourceHash=digest(origin),testHash=digest(path))
    with c:
        t=Pilot(c)
        a=open_save(t)
        assert a['dock']=='relay' and a['slot']==t.volume and a['credits']==0
        if not enabled(a,'交付并卸货'):t.press('作业')
        p=twice(t,'交付并卸货','paid')
        t.bill(p)
        assert p['pending']==12 and p['data']['paid']==['BR-001']
        c.key('C');t.pause(.45)
        if int(version.removeprefix('crossing'))>=176:
            queue=t.mark('before-release')
            assert queue['busy'] and queue['dock']=='relay' and not queue['move']
        on_belt(t)
        if int(version.removeprefix('crossing'))>=176:
            # First attempt while it is physically on the rollers.
            t.wait(lambda s:s['busy'] and not s['pending'],'last box released',34)
            t.pause(.84)
            c.key('C');t.pause(.32)
            rollers=t.mark('last-roller')
            assert rollers['busy'] and rollers['receivingFeed'] and not rollers['pending']
            assert rollers['data']['economy']['dispatch']['ticket']['posted']==8
            assert rollers['dock']=='relay' and not rollers['move']
            # Second attempt when paid and posted but not yet clear to depart.
            t.pause(3.34)
            c.key('C');t.pause(.26)
            gate=t.mark('last-cart')
            assert gate['busy'] and gate['returning'] and not gate['pending']
            assert gate['dock']=='relay' and not gate['move'] and gate['credits']==1130
        t.wait(lambda s:not s['busy'],'completed unloading',44)
        t.pause(.48)
        end=t.mark('paid-once')
        t.bill(end)
        assert end['stock']==t.volume and end['pending']==0 and end['credits']==1130
        after=payload(c)
        assert after['paid']==['BR-001'] and after['credits']==1130
        assert len([m for m in after['economy']['ledger'] if m['kind']=='contract'])==1
        print('receipt checkpoint ok',end['stock'],after['credits'])
def verify_source(target,origin,trial):
    """Carry the failed-write evidence forward only across a known art-only delta."""
    from project59 import REL
    v,old=map(ident,(target,origin))
    root=OUT/'tests'/ident(trial)
    prior,current=[load(REL/(name+'-play-source.json')) for name in (old,v)]
    left,right=prior['playerInputs'],current['playerInputs']
    assert left.keys()==right.keys() and len(left)>0
    delta=sorted(k for k in left if left[k]!=right[k])
    assert delta==['WayfarerRuntime/Private/WayfarerEntry.h','WayfarerRuntime/Private/WayfarerHangarSigns.cpp'],delta
    assert load(root/'start.json')['programme']==prior['gameSourceHash']
    end=load(root/'end.json')
    assert end['exit']==0 and not end['exception'] and end['normalWindowChecks']>0
    sequence=load(root/'order.json')
    rows={}
    for k,posted,pending,busy in [
        ('reloaded',0,0,False),('paid',0,12,True),('before-release',0,12,True),
        ('rack-feeding',0,4,True),('rack-write-denied',0,4,True),('rack-posted',8,4,True),
        ('last-roller',8,0,True),('last-cart',None,0,True),('paid-once',None,0,False)]:
        visit=root/f"state-{sequence[k]['id']:03}.json"
        a=load(visit)
        game=a['data']
        assert a['dock']=='relay' and not a['move']
        assert a['busy']==busy and a['pending']==pending
        issued=(k!='reloaded')
        assert game['paid']==(['BR-001'] if issued else [])
        assert game['credits']==a['credits']==(1130 if issued else 0)
        ledger=[m for m in game['economy']['ledger'] if m['kind']=='contract']
        assert len(ledger)==int(issued)
        ticket=game['economy']['dispatch']['ticket']
        if posted is None:assert not ticket and sum(a['stock'])==12
        else:assert ticket['posted']==posted
        if k in ('last-roller','rack-write-denied'):assert a['receivingFeed']
        if k=='last-cart':assert a['returning']
        rows[k]=dict(stateSHA256=digest(visit),postedWhileOpen=posted,pending=pending,busy=busy,
                     paid=game['credits'],time=a['time'])
    times=[s['time'] for s in rows.values()]
    assert all(b>a for a,b in zip(times,times[1:]))
    result=dict(replayed=False,trial=trial,observedSource=prior['gameSourceHash'],checkedSource=current['gameSourceHash'],
        changedInputs=delta,sharedSourceCount=len(left)-len(delta),states=rows)
    store(REL/(v+'-rack-evidence.json'),result)
    print('Previous checkpoint confirmed:',trial,result['sharedSourceCount'],'unchanged inputs.',rows['paid-once']['paid'])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Require assertions')
    if sys.argv[1]=='--check-existing':verify_source(*sys.argv[2:])
    else:run(*sys.argv[1:3])
