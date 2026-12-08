"""Read the two exported assets and compare actual view rays to the preceding installed shoulder."""
import importlib.util,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'K01Shoulder836/model'
spec=importlib.util.spec_from_file_location('b836check',BASE/'check.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)

def main():
    oldspec=json.loads((BASE/'manifest.json').read_text())['parts']
    newspec=json.loads((HERE/'manifest.json').read_text())['parts']
    rows,base=P.installed();after=base.copy(); orig=base.copy()
    kept={};result={}
    for k,r in newspec.items():
        a=P.FBX.batch_models(BASE/oldspec[k]['fbx'],{k})[k]
        b=P.FBX.batch_models(HERE/r['fbx'],{k})[k]
        orig[k]=a;after[k]=b;n=r['preservedPrefixTriangles']
        ta=P.FBX.triangles(a)[:n]; tb=P.FBX.triangles(b)[:n]
        va=a['V'][a['corners'][ta]];vb=b['V'][b['corners'][tb]]
        # Keep input and output corner correspondence, permitting an FBX winding flip.
        order=((va[:,:,None,:]-vb[:,None,:,:])**2).sum(3).argmin(2)
        tb=np.take_along_axis(tb,order,axis=1);vb=b['V'][b['corners'][tb]]
        position=float(abs(va-vb).max()*100)
        uv=max(float(abs(a['UV'][u][ta]-b['UV'][u][tb]).max()) for u in a['UV'])
        assert position<.001 and uv<1e-5 and np.array_equal(a['mat'][:n],b['mat'][:n])
        result[k]=dict(untouchedTriangles=n,maxCornerErrorCm=position,maxUVError=uv)
        kept[k]=P.verify_retained(k,base[k],b)
    camera=P.M.Camera('boarding')
    trees=[P.M.tree(rows,v) for v in (orig,after)]
    frames,tags=zip(*(P.view_image(t,camera) for t in trees))
    img=np.concatenate(frames,axis=0)
    (HERE/'side-read.ppm').write_bytes(f'P6\n{img.shape[1]} {img.shape[0]}\n255\n'.encode()+img.tobytes())
    face=P.forward_apron(trees[1],camera)
    leaks=np.argwhere((tags[0][80:222,58:403]!='') & (tags[1][80:222,58:403]=='')).tolist()
    assert not leaks
    report=dict(hashes={k:r['sha256'] for k,r in newspec.items()},retained836=result,preserved=kept,
                zoneInteriorNewBackground=leaks,forwardDoorToRoofFinish=face)
    (HERE/'check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(result,face)

if __name__=='__main__':main()

