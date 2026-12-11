from PIL import Image
from pathlib import Path
import numpy as np
def track(folder):
    spans=[]
    window=np.hanning(41);window/=window.sum()
    for tick in range(0,242,2):
        with Image.open(folder/f'pleats-{tick:03d}.png') as im:
            a=np.asarray(im.convert('RGB').crop((500,835,1350,866)),np.float64).mean(0)
        ids=np.where((a[:,0]>39)&(a[:,0]-a[:,2]>16))[0]
        line=np.convolve(a[:,0],window,mode='same')
        x=np.nonzero((line[1:-1]>line[:-2])&(line[1:-1]>=line[2:])&(line[1:-1]>120))[0]+1
        spans.append([ids.min()+500,*list(x+500),ids.max()+500])
    return spans
from accept1051 import run,delta,read,root,sha
import json,sys
def audit_motion(z):
    p=root/z
    path=root/('sway53-M02R2-'+z+'-C02')/'haven/1080'
    clip=read(p/'sway53-trial.json')
    assert clip['cam']==sha(path/'player-camera.json')
    result=np.array(track(path))
    assert result.shape==(121,8)
    # Estimate from a band across the folds. A highlight is not a tracked material point.
    movement=result-result[0]
    assert abs(movement[-1]).max()<2 and (np.diff(result,axis=1)>0).all()
    smooth=np.array([np.convolve(v,[.25,.5,.25],mode='same') for v in movement.T])
    stats=dict(edgesAndSixHighlights=result.tolist(),region=[500,835,1350,866],
               leftMinTick=(smooth[:,:30].argmin(1)*2).tolist(),
               rightMaxTick=((smooth[:,49:80].argmax(1)+49)*2).tolist(),
               peakSingleFramePx=int(abs(np.diff(result,axis=0)).max()),
               widthRangePx=np.ptp(result[:,[0,-1]],axis=1)[[0,18,39,65,120]].tolist())
    (p/'sway53-edges.json').write_text(json.dumps(stats),encoding='utf8')
    print({k:v for k,v in stats.items() if k!='edgesAndSixHighlights'})
def rail(z):
    p=root/z
    baseline=z[:-3]
    m=read(p/'changes.json')
    old=read(root/baseline/'changes.json')
    assert m['modelSHA256']==sha(p/m['model'])==read(p/'inter-zone.json')['model']
    assert m['previousSHA256']==old['modelSHA256']
    changed=[u['object'] for u,v in zip(m['changes'],old['changes'],strict=True) if u!=v]
    assert len(changed)==2 and all('Rail towel' in k for k in changed)
    assert sorted(read(p/'inter-zone.json')['contacts'])==sorted(read(root/baseline/'inter-zone.json')['contacts'])
    fit=read(p/'cloth-fit.json')
    assert all(not v['self'] and not v.get('railHits') for v in fit.values())
    for k,v in fit.items():
        if 'towel' in k:assert .001<v['minToBarCm']<.03
        if 'seamAnchors' in v:assert v['seamAnchors']==1872 and v['maxSeamGapCm']<.003
    a,ka,ea,_=run('rail53',baseline)
    b,kb,eb,_=run('rail53',z)
    assert ea==eb and ka==kb and len(ka)==7
    change={key:delta(a/(key+'.png'),b/(key+'.png')) for key,*_ in ka}
    assert min(change.values())>50
    r=dict(frames=change,exe=ea,manifests=[sha(k/'player-camera.json') for k in (a,b)],
           cloth=fit,mesh=m['modelSHA256'],tuck=m['railGather'])
    print(change)
    (p/'rail-trial1053.json').write_text(json.dumps(r,indent=1),encoding='utf8')
def eyes(z):
    from sway1053 import clip
    d=root/z
    p,keys,exe,f=run('sit51path',z)
    assert len(f)==83 and all(v['eye']==v['guestEye'] and v['guest']==(v['chairTick']<136) and not v['seated'] for v in f.values())
    assert f['guest-096']['cushionCm']>2.53 and f['guest-220']['cushionCm']==0
    assert f['guest-220']['maxStepDeg']<4
    check=read(d/'eye-clearance53.json')
    assert check['model']==read(d/'changes.json')['modelSHA256'] and check['chordLowerBoundCm']>check['radiusCm']
    assert delta(p/'guest-000.png',p/'guest-220.png')<500
    report=dict(exe=exe,heads=sha(p/'player-camera.json'),phase=sha(p/'phase-108.json'),
        forcedTurnAfterTick96=[34,7],maxAutoStep=f['guest-220']['maxStepDeg'],
        clip=clip(p,[f'guest-{n:03d}' for n in range(0,162,2)],'dining53.mp4'))
    print(report)
    (d/'dining53.json').write_text(json.dumps(report,indent=1),encoding='utf8')

if __name__=='__main__':
    z=sys.argv[1]
    if '--eyes' in sys.argv:eyes(z)
    elif z.endswith('52A'):audit_motion(z)
    else:rail(z)
