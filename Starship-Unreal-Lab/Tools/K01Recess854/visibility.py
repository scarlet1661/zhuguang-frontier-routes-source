"""Forward eye comparison against the selected MAIN853 package, using exported frame and host meshes."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852 import lip
from K01Canopy851 import aperture as geom

def overlay(scene,folder):
    for key,row in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
        owner=key[-10:] if key.startswith('batch_') else key
        raw=geom.source.batch_models(folder/row['fbx'],{key})[key]
        scene[owner]=geom.native_tri(raw,row['pivotCm'])

def main():
    baseline=lip.parts()
    for i in (126,129,2278,2281):
        k=f'part_{i:05}';r=geom.rows[k]
        baseline[k]=geom.native_tri(geom.source.batch_models(geom.DATA/'FBX'/r['fbx'],{k})[k],r['origin'])
    overlay(baseline,HERE.parent/'K01Flush853/model')
    target=HERE
    outer='--outer862' in sys.argv
    joins='--joints865' in sys.argv
    rim=joins or '--rim864' in sys.argv
    heel=rim or '--heel863' in sys.argv
    bend=heel or outer or '--bend861' in sys.argv
    even=bend or '--even860' in sys.argv
    seat=even or '--seat859' in sys.argv
    fold=seat or '--fold858' in sys.argv
    integral=fold or '--integral857' in sys.argv
    glazing=integral or '--glazing856' in sys.argv
    if '--retainer855' in sys.argv or glazing:
        overlay(baseline,HERE/'model')
        target=HERE.parent/'K01Retainer855'
    if glazing:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Glazing856'
    if integral:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Integral857'
    if fold:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Fold858'
    if seat:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Seat859'
    if even:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Even860'
    if bend:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Bend861'
    if outer:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Outer862'
    if heel:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Heel863'
    if rim:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Rim864'
    if joins:
        overlay(baseline,target/'model')
        target=HERE.parent/'K01Joints865'
    updated=baseline.copy()
    overlay(updated,target/'model')
    pilot=Vector((725.,0.,187.))
    seed=geom.scene()[1]['part_01822']
    rays=[(Vector(a+(b-a)*j/16+(c-a)*k/16)-pilot).normalized() for a,b,c in seed for j in range(1,15) for k in range(1,16-j)]
    glass=geom.tre([baseline['part_01822']])
    def clear(parts):
        cover=geom.tre([v for name,v in parts.items() if name not in geom.pane])
        return {i for i,r in enumerate(rays) if glass.ray_cast(pilot,r,3500)[0] is not None and cover.ray_cast(pilot,r,3500)[0] is None}
    before,after=clear(baseline),clear(updated)
    report=dict(originallyClear=len(before),retained=len(before&after),lost=len(before-after),gained=len(after-before))
    out=geom.LAB/'Automation/Evidence'/target.name/'review'
    out.mkdir(exist_ok=True,parents=True)
    (out/'geometry.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(report)
    for i in sorted(before-after):
        hits=[]
        for key,mesh in updated.items():
            if key in geom.pane: continue
            loc,_,idx,dist=geom.tre([mesh]).ray_cast(pilot,rays[i],3500)
            if loc is not None: hits.append((dist,key,idx,tuple(round(v,2) for v in loc)))
        print('obstructed',i,sorted(hits)[:4])
    assert before<=after
if __name__=='__main__':main()

