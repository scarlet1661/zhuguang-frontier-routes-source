"""Confirm fitted lands actually enter both parents and the exhaust remains clear."""
import sys,json
from pathlib import Path
from hashlib import sha256

import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey
M=survey.measure


def vheight(tree,x,y):
    origin=[x,y,-190]
    p=survey.ray(tree,origin,[0,0,1])
    return None if p is None else float(p[2])


def contacts(a,b):
    return len(a.overlap(b))


def main():
    rows,base=survey.scene()
    after=base.copy()
    out=json.loads((HERE/'socket-rows.json').read_bytes())
    out['parts']['part_02484']=json.loads((HERE/'hull-row.json').read_bytes())
    for key,m in out['parts'].items():
        assert sha256((HERE/m['fbx']).read_bytes()).hexdigest()==m['sha256']
        after[key]=M.prior.fbx.batch_models(HERE/m['fbx'])[key]
    src=survey.zones(rows,base); final=survey.zones(rows,after)
    old={k:survey.bvh(v) for k,v in src.items()}
    new={k:survey.bvh(v) for k,v in final.items()}
    feature=out['parts']['part_02484']['features']
    hg=survey.triangles(rows,after,'part_02484')
    def section(k):
        f=feature['starboard-'+k]
        return survey.bvh(hg[f['firstTriangle']:f['firstTriangle']+f['triangles']])
    arr={k:section(k) for k in ['arch','shoeReceiver','cheekFoot','jambReturn']}
    bonded={}
    for k,others in {'arch':['cap','cheek-back'],
                     'shoeReceiver':['shoe','beam','jamb'],
                     'cheekFoot':['cheek-back','shoe'],
                     'jambReturn':['cheek-back','jamb','frame']}.items():
        bonded[k]={j:contacts(arr[k],new[j]) for j in others}
    print('bonded',bonded)
    sleeve={k:contacts(t,new['ring']) for k,t in arr.items()}
    print('ringIntersections',sleeve)
    bounds=src['shoe'][:,:,0].max(),src['beam'][:,:,0].min()
    # The old short shoe shows no metal at the outside load path between the
    # last shoe vertex and the first painted sill vertex. The new land spans it.
    profile=[]
    for x in [-986.,-980.,-975.,-968.,-962.,-958.,-954.,-948.]:
        y=float(np.interp(x,[-986.,-954.,-948.],[628.,633.2,636.6]))
        p=survey.ray(arr['shoeReceiver'],[x,y,100],[0,0,-1])
        assert p is not None
        profile.append([x,round(y,3),round(float(p[2]),3)])
    # Measure vertical gap BELOW the formed canopy, then above the same folded
    # web's top; the latter is embedded into the canopy skin by about 1.8 cm.
    roof_laps=[]
    for x in [-1115.,-1100.,-1070.,-1040.,-1010.]:
        y=580.
        roof=survey.ray(new['cap'],[x,y,100],[0,0,1])
        web=survey.ray(arr['arch'],[x,y,375],[0,0,-1])
        old_roof=survey.ray(old['cap'],[x,610.,100],[0,0,1])
        cheek=survey.ray(old['cheek'],[x,610.,375],[0,0,-1])
        assert all(p is not None for p in (roof,web,old_roof,cheek))
        roof_laps.append(dict(x=x,oldSectionY=610.,newWebSectionY=y,oldFaceToCanopyCm=round(float(old_roof[2]-cheek[2]),3),
                               webEmbeddedCm=round(float(web[2]-roof[2]),3)))
    print('arch samples',roof_laps)
    full=[M.tree(rows,parts) for parts in (base,after)]
    views=[(tree[0],[t[:2] for t in tree[1]]) for tree in full]
    sts=[M.prior.read_view(v,M.prior.VIEWS['stern']) for v in views]
    cores={}
    for k in ['part_02513','part_02514']:
        orig,candidate=[{p for p,lab in s.items() if lab[0]==k} for s in sts]
        cores[k]=dict(before=len(orig),after=len(candidate),oldSamplesBlocked=len(orig-candidate))
        assert orig==candidate
    shell=M.prior.unchanged_hull(base['part_02484'],after['part_02484'],out['parts']['part_02484']['protectedTriangles'])
    assert not any(sleeve.values()),sleeve
    assert all(c>0 for d in bonded.values() for c in d.values()),bonded
    assert min(sample['webEmbeddedCm'] for sample in roof_laps)>0
    assert shell['positionsAndBothUVsExact']
    result=dict(meshHashes={k:d['sha256'] for k,d in out['parts'].items()},
                connections=bonded,outletSleeveTriangleCrossings=sleeve,
                heelSillOldXGapLowerBoundCm=round(float(bounds[1]-bounds[0]),3),
                newHeelCarryTopXYZ=profile,underCanopy=roof_laps,
                protectedHull=shell,sternCores=cores)
    (HERE/'visibility.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    out.update(base='MAIN833 / 3b53afa9fb52',collision='NoCollision',units='UE ship cm, X forward Y starboard Z up')
    (HERE/'manifest.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
    print('pass',result)
if __name__=='__main__':main()
