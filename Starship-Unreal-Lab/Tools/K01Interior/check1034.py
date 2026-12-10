"""Accept only matching 1080p optics and measured hinge/encoder positions."""
from pathlib import Path
import sys,hashlib,json
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
load=lambda f: json.loads(f.read_bytes())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
z=sys.argv[1]
def check(step,zone):
    p=root/f'{step}-M02R2-{zone}-C02/haven/1080'
    report=load(p/'phase-108.json')
    assert report['passed'] and report['actualPackagedClient'] and not any(report[k] for k in ['personalSaveAccessed','nativeWindow','osInput'])
    assert load(p/'verified.json')['passed']
    m=load(p/'mounted.json')
    assert m['before']==m['after']
    c=load(p/'player-camera.json')
    assert c['clientSHA256']==sha(root/'client1034'/load(root/'client1034/build.json')['binary'])
    assert all(sha(p/k)==v for k,v in c['screenshots'].items())
    samp=report['presentationMetrics']['samples']
    return {s['view']:s for s in samp}
a=check('appliance',z)
b=check('appliance','H07R2')
assert len(a)==len(b)==24
for k,v in a.items():
    for prop in ('eye','rotation','fov'):assert v[prop]==b[k][prop],(k,prop)
    for door,angle,key in [('oven',87,'ovenDeg'),('cold',88,'coldDeg'),('sink',88,'sinkDeg'),('upper',86,'upperLDeg'),('right',86,'upperRDeg')]:
        wanted={door+'-half':angle/2,door+'-open':angle}.get(k,0)
        if k=='both' and door in ['upper','right'] or (k,door) in [('inside','oven'),('trap','sink')]:wanted=angle
        assert abs(v[key]-wanted)<.002,(k,key,v[key],wanted)
q=check('controls8',z)
codes=[r['modeIndex']*10+r['heatIndex'] for r in list(q.values())[:9]]
assert q['home']['upperLDeg']==q['home']['upperRDeg']==0 and q['standing']['upperLDeg']==86
assert codes==[10,20,20,21,22,21,20,10,0],codes
sw=load(root/z/'sweep.json')
assert len(sw)==5 and not any(r['hits'] for r in sw.values()),sw
j=load(root/z/'changes.json')
assert sha(root/z/j['model'])==j['modelSHA256']
data=dict(candidate=z,parts=j['parts'],new=j['parts']-j['retained'],frames=len(a),independentAngleSamples=sum(r['poses'] for r in sw.values()),dials=codes,modelSHA256=j['modelSHA256'])
(root/z/'accepted.json').write_text(json.dumps(data,indent=2))
print(data)
