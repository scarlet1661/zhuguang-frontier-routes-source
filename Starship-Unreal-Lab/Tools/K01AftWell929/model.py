"""Remove the two separate, capped aft landing fairings from the mounted cumulative hull."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeShoe893.model.build import prior,io,KEY,find_group

ROOT=HERE.parents[1]/'Automation/Evidence'
OUT=ROOT/HERE.name
def main():
    base='K01ForeFootShip899'
    read=lambda p:json.loads(p.read_bytes())
    selected=read(ROOT/base/'selected-assets.json')
    mounted=Path(read(ROOT/'K01KeelEdge928'/'selected-assets.json')['directory'])/'mounted/files.json'
    layer=selected['overlay']+'.ucas'
    assert read(mounted)[layer]==read(Path(selected['directory'])/'mounted/files.json')[layer]
    mesh,row,uv=prior.load(base,KEY)
    assert row['triangles']==80641 and row['sha256']==read(Path(selected['directory'])/'recipe.json')['rows'][KEY]['sha256']
    faces=np.asarray(mesh.faces);p=faces[:,:,:3]; groups=prior.islands(p)
    keep=np.ones(len(faces),bool)
    counts={}
    for name,side in [('port',-1),('starboard',1)]:
        def target(lo,hi):
            y0,y1=sorted((lo[1]*side,hi[1]*side))
            return np.allclose([lo[0],hi[0],y0,y1,lo[2],hi[2]],[-947,-657.193,414.545,624.284,-152,-13],atol=.015)
        ids=find_group(p,groups,target)
        keep[ids]=False;counts[name]=len(ids)
    assert counts=={'port':988,'starboard':1024}
    clean=io.Surface();clean.faces=list(faces[keep]);clean.slots=list(np.asarray(mesh.slots)[keep])
    out=OUT/'model';out.mkdir(parents=True,exist_ok=True)
    io.HERE=out;io.ASSET=row['asset'].split('/Meshes/')[0];pivot=np.array(row['pivotCm']);io.ORIGINS[KEY]=pivot
    new=io.register(KEY,clean,row['slotAssets'],uv,row['sha256'],{'sourcePivotCm':pivot.tolist()})
    assert new['asset']==row['asset'] and new['slots']==row['slots']
    (out/'manifest.json').write_text(json.dumps({'parts':{KEY:new}},indent=2))
    verify,_,_,_=prior.boarding.load_mesh(out,KEY,pivot)
    check=np.max(abs(np.asarray(verify.faces)-faces[keep]),axis=(0,1))
    assert np.max(check[:3])<.002 and np.max(check[3:])<.001 and np.array_equal(clean.slots,verify.slots),check
    (out/'geometry.json').write_text(json.dumps(dict(source=row['sha256'],removed=counts,retained=new['triangles'],
            maxPositionErrorCm=float(max(check[:3])),maxOtherCornerError=float(max(check[3:]))),indent=2))
    print(counts,new['triangles'],check,flush=True)
if __name__=='__main__':main()
