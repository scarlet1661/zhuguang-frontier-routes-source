"""Correlate the isolated captures with packaged content, time and final saved contracts."""
from edition import *
from pace import analyse

def evidence(version, path, spec):
    test=load(path/'start.json')
    end=load(path/'end.json')
    assert test['programme']==spec['source'] and test['mounts'].keys()==spec['mounts'].keys()
    assert [k for k,h in spec['mounts'].items() if test['mounts'][k]!=h]==[EXE]
    assert Path(test['user']).resolve()==(OUT/'profiles'/path.name).resolve()
    assert not test['existing'] and not test['screenCaptured'] and not test['osInput']
    assert test['exe']==load(OUT/(version+'-fixture')/'inputs.json')['exe']
    assert end['exit']==0 and end['normalWindowChecks']>0 and not end['exception']
    assert not end['skipped']
    save=Path(test['user'])/'Saved/WayfarerRuntime/campaign-unreal.json'
    obj=json.loads(load(save)['payload'])
    assert obj['stage']=='available' and obj['loaded']==0
    contracts=[x for x in obj['economy']['ledger'] if x['kind']=='contract']
    assert obj['paid']==[x['id'] for x in contracts]
    assert len(set(obj['paid']))==len(contracts)
    assert obj['credits']==sum(x['delta'] for x in contracts)
    assert all(x['delta']==x['terms']['gross']-x['terms']['service'] and x['loss']==0 for x in contracts)
    return obj, dict(pid=end['pid'],offscreenChecks=end['normalWindowChecks'],capture=end['videoFrames'],
        stage=obj['stage'],balance=obj['credits'],contracts=contracts,location=obj['flight']['dock'],saveFileSHA256=digest(save))

def input_windows(path):
    # Real time around Slate dispatch. Include the *next* two frames even if a hitch
    # delays them. These measurements localize a pause, they do not establish cause.
    import numpy as np
    d=np.load(path/'frameclock.npy')
    assert np.all(np.diff(d[:,0])>=0)
    events=load(path/'events.json')
    clicks=[e for e in events if e.get('op')=='click']
    windows=[]
    for e in clicks:
        i=int(np.searchsorted(d[:,0],e['time']))
        assert 0<i<len(d)-1
        j=max(i+3,int(np.searchsorted(d[:,0],e['time']+1.25)))
        w=d[i:j,1]*1000
        windows.append(dict(label=e['value'],time=e['time'],longestMs=round(float(w.max()),2),
                            over100=int((w>100).sum()),frames=len(w)))
    assert all(sum(1 for w in windows if w['label']==k)==1 for k in ('开始游戏','接取委托','一键装货','交付并卸货','查看新订单'))
    return windows

def resume_bill(version,first,tag,spec):
    """Cross-process chain at an already paid, parked order. Do not splice
    together films. Preserve the separate captures, inputs and identifiers."""
    path=OUT/'tests'/clean_name(tag)
    receipt=load(path/'continuation.json')
    assert receipt['prior']==first.name
    for k in ('samples','order','events'):
        assert receipt[k]==digest(first/(k+'.json'))
    start,stop=load(path/'start.json'),load(path/'end.json')
    origin=load(first/'start.json')
    for k in ('user','exe','programme','mounts'):
        assert start[k]==origin[k]
    assert 'campaign-unreal.json' in start['existing']
    assert not start['osInput'] and not start['screenCaptured']
    assert stop['exit']==0 and stop['normalWindowChecks']>0 and not stop['exception'] and not stop['skipped']
    assert stop['pid']!=load(first/'end.json')['pid']
    assert start['programme']==spec['source']
    def clicks(p):
        return [e['value'] for e in load(p/'events.json') if e.get('op')=='click']
    a,b=clicks(first),clicks(path)
    assert a.count('开始游戏')==1 and b.count('继续游戏')==1
    assert b.index('继续游戏')<b.index('查看新订单')<b.index('接取委托')
    for action in ('接取委托','一键装货','交付并卸货'):
        assert a.count(action)==b.count(action)==1
    old,new=load(first/'order.json'),load(path/'order.json')
    samples=load(first/'samples.json')
    first_job=old['paid']
    assert old['start']['credits']==0 and old['start']['dock']=='haven'
    assert old['paid-c']['pending']==8 and old['paid-c']['dock']=='meadow'
    stored=[8,0,0,0,0]
    assert first_job['stock']==[0]*5 and first_job['slot']==stored and first_job['credits']==1030
    assert first_job['pending']==8 and first_job['frontier']['phase']=='shortage'
    # The cart reaches the fork scale, never the back shelf. Inspect the
    # observed sweep rather than claiming the missed camera trigger passed.
    hand=next(q for q in samples if q['sending'] and q['phase']==3 and
              q['pending']==8 and abs(q['cart'][0]-17.50)<.002 and abs(q['rackAngle'])>87)
    assert not sum(hand['slot']) and not sum(hand['stock'])
    released=next(q for q in samples if q['sending'] and q['returning'] and not q['pending'])
    assert released['stock']==stored and released['busy'] and released['time']>hand['time']
    assert samples[-1]['stock']==stored and not samples[-1]['busy']
    assert samples[-1]['time']<new['first-reloaded']['time']
    for k in ('first-reloaded','first-restored-receipt'):
        z=new[k]
        assert z['stock']==stored and not sum(z['slot']) and not z['busy']
        assert z['job']==first_job['job'] and z['stage']=='settled' and z['credits']==1030
        assert z['frontier']['delivered']==8 and z['frontier']['repair_cycle']==1 and not z['dispatch']['ticket']
    assert new['first-next']['stage']=='available'
    transfer={**{'first-'+k:v for k,v in old.items()},**new}
    return transfer,dict(tag=tag,prior=first.name,pid=stop['pid'],previousSaveSHA256=receipt['save'],
                         manualFirstRun=False,initialExit='camera wait expired after real unload',
                         checks=stop['normalWindowChecks'],firstHandoff=hand['time'],firstReturn=released['time'])

def cultivation_metrics(path,version):
    """World load measurements, distinct from timing after player control."""
    from math import isfinite
    fields=('cropTris','cropCpu','cropWait','cropMount')
    samples=load(path/'samples.json')
    measures={tuple(row[k] for k in fields) for row in samples if row.get('cropTris',0)>0}
    assert len(measures)==1,(path,len(measures))
    tris,cpu,wait,mount=measures.pop()
    assert all(isfinite(x) for x in (cpu,wait,mount)) and min(cpu,mount)>0 and wait>=0
    if version=='crossing177':
        # Measured in the pre-async independent cultivation mesh.
        assert tris==3655812,tris
    exposed=[row for row in samples if not row['cover']]
    assert exposed and all(row.get('cropTris')==tris for row in exposed)
    return dict(triangles=tris,workerMs=round(cpu,2),mainWaitingMs=round(wait,2),mountMs=round(mount,2))

def follow(version,tags,continued=None):
    DST=destination(version)
    movie,quiet,farm,*repeats=map(clean_name,tags)
    assert len(set(tags))==len(tags)
    root=OUT/(version+'-play')
    rec=validate(version,movie)
    s=load(root/'startup.json')
    assert s['entry']['WorkingDirectory']==str(DST/'Windows') and s['hashesBeforeAfter']==len(rec['files'])
    assert s['normalWindowChecks']>0 and not (DST/'PlayerData').exists()
    summary=dict(source=rec['source'],editionFiles=len(rec['files']),mounts=len(rec['mounts']),
                 observerDelta=rec['observerDiff'],runs={},humanFirstRun=False,assisted=True)
    for tag in (movie,quiet,farm,*repeats):
        path=OUT/'tests'/tag
        state,item=evidence(version,path,rec)
        o=load(path/'order.json')
        if int(version.removeprefix('crossing'))>=177:
            item['rowBuild']=cultivation_metrics(path,version)
        summary['runs'][tag]=item
        if tag!=farm:
            assert state['flight']['dock']=='relay'
            assert [(x['order'],x['delta']) for x in item['contracts']]==[('relief',1130)]
            assert o['start']['dock']=='haven' and o['start']['credits']==0 and not sum(o['start']['slot'])
            assert o['accepted']['stage']=='loading'
            assert o['load-start']['pending']==12
            assert o['loaded-hold']['slot']==o['paid']['slot']==[8,4,0,0,0]
            assert o['paid']['credits']==1130 and o['paid']['pending']==12
            assert sum(o['finished']['slot'])==0 and o['finished']['stock']==[8,4,0,0,0]
            assert o['next']['stage']=='available' and not o['next']['busy']
            pace=analyse(tag)
            assert pace==load(path/'pace.json')
            assert bool(item['capture'])==(tag==movie)
            assert 15<=pace['cruise']['duration']<=25
            item['timing']=pace
            item['inputs']=input_windows(path)
            assert [v['label'] for v in item['inputs']]==[v['label'] for v in summary['runs'][movie]['inputs']]
            item['waitingAfterViewingWorkScreen']={}
            for op,screen in [('load','loaded-hold'),('unload','unload-progress')]:
                when=o[screen]['time']
                parked=next(a for a in load(path/'samples.json') if a['time']>=when and not a['busy'])
                item['waitingAfterViewingWorkScreen'][op]=round(parked['time']-when,2) if o[screen]['busy'] else 0.
        else:
            assert [(x['order'],x['delta']) for x in item['contracts']]==[('greenhouse',1030),('meadow_return',910)]
            assert state['flight']['dock']=='haven'
            if continued:
                assert continued not in tags
                o,join=resume_bill(version,path,continued,rec)
                path=OUT/'tests'/continued
                item['continuation']=join
            assert o['first-ready']['slot']==o['first-paid']['slot']==[8,0,0,0,0]
            assert o['first-zero-c']['pending']==0 and o['first-zero-c']['busy']
            if continued:
                assert join['firstHandoff']<join['firstReturn']<o['first-reloaded']['time']
                assert o['returning']['busy'] and not o['returning']['pending']
            else:
                assert o['first-returning']['busy'] and not o['first-returning']['pending']
            changes=[]
            for k in ('first-reloaded' if continued else ('first-finished' if 'dispatch' in state['economy'] else 'first-paid'),'first-other-port','first-revisit','first-harvest-reserved','after-crop'):
                q=o[k]
                h=q['frontier']
                assert h['delivered']==h['player_units']==8
                changes.append((q['market']['cycle'],q['meadow']['food'],h['phase']))
            last=18
            if 'dispatch' in state['economy']:
                ns=state['economy']['dispatch']['nursery']
                assert ns['sparesUsed']==2 and ns['harvest']==20 and ns['handoff']==8
                assert not state['economy']['dispatch']['ticket']
                assert o['after-crop']['dispatch']['nursery']==ns
                assert o['first-paid']['frontier']['player_units']==0
                last=8
            assert changes==[(1,2,'restoring'),(2,10,'recovered'),(3,18,'recovered'),(3,10,'recovered'),(4,last,'recovered')]
            assert [x['cycle'] for x in state['economy']['ledger'] if x['kind']=='market_tick']==[1,2,3,4]
            ctrl=load(path/'market-controls.json')
            assert not ctrl['sameDock'] and ctrl['afterSame']['phase']=='restoring' and not ctrl['afterSame']['externalUnits']
            assert ctrl['missing']['foodStock']==7 and '8 U' in ctrl['oneShort']
            item.update(greenhouse=changes,localCopyControls=['sameDock','underStock'])
    take=OUT/'tests'/movie
    capture=load(take/'capture.json')
    assert capture['sha256']==digest(take/'continuous.mp4')
    assert capture['source']==summary['runs'][movie]['capture']
    assert capture['rate']==30 and 0<capture['peak']<1
    summary['film']={k:capture[k] for k in ('duration','frames','source','maxCaptureGapMs','sound','sha256')}
    assert len(summary['runs'])==len(tags)
    assert len(set(s['pid'] for s in summary['runs'].values()))==len(tags)
    store(root/'acceptance.json',summary)
    print('Verified captures, configurations, saves and ledgers:',[(n,d['balance'],d.get('waitingAfterViewingWorkScreen')) for n,d in summary['runs'].items()])

if __name__=='__main__':
    if not __debug__:raise RuntimeError("Require assertions")
    tags=sys.argv[2:]
    joined=None
    if '--continued' in tags:
        assert tags[-2]=='--continued'
        tags,joined=tags[:-2],clean_name(tags[-1])
    follow(clean_name(sys.argv[1]),tags,joined)
