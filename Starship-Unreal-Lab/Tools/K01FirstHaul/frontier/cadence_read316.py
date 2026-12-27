"""Reduce original no-video counter streams into fixed, reproducible input and handoff windows."""
import sys, re, json, hashlib, math
from pathlib import Path
import numpy as np
TESTS=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul/tests'
def read(p):return json.loads(p.read_bytes())
def active_view(items,frames,clock,first,last):
    """The observer samples at about 10Hz. Distinct feed timestamps are a lower
    bound, never the monitor's exact FPS. Also report wall time in long frames."""
    spans=list((a,b) for a,b in (
            (clock['working-page'][1],clock['second-helm'][0]),
            (clock['second-page'][1],last)) if b>a)
    def inside(t):return any(a<=t<b for a,b in spans)
    rows=[s for s in items if inside(s['time']) and s['busy'] and not s['waiting'] and not s['stopView']]
    assert len(rows)>55 and any(s['time']<=first for s in rows) and any(s['time']>first for s in rows)
    ages=np.array([s['time']-s['feedAt']for s in rows])
    stamps=np.array([s['feedAt']for s in rows])
    assert np.all(np.diff(stamps)>=0) and all(s['monitor'] for s in rows)
    px=np.array([t[1]*1000 for t in frames if inside(t[0])])
    block=px[px>33.3]
    stats=lambda x:[round(float(y),3)for y in np.percentile(x,[50,95,100],method='inverted_cdf')]
    return dict(sensorSamples=len(rows),observedUpdates=len(set(stamps)),ageMs=stats(1000*ages),
                ageAbove250=int((ages>.250).sum()),ageAbove500=int((ages>.5).sum()),
                measuredSeconds=round(float(px.sum()/1000),3),n=len(px),frameMs=stats(px),
                percentTimeInFramesOver33=round(float(100*block.sum()/px.sum()),2),
                excessSeconds=round(float((block-33.3).sum()/1000),3),
                feedIntervalFloorMs=65,notes='Sensor age and frame ms are median/P95/max. Excludes landing view and switches. Distinct feeds are a lower bound sampled by the observer.')

def open_profile(samples,when,ms,bins,span):
    """The first page and the four frames following its camera request.
    Counters are measured in the preceding UE frame. Wait is not GPU time.
    Preserve the peak of the entire window even if it is off the usual mark.
    """
    a,b=span
    q=[s for s in samples if s['monitor'] and a-.02<=s['feedAt']<b and a-.02<=s['time']<=b+.2]
    visible=np.flatnonzero((when>=a)&(when<b))
    if not len(visible):raise ValueError('missing first work frame interval')
    biggest=int(visible[np.argmax(ms[visible])])
    pre=[s for s in samples if s['cover'] and s['time']<a]
    updates=sorted({s['feedAt']for s in pre if s['feedAt']>0 and s['feedAt']<=s['time']})
    marker=int(np.searchsorted(when,q[0]['feedAt'])) if q else None
    return dict(longestMs=round(float(ms[biggest]),3),atFrame=biggest+1,
        gameWaitRenderRhiMs=bins[biggest].tolist(),firstCaptureFrame=marker+1 if marker is not None else None,
        peakFrameOffset=biggest-marker if marker is not None else None,coverSamples=len(pre),
        observedCaptureStampsBeforeOpen=len(updates),
        firstSampleToWorkS=round(float(a-when[0]),3),lastHiddenAgeAtBootS=round(float(when[0]-updates[-1]),4) if updates else None,
        notes='Capture stamps before opening are observer samples only. They do not count draws before observation starts or prove GPU completion.')

def report(label):
    assert re.fullmatch(r'cadence[0-9]{3,4}(?:unload|load)-[a-f0-9]{6}',label)
    path=TESTS/label
    assert path.resolve()==path
    evidence=read(path/'done.json')
    for name,digest in evidence['hashes'].items():
        assert (path/name).resolve().parent==path and hashlib.sha256((path/name).read_bytes()).hexdigest()==digest
    start=read(path/'start.json')
    assert not start['screenCaptured'] and not start['osInput'] and start['programme']==evidence['source']
    fin=read(path/'end.json')
    assert fin['exit']==0 and fin['normalWindowChecks']>0 and fin['lastLayout'][:2]==[0,0] and '-ResX=1920'in start['args'] and '-ResY=1080'in start['args'] and fin['videoFrames']==0
    times=np.load(path/'frameclock.npy',allow_pickle=False)
    bins=np.load(path/'thread-bins.npy',allow_pickle=False).astype(int)*2
    when=times[:,0];ms=times[:,1]*1000
    assert bins.shape==(len(times),4) and np.all(np.diff(when)>0)
    samples=read(path/'samples.json')
    idx=np.array([s['time'] for s in samples])
    intervals=read(path/'intervals.json')
    events={s:(a,b)for s,a,b in intervals}
    active=next(q for q in samples if q['busy'] and q['pending']==12)
    first=next(q for q in samples if q['busy'] and q['pending']==4 and q['time']>active['time'])
    last=next(q for q in samples if q['busy'] and not q['pending'] and q['time']>first['time'])
    stop=next(q for q in samples if not q['busy'] and not q['pending'] and q['time']>last['time'])
    windows={k:[v] for k,v in events.items()}
    for name,tags in {'turns':['turn','turn-back','loaded-turn','loaded-turn-back'],
                      'pages':['work','working-page','second-page'],'coldPages':['first-work'],
                      'coldTurns':['first-turn','first-turn-back']}.items():
        windows[name]=[events[k]for k in tags]
    fo=events['operate'][0];begin=events['first-helm'][0]
    def sec(x):return round(x-fo,4)
    windows.update(boot=[(when[0],begin)],cargo=[(fo,stop['time'])],
          case1=[(first['time']-.68,first['time']+.68)],case2=[(last['time']-.68,last['time']+.68)],
          carry=[(active['time']+1,first['time']-.68),(first['time']+.68,last['time']-.68)],
          returnCart=[(last['time']+.68,stop['time'])],park=[(stop['time']-.48,stop['time']+.48)],
          operations=[(events['turn'][0],stop['time']+.48)],all=[(begin,stop['time']+.48)])
    measured=read(path/'counters.json')
    io=measured['io'];gp=measured['device'];assert io and gp
    writes=[a[0]for b,a in zip(io,io[1:])if a[5]!=b[5] and a[5]]
    reads=[(a[0],a[2]-b[2]) for b,a in zip(io,io[1:]) if a[2]>b[2]]
    windows['saveNear']=[(t-.12,t+.12)for t in writes if fo<=t<=stop['time']]
    windows['ioRead']=[(t-.1,t+.1)for t,n in reads if 65536<=n and fo<=t<=stop['time']]
    def mask(q):return np.asarray([any(a<=t<b for a,b in q)for t in when])
    def stats(f):
        assert f.any()
        x=ms[f]
        p=np.percentile(x,[50,95,99,100],method='inverted_cdf')
        return dict(n=len(x),p50=round(float(p[0]),2),p95=round(float(p[1]),2),p99=round(float(p[2]),2),max=round(float(p[3]),2),
             over33=int((x>33.3).sum()),over50=int((x>50).sum()),over100=int((x>100).sum()),
             threads=np.percentile(bins[f],95,axis=0,method='inverted_cdf').tolist())
    groups={k:stats(mask(w))for k,w in windows.items()if w and mask(w).any()}
    best=np.where(mask(windows['all']))[0]
    details=[]
    for j in sorted(best,key=lambda z:-ms[z]):
        if len(details)>=16 and ms[j]<=50:break
        t=when[j];q=samples[min(len(samples)-1,idx.searchsorted(t))]
        g=min(gp,key=lambda a:abs(t-a[0]))
        nearest=min([abs(t-a) for a in writes],default=None)
        details.append(dict(frame=int(j)+1,t=sec(t),duration=round(float(ms[j]),2),threads=bins[j].tolist(),around=bins[max(j-2,0):j+3].tolist(),
             gpu=g[1:],gpuOffset=sec(g[0])-sec(t),saveDistance=round(nearest,4) if nearest is not None else None,
             readBytes=sum(n for a,n in reads if t-.1<a<t+.1),pending=q['pending'],phase=q['phase'],mode=q.get('modeName'),
             inWindow=[k for k,w in windows.items()if any(a<=t<b for a,b in w)],precache=q['preloadCompute']))
    dev=np.array([r[1:] for r in gp if begin<r[0]<stop['time']])
    raw=read(path/'view.json')
    yaw={tag:round((top-v+180)%360-180,2)for tag,v,top,_ in raw}
    feed=active_view(samples,times,events,first['time'],last['time'])
    page=open_profile(samples,when,ms,bins,events['first-work'])
    proof=dict(label=label,feed=feed,firstOpen=page,version=evidence['version'],mode=evidence['mode'],origin=read(path/'origin.json'),groups=groups,
             windows={k:[[sec(l),sec(h)] for l,h in v]for k,v in windows.items()},yaw=yaw,
             externalGpuP95=round(float(np.percentile(dev[:,1],95)),2),clientGpuP95=round(float(np.percentile(dev[:,0],95)),2),
             deviceWindows=len(dev),writes=[sec(t)for t in writes],handoff=[sec(a['time'])for a in (first,last,stop)],peakFrames=details,
             method='1080p, no recording. QPC frame duration. Prior UE game, wait, render and RHI in 2 ms bins. Overlapping windows. Process read counts include non-disk IO. GPU is an interval counter. Boot includes restore/title.')
    with (path/'profile.json').open('w',encoding='utf-8')as f:json.dump(proof,f,ensure_ascii=False,indent=1)
    print(label,yaw,proof['clientGpuP95'],proof['externalGpuP95'])
    for k in ['boot','coldPages','turns','pages','case1','case2','returnCart','cargo','operations','all']:
        d=groups[k];print(k,d['n'],d['p95'],d['max'],d['over50'],d['over100'],d['threads'])
    for a in details[:3]:print(a['t'],a['duration'],a['threads'],a['inWindow'],a['readBytes'],a['saveDistance'])
    return proof
def compare(labels):
    """Recompute both sides. Keep outliers, never gate the result on a pooled percentile."""
    rows=[];versions=set();sides=set();bases={}
    assert len(labels)>=4 and len(labels)%2==0
    for label in labels:
        x=report(label)
        ver,mode=x['version'],x['mode']
        assert mode in {'load','unload'} and re.fullmatch(r'crossing[0-9]{3,4}',ver)
        assert label.startswith('cadence'+ver[8:]+mode+'-') and x['origin']['trial']==mode
        assert (ver,mode) not in sides
        sides.add((ver,mode));versions.add(ver)
        path=TESTS/label
        start=read(path/'start.json')
        normal=read(TESTS.parent/(ver+'-play')/'inputs.json')
        instrument=read(TESTS.parent/(ver+'-fixture')/'inputs.json')
        assert normal['gameSourceHash']==instrument['gameSourceHash']==start['programme']
        assert start['exe']==instrument['exe'] and instrument['observer'] and not normal['observer']
        assert normal['inputs']==normal['playerInputs']==instrument['playerInputs']
        assert sorted(Path(k).name for k,v in instrument['inputs'].items()if normal['inputs'].get(k)!=v)==[
            'WayfarerClientHUD.cpp','WayfarerGameRuntime.cpp','WayfarerRuntime.cpp']
        preset=[s for s in start['args'] if not s.startswith('-UserDir=')]
        route=[t[0] for t in read(path/'intervals.json')]
        assert len(x['yaw'])==3 and all(abs(d-41.8)<.15 for d in x['yaw'].values())
        shared=dict(start['mounts'])
        assert shared.pop('WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe')==instrument['exe']
        assert len(shared)==38
        identity=(preset,x['origin'],shared,route)
        assert bases.setdefault(mode,identity)==identity, 'mismatched run settings, save, mounted pack or input order'
        g=x['groups']
        count=g['operations']
        rows.append(dict(version=ver,mode=mode,label=label,source=normal['gameSourceHash'],player=normal['exe'],
             observer=instrument['exe'],summaryHash=hashlib.sha256((path/'profile.json').read_bytes()).hexdigest(),
             captureHash=hashlib.sha256((path/'done.json').read_bytes()).hexdigest(),
             feed=x['feed'],passedHot=count['p95']<=33.3 and count['over100']==0,
             groups={k:g[k] for k in ['boot','coldTurns','coldPages','turns','pages','operate','case1','case2','carry','returnCart','park','operations','all']},
             clientGpuP95=x['clientGpuP95'],externalGpuP95=x['externalGpuP95']))
    assert len(versions)*2==len(sides) and all((v,m)in sides for v in versions for m in ('load','unload'))
    last=TESTS/labels[-1]
    result=dict(trials=rows,scope='1080p, isolated Shipping observer, no recording. Startup/restore and first F3 separate from hot operations. No full voyage or stress exclusion.',
        settings=bases['load'][0],saves={m:b[1] for m,b in bases.items()})
    (last/'comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),encoding='utf8')
    print('checked',len(rows),'hot P95/max',[(r['version'],r['mode'],r['groups']['operations']['p95'],r['groups']['operations']['max'],r['passedHot'])for r in rows])
    return result

def quality(ori,after):
    from PIL import Image
    tests=TESTS;rd=read
    versions=[]
    def parse(p):
        assert re.fullmatch(r'artwork[0-9]{3,4}-[a-f0-9]{6}',p)
        r=tests/p;q=rd(r/'visual.json')
        assert r.resolve()==r
        for n,h in q['hashes'].items():
            assert (r/n).resolve()==r/n and (r/n).parent==r and hashlib.sha256((r/n).read_bytes()).hexdigest()==h
        st=rd(r/'start.json');end=rd(r/'end.json')
        assert not st['screenCaptured'] and not st['osInput'] and not end['exception'] and end['exit']==0 and end['videoFrames'] and q['fps']==3
        tm=np.load(r/'frameclock.npy',allow_pickle=False)
        v={}
        for k,x,y in rd(r/'intervals.json'):
            f=tm[(tm[:,0]>=x)&(tm[:,0]<y),1]*1000
            assert len(f)>1
            v[k]=dict(n=len(f),p95=round(float(np.percentile(f,95,method="inverted_cdf")),2),max=round(float(max(f)),2))
        versions.append(dict(id=p,programme=q['source'],version=q['version'],fps=q['fps'],measured=v,
                             frames=end['videoFrames'],skipped=end['skipped'],hashes=q['hashes']))
        return rd(r/'origin.json')
    assert parse(ori)==parse(after)
    assert all(x['skipped']==0 for x in versions)
    def photo(dirid,tag):
        with Image.open(tests/dirid/(tag+'.png'))as im:
            assert im.size==(1920,1080)
            return np.asarray(im.convert("RGB"),dtype=np.float32)
    checks={}
    for tag in ('cold','warm'):
        delta=abs(photo(ori,tag)-photo(after,tag))
        checks[tag]={}
        for key,box in [('whole',delta),('hold',delta[204:589,84:1032]),('cargo',delta[220:548,1092:1850]),('back',delta[620:971,85:1032])]:
            checks[tag][key]=dict(mean=round(float(box.mean()),8),p99=round(float(np.percentile(box,99)),2),over15=int((box>15).sum()),differingChannels=int(np.count_nonzero(box)),max=int(box.max()))
    segments={}
    for k in ('lift','slot','full','leave','back','helm','again','return'):
        pic=photo(after,k); part=pic[204:589,84:1032]
        segments[k]=[round(float(pic.mean()),2),round(float(part.std()),2)]
        assert part.std()>9 and pic.mean()>4, (k,segments[k])
    diff={}
    for a,b in [('lift','slot'),('slot','full'),('full','leave'),('leave','back'),('back','helm'),('helm','again'),('again','return')]:
        d=np.abs(photo(after,a)[204:589,84:1032]-photo(after,b)[204:589,84:1032])
        diff[a+'-'+b]=round(float(d.mean()),2)
    assert min(diff.values())>.15,diff
    result=dict(visual=versions,perChannel=checks,motion=segments,motionDiff=diff,
                note='Independent 3 fps internal observation only. Do not pool with no-capture timings. Same view and source save. Changes measured in the screen region occupied by the bay pane.')
    (tests/after/'control.json').write_text(json.dumps(result,ensure_ascii=False,indent=1),'utf8')
    print([v['measured'] for v in versions],[v['hold'] for v in checks.values()],diff)

if __name__=='__main__':
    if sys.argv[1:2]==['--compare']:compare(sys.argv[2:])
    elif sys.argv[1:2]==['--visual']:quality(*sys.argv[2:])
    else:
        for folder in sys.argv[1:]:report(folder)
