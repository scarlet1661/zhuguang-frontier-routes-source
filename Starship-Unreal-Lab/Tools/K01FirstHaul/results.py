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

def follow(version,tags):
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
            assert o['first-ready']['slot']==o['first-paid']['slot']==[8,0,0,0,0]
            assert o['first-zero-c']['pending']==0 and o['first-zero-c']['busy']
            assert o['first-returning']['busy'] and not o['first-returning']['pending']
            changes=[]
            for k in ('first-paid','first-other-port','first-revisit','first-harvest-reserved','after-crop'):
                q=o[k]
                h=q['frontier']
                assert h['delivered']==h['player_units']==8
                changes.append((q['market']['cycle'],q['meadow']['food'],h['phase']))
            assert changes==[(1,2,'restoring'),(2,10,'recovered'),(3,18,'recovered'),(3,10,'recovered'),(4,18,'recovered')]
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
    follow(clean_name(sys.argv[1]),sys.argv[2:])
