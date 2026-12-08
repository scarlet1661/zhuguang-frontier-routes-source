"""Compare the approved cameras, separating the front shoulder from the back face."""
from pathlib import Path
import numpy as np
from PIL import Image
from drift_cut_review import E, out, package, read, scene, sha, write


def main():
    baseline=E/'BinFold715/normal/shipping'
    basis=read(E/'Bench706/north-wall710-review.json')['basis']
    with np.load(E/'Mouth620/bench/site.npz') as old:
        objects=[old[k] for k in old if k!='foundation574/rock00']
    objects.extend(scene.loadfbx(basis[k]['file'],basis[k]['sha256']) for k in ('foundation574/rock00','north-wall624'))
    rock=scene.loadfbx(package/'fbx/SM_MineDriftCut717.fbx',read(out/'admission.json')['fbxSHA'])
    sections=[rock[rock[:,:,0].min(1)>-300],rock[rock[:,:,0].max(1)<-300]]
    result={}
    for view,cam in scene.cameras().items():
        _,owner,_=scene.raster(cam,objects+sections)
        name=view+'.png'
        for h in (720,1080):
            ref=baseline/str(h)
            trial=out/'shipping'/str(h)
            a,b=[read(p/'captures.json') for p in (ref,trial)]
            controls=[next(s for s in receipt['samples'] if s['file']==name) for receipt in (a,b)]
            assert all(controls[0][k]==controls[1][k] for k in ('fov','siteCameraCm','siteRoot','rotation','exposure'))
            assert all(sha(p/name)==r['images'][name] for p,r in ((ref,a),(trial,b)))
            im=[Image.open(p/name).convert('L') for p in (ref,trial)]
            stats={}
            for j,layer in enumerate(('shoulder','back')):
                mask=np.asarray(Image.fromarray(owner==len(objects)+j).resize(im[0].size,Image.Resampling.NEAREST))
                if not mask.any():continue
                before,after=[np.asarray(image,dtype=np.int16)[mask] for image in im]
                stats[layer]=dict(projectedPixels=int(mask.sum()),medianBefore=float(np.median(before)),
                    medianAfter=float(np.median(after)),changedOver8=int((abs(after-before)>8).sum()),
                    afterP10P90=np.percentile(after,[10,90]).tolist())
            result[f'{view}-{h}']=dict(stats=stats,source=a['images'][name],candidate=b['images'][name])
    write(out/'comparison.json',result)
    print(result)


if __name__=='__main__':main()
