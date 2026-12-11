"""H18 check against the mounted H14F geometry. No access to player data."""
from pathlib import Path
import sys,json,hashlib,numpy as np
from surface1030 import transforms
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
base='H08R3DHab14F'
name=sys.argv[1]
assert name.startswith(base+'18')
def read(path):return json.loads(path.read_bytes())
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def same_view(key,ref=base):
    def take(z):
        p=root/f'{key}-M02R2-{z}-C02'/'haven/1080'
        camera=read(p/'player-camera.json')
        phase=read(p/'phase-108.json')
        mounted=read(p/'mounted.json')
        assert phase['passed'] and phase['actualPackagedClient'] and read(p/'verified.json')['passed']
        assert not any(phase[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert mounted['before']==mounted['after'] and len(mounted['before'])==17
        frames=phase['presentationMetrics']['samples']
        assert len(frames)==len(camera['screenshots']) and all(sha(p/k)==d for k,d in camera['screenshots'].items())
        return camera['clientSHA256'],[(r['view'],r['eye'],r['rotation'],r['fov']) for r in frames]
    result=take(name)
    assert result==take(ref),key
    return len(result[1])
p=root/name
meta=read(p/'changes.json')
assert sha(p/meta['model'])==meta['modelSHA256']
assert all(sha(p/'pack'/k)==v for k,v in read(p/'cooked.json')['files'].items())
new=meta['changes'][meta['retained']:]
lo=np.array([r['boundsMin'] for r in new]);hi=np.array([r['boundsMax'] for r in new])
side=read(root/('probeside-M02R2-'+base+'18A-C02/geometry.json'))
gap={}
for row in side['items']:
    key=row['queryId']
    if not key.startswith('cabin:C02'):continue
    # The entire swept prism includes full, half and static rail and cable strokes.
    xyz=transforms(row)
    a,b=xyz.min(0)-[0,26.5,0],xyz.max(0)
    sep=np.linalg.norm(np.maximum(0,np.maximum(lo-b,a-hi)),axis=1)
    gap[key]=round(float(sep.min()),4)
    assert gap[key]>0,(key,new[np.argmin(sep)])
assert len(gap)==5
def objects(label):
    return [r for r in new if r['object'].split(' | ')[-1].split('.')[0]==label]
assert len(objects('soft grip'))==4
bar,=objects('bound sleeve')
spines=[r for r in meta['changes'] if ' | rounded spine' in r['object']]
assert len(spines)==4
books=round(bar['boundsMin'][1]-max(r['boundsMax'][1] for r in spines),4)
assert books>0
assert not any('service jamb' in r['object'] and r['boundsMin'][0]>390 and r['boundsMax'][1]<0 for r in meta['changes'])
assert not any('cabin:C02' in a for a,b,n in read(p/'contacts.json'))
out=dict(zone=name,sha256=meta['modelSHA256'],parts=len(new),C02MinSeparationCm=gap,keeperToSpineCm=books,
         fixedPairs=read(p/'contacts.json'),source='measured LOD0 plus author mesh, not a live drawer motion recording')
if '--full' in sys.argv:
    out['sameViews']={key:same_view(key) for key in ('tour','probe37','reach36','doors36')}
    assert sum(out['sameViews'].values())==36
    out['sameViews']['probeside']=same_view('probeside',base+'18A')
    assert out['sameViews']['probeside']==6
    assert not out['fixedPairs'],out['fixedPairs']
    out['sweeps']=read(p/'tour-check.json')['poses']
    assert out['sweeps']==440
(p/'fit1037.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print(gap,out.get('sameViews'))

