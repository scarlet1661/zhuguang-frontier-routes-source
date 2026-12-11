"""Match the same flight inputs and camera on the same executable, using actual 1080p images."""
from pathlib import Path
import json,re,sys
import numpy as np
from PIL import Image
from accept1038 import root,read,sha,take
from sway1053 import clip

def rgb(path):
    with Image.open(path) as image:
        assert image.size==(1920,1080)
        return np.asarray(image.convert('RGB'),dtype=np.int16)

def measure(z):
    source=z[:-3]
    tag='drape55b' if z.endswith('55B') else 'drape55'
    client='client1055b' if z.endswith('55B') else 'client1055'
    before,keys,old_exe,old=take(tag,source)
    after,new_keys,exe,new=take(tag,z)
    assert exe==old_exe==sha(root/client/'WayfarerCandidate-Win64-Shipping.exe') and keys==new_keys
    fixed=('swingX','swingY','rateX','rateY','fabricTwist','fabricFan')
    pixels={}
    for k in new:
        angles=np.array([new[k][field] for field in fixed])
        assert np.array_equal(angles,np.array([old[k][field] for field in fixed]))
        a,b=rgb(before/(k+'.png')),rgb(after/(k+'.png'))
        delta=np.abs(a-b).max(axis=2)
        pixels[k]=int((delta>20).sum())
        if k.endswith(('000','420')):
            assert max(abs(angles))<1.e-6 and pixels[k]<200,(k,pixels[k])
    full,_,exe2,frames=take('sway53',z)
    assert list(frames)==['pleats-%03d'%n for n in [*range(0,242,2),420]] and exe2==exe
    for tag in ('aisle','hem'):
        assert max(val for k,val in pixels.items() if k.startswith(tag))>300
    for k in ('000','038','132','240','420'):
        assert max(abs(new['hem-'+k][x]-frames['pleats-'+k][x]) for x in fixed)<1.e-6
    g=read(root/z/'swing55.json')
    assert g['model']==read(root/z/'changes.json')['modelSHA256'] and not g['hits']
    live=[r for r in g['poses'] if r['tilt']=='live']
    assert len(live)==122 and len(g['poses'])==147
    if z.endswith('55B'):
        # Free length along the weave and along the drop is compared with the actual undeformed cloth.
        assert max(r['freeWeftLengthPct'] for r in live)<1.
        assert max(r['freeWarpLengthPct'] for r in live)<1.5
    names=[r['axis'] for r in live]
    assert names==list(frames)
    rot=[float(v) for v in re.findall(r'[-\d.]+',frames[names[0]]['rotation'])]
    eye=[float(v) for v in re.findall(r'[-\d.]+',frames[names[0]]['eye'])]
    pitch,yaw=np.radians(rot[:2])
    forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    def screen(v):
        relative=np.asarray(v)-eye
        focal=960/np.tan(np.radians(frames[names[0]]['fov']*.5))
        return 960+focal*(relative@right)/(relative@forward)
    rest=screen(live[0]['hemRidgesCm'])
    x=np.stack([screen(r['hemRidgesCm'])-rest for r in live])
    sample=np.arange(0,70,2)
    peaks=sample[np.argmin(x[:len(sample)],axis=0)].tolist()
    peakspread=np.ptp(x[:,[0,-1]],axis=1)
    v=clip(full,names[:-1],'sway55.mp4')
    result=dict(exe=exe,base=source,clip=v,frames=len(live),test='60 Hz simulated acceleration, heading, braking and recovery',
        fixedCamera=sha(after/'player-camera.json'),physics=sha(root/z/'swing55.json'),pixels=pixels,
        screenProjection='computed on five hem ridges from original mesh, not optical tracking',
        firstLeftPeakTick=peaks,peakOuterRidgeDifferencePx=round(float(peakspread.max()),2),peakTick=names[int(peakspread.argmax())],
        nearestDuvetVertexCm=min(r['vertexToDuvetCm'] for r in g['poses']),
        maxFreeWarpPct=max(r['freeWarpLengthPct'] for r in live),maxFreeWeftPct=max(r['freeWeftLengthPct'] for r in live),
        maxLocalStrainP99Pct=max(r['localEdgeStrainP99Pct'] for r in live))
    from accept1053 import track
    silhouette=np.asarray([[row[0],row[-1]] for row in track(full)])
    prev=read(root/z.split('53B')[0]/'sway53-edges.json')
    previous=np.asarray(prev['edgesAndSixHighlights'])[:,[0,-1]]
    width=lambda edges:edges[:,1]-edges[:,0]
    assert max(abs(silhouette[0]-previous[0]))<=2
    result.update(imageSectionY=[835,866],widthRangeBeforePx=[int(width(previous).min()),int(width(previous).max())],
                  widthRangeAfterPx=[int(width(silhouette).min()),int(width(silhouette).max())],
                  restingWidthPx=int(width(silhouette)[0]),silhouetteShiftAtPeakPx=int(max(abs(width(silhouette)-width(previous)))))
    (root/z/'trial55.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print({k:v for k,v in result.items() if k not in ('pixels','clip')})
if __name__=='__main__':measure(sys.argv[1])
