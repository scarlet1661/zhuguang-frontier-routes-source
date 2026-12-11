"""Validate matched 1080p player frames, hashes and real motor end stops on isolated runs."""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
base='H08R3DHab14F18K'
def read(p):return json.loads(p.read_bytes())
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def take(tag,zone):
    p=root/f'{tag}-M02R2-{zone}-C02'/'haven/1080'
    a=read(p/'player-camera.json')
    phase=read(p/'phase-108.json')
    mounted=read(p/'mounted.json')
    assert phase['passed'] and phase['actualPackagedClient'] and read(p/'verified.json')['passed']
    assert not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
    assert mounted['before']==mounted['after'] and len(mounted['before'])==17
    frames=phase['presentationMetrics']['samples']
    assert len(frames)==len(a['screenshots']) and all(sha(p/k)==d for k,d in a['screenshots'].items())
    key=[(r['view'],r['eye'],r['rotation'],r['fov']) for r in frames]
    return p,key,a['clientSHA256'],{r['view']:r for r in frames}
def bright(p,k,box):
    with Image.open(p/(k+'.png')) as im:
        assert im.size==(1920,1080)
        v=np.asarray(im.convert('RGB').crop(box)).astype(float)
        return dict(box=box,whitePixels=int((v.min(axis=2)>=245).sum()),average=round(float(v.mean()),2),p95=round(float(np.percentile(v.mean(axis=2),95)),2))
def verify(zone):
    p=root/zone
    meta=read(p/'changes.json')
    cooked=read(p/'cooked.json')
    assert sha(p/meta['model'])==meta['modelSHA256']==read(p/'inter-zone.json')['model']
    assert all(sha(p/'pack'/k)==v for k,v in cooked['files'].items())
    assert sha(p/'K01-helm.glb')==cooked['glb']
    assert not read(p/'contacts.json') and not read(p/'inter-zone.json')['contacts']
    sw=read(p/'sweep.json')
    assert len(sw)==5 and not any(row['hits'] for row in sw.values())
    assert sum(v['poses'] for v in sw.values())==440
    pairs={}
    for name,a,b,x,y in [('material','tour','tour',base,base+'19B'),
                        ('lamps','tour20A','tour20B',base+'19B22B',base+'19B22B'),
                        ('fabric','tour20A','tour20A',base+'19B',base+'19B22B'),
                        ('loft','tour20B','tour20B',base+'19B22B',base+'19B22C'),
                        ('kitchen','appliance20B','appliance20B',base+'19B22C',zone),
                        ('full','tour','tour20B',base,zone)]:
        before,ka,ea,_=take(a,x)
        after,kb,eb,frames=take(b,y)
        assert ka==kb and len(ka)==(24 if name=='kitchen' else 18)
        if name not in ('lamps','full'):assert ea==eb
        pairs[name]=dict(sets=[before.parents[1].name,after.parents[1].name],matches=len(ka),exe=[ea,eb])
        if name=='material':assert sha(root/x/'K01-helm.glb')==sha(root/y/'K01-helm.glb')
        if name=='lamps':
            pairs[name]['regions']={k:[bright(f,k,box) for f in [before,after]] for k,box in [('galley',(498,282,1290,397)),('port-wall',(1150,793,1800,978))]}
        if name=='kitchen':
            for prefix,attr,max_deg in [('oven','ovenDeg',87),('sink','sinkDeg',88),('upper','upperLDeg',86),('right','upperRDeg',86),('cold','coldDeg',88)]:
                for k,f in [('back',0),('open',1),('half',.5)]:
                    assert abs(frames[prefix+'-'+k][attr]-max_deg*f)<.001
    controls=take('controls820B',zone)[3]
    assert (controls['mode2']['modeIndex'],controls['heat2']['heatIndex'],controls['back0']['modeIndex'],controls['back0']['heatIndex'])==(2,2,0,0)
    evidence=dict(model=meta['modelSHA256'],objects=meta['parts'],triangles=meta['triangleDelta'],sweep=sw,pairs=pairs,controls=len(controls),installed=False)
    (p/'acceptance1038.json').write_text(json.dumps(evidence,indent=1),encoding='utf8')
    print(evidence['objects'],evidence['triangles'],pairs['lamps']['regions'])
if __name__=='__main__':verify(sys.argv[1])

