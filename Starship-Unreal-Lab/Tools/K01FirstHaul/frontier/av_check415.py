"""Read the three clocks and captured events offline. Synthetic profiles only."""
import hashlib,json,subprocess
from pathlib import Path
import numpy as np

def rd(p):
    return json.loads(p.read_bytes())

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def stats(f,a,b):
    v=f[(a<=f[:,0]) & (f[:,0]<=b)]
    assert len(v)>=2 and (np.diff(v[:,0])>0).all()
    ms=v[:,1]*1000
    return dict(n=len(ms),seconds=round(float(b-a),3),median=round(float(np.median(ms)),3),
                p95=round(float(np.percentile(ms,95)),3),max=round(float(ms.max()),3),
                over50=int((ms>50).sum()),over100=int((ms>100).sum()),
                peakAt=round(float(v[ms.argmax(),0]-a),4))

def stage(folder,history=False):
    a=rd(folder/'start.json');e=rd(folder/'end.json')
    assert e['exit']==0 and not e['exception'] and not a['screenCaptured'] and not a['osInput']
    stamps=np.load(folder/'frameclock.npy')
    assert np.allclose(np.diff(stamps[:,0]),stamps[1:,1],atol=.00001)
    title=rd(folder/'events.json')[0]['time']
    out=dict(run=folder.name,ticks=len(stamps),programme=a['programme'],
             observerToHUD=round(float(stamps[0,0]-e['origin']),4),
             observerToFirstState=round(title-e['origin'],4),
             beforeTitle=stats(stamps,e['origin'],title),frames=digest(folder/'frameclock.npy'))
    if history:
        o=rd(folder/'order.json')
        out.update(active=stats(stamps,o['title']['time'],o['next']['time']))
        return out
    q=rd(folder/'sync-load.json')
    assert not q['realPlayers'] and q['programme']==a['programme']
    assert q['totalSlot']==[8,8,0,8,0] and q['parked'][6:]==[3,1]
    assert [x[3] for x in q['changes'] if not x[5] and x[4]]==[8,16,24]
    out.update(mode=q['mode'],startToBoard=round(q['board'],4),originToBoard=round(q['seen']-e['origin'],4),
               active=stats(stamps,q['quote'],q['parked'][0]),moving=stats(stamps,q['ordered'][0]+.25,q['parked'][0]),
               events=q['changes'],seed=q['seed'])
    return out

def pair(bare,live,history=False):
    b,l=stage(bare,history),stage(live,history)
    ini=[rd(p/'start.json') for p in [bare,live]]
    for key in ['programme','mounts','exe']:assert ini[0][key]==ini[1][key]
    opt=lambda p:[s for s in p['args'] if s.startswith(('-Res','-Force','-Render','-window'))]
    assert opt(ini[0])==opt(ini[1])
    assert rd(bare/'end.json')['videoFrames']==0 and rd(live/'end.json')['videoFrames']>0
    assert b.get('seed')==l.get('seed')
    def compare(k):
        return {m:round(l[k][m]-b[k][m],3)for m in ['median','p95','max','over50','seconds']}
    result=dict(settings=opt(ini[0]),sameMounts=len(ini[0]['mounts']),bare=b,live=l,delta=compare('active'))
    if not history:result['movingDelta']=compare('moving')
    return result

def media(p,*args):
    return subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),*args,'pipe:1'],
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=60)

def edges(folder):
    cap=rd(folder/'capture.json')
    path=folder/'continuous.mp4'
    assert cap['accepted'] and cap['sha256']==digest(path)
    with np.load(folder/'clock-map.npz') as clock:
        v=clock['video'][:,0]
        source=clock['source']
        labels=clock['labels']
        delivered=clock['delivery']
    assert np.all(np.isfinite(labels)) and np.all(np.diff(source[:,1])==1)
    assert labels.shape[0]==len(source) and len(v)==len(delivered)==cap['frames']
    assert cap['renderer'][:2]==[1280,720]
    assert all(m['errorMs']<=100 and m['score']>=.55 for m in cap['endpoints'])
    changes=np.asarray(rd(folder/'sync-load.json')['changes'])
    changes=changes[np.where(np.diff(changes[:,3])>0)[0]+1]
    hands=np.flatnonzero(np.diff(labels[:,6])<0)+1
    assert len(changes)==len(hands)==3
    # Eight white cells per occupied bay on the decoded 720p trading panel.
    # Read each displayed sample only once, even when the packet duration varies.
    pix=np.frombuffer(media(path,'-an','-vf','crop=564:8:250:442','-fps_mode','passthrough',
                            '-f','rawvideo','-pix_fmt','rgb24'),np.uint8).reshape(-1,8,564,3)
    assert len(pix)==len(v)
    x=np.array([[base+j*21 for j in range(8)] for base in (18,206,394)])
    full=(pix[:,4,x].min(axis=3)>210).all(axis=2)
    pcm=np.frombuffer(media(path,'-map','0:a:0','-ac','2','-ar','48000','-f','f32le'),'<f4').reshape(-1,2).mean(axis=1)
    result=[]
    for k,row in enumerate(hands):
        mark=labels[row,1]-cap['clockStart']
        # The same basket can stay on the trolley for another simulation tick.
        assert abs(changes[k,0]-labels[row,1])<.15 and changes[k,6]==k+1
        hit=np.flatnonzero((v>mark-.35)&(v<mark+.35)&full[:,k])
        frame=int(hit[0])
        assert np.all(full[frame:frame+6,k]) and not np.any(full[frame-6:frame,k])
        assert np.all(full[frame,:k+1]) and not np.any(full[frame,k+1:])
        # Independent decoded audio: find impact, then the latch about 120 ms later.
        offset=np.arange(-.25,.26,.002)
        pos=np.rint((mark+offset)*48000).astype(int)
        power=np.array([np.std(np.diff(pcm[j:j+480])) for j in pos])
        snr=20*np.log10(np.maximum(power,1.e-12)/np.median(power[:55]))
        starts=(snr[:-2]>3)&(snr[1:-1]>3)&(snr[2:]>3)
        j=np.flatnonzero(starts & (offset[:-2]>-.14))[0]
        lock=np.flatnonzero(starts & (offset[:-2]>offset[j]+.080))[0]
        t=float(mark+offset[j]+.005)
        impact=float(offset[lock]-offset[j])
        assert .090<=impact<=.15 and max(snr[j:j+32])>6
        err=float((v[frame]-t)*1000)
        assert abs(err)<=100
        result.append(dict(bay=('01','02','04')[k],units=int(changes[k,3]),ueTick=int(labels[row,0]),
            cargoState=round(float(mark),6),swapSequence=int(delivered[frame,1]),videoFrame=frame,
            videoPTS=float(v[frame]),sound=round(t,6),latchAfterMs=round(impact*1000,1),
            videoMinusAudioMs=round(err,3),onsetWindowMs=10))
    assert not any(s['reject'] for s in cap['interruptions'])
    assert len({s['swapSequence'] for s in result})==3
    return result

def startup(tests,bare,warm):
    # Same executable and profile seed. Only the isolated process cache was seeded.
    root=tests/warm
    e=rd(root/'end.json')
    meta=rd(root/'sync-load.json')
    assert meta['prior']==bare and meta['mode']=='startup' and meta['cacheBytes']>0
    assert e['exit']==e['skipped']==e['videoFrames']==0 and not e['exception']
    ini=rd(root/'start.json');cold=rd(tests/bare/'start.json')
    assert not ini['osInput'] and not ini['screenCaptured']
    assert all(ini[k]==cold[k] for k in ('exe','mounts','programme'))
    c=rd(tests/bare/'sync-load.json')
    assert meta['seed']==c['seed'] and meta['programme']==c['programme']
    return dict(coldRun=bare,warmRun=warm,profileCacheSHA=meta['cache'],
                profileCacheBytes=meta['cacheBytes'],coldToBoard=round(c['board'],4),
                warmToBoard=round(meta['board'],4),
                firstToHUD=round(c['firstHUD']-rd(tests/bare/'end.json')['origin'],4),
                warmToHUD=round(meta['firstHUD']-e['origin'],4),
                unit='seconds to trade, including scripted input; HUD timed from observer init; no OS flush')

def review(tests,bare,live,warm):
    a=pair(tests/bare,tests/live)
    marks=edges(tests/live)
    report=rd(tests/live/'capture.json')
    rows=rd(tests/'postcard177/capture.json')
    original=rd(tests.parent/'crossing177-play/acceptance.json')['film']
    assert rows['sha256']==original['sha256']==digest(tests/'postcard177/continuous.mp4')
    legacy=pair(tests/'quiet177',tests/'postcard177',True)
    other=rd(tests/'frames301-7f1462/checked.json')
    assert other['ue']==1 and 'no video' in other['route']
    return dict(legacy177=dict(**legacy,maximumSourceGapMs=original['maxCaptureGapMs'],
            missing='no per-packet source map; exact timing of longest capture interval unknown'),
        performance301={k:other[k] for k in ('ue','synthetic','windowCount','route')},
        trial=a,startup=startup(tests,bare,warm),transfers=marks,recorder=report,realPlayers=0,
        coverage='Single same-device pair per build. Distinct isolated profiles. No forced OS cache eviction.',
        clip='UE master, not OS output. Head/tail are media alignment, not physical latency.')
if __name__=='__main__':
    import sys
    if not __debug__:raise RuntimeError('requires assertions')
    print(json.dumps(review(Path(sys.argv[1]),*sys.argv[2:]),ensure_ascii=False,indent=1))
