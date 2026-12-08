"""Estimate the existing rock finish on only the unchanged, visible surface of C00."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from c00_backdrop import LAB, digest, load, raster, ue_basis, write, xyz

sys.path.insert(0,str(LAB/'Tools/Outer561'))
from review import unpack


def run():
    evidence=LAB/'Automation/Evidence'
    output=evidence/'Notch713/finish-scope'
    output.mkdir(exist_ok=True)
    rows=load(LAB/'Content/World428/Data/environment571.json')['instances']
    archive=evidence/'Rock568/native-main/reload.json'
    assert digest(archive)==load(evidence/'Environment667/far-rocks.json')['nativeGeometrySHA']
    stock={p['asset']:np.concatenate([np.array(s['vertices'])[np.array(s['indices']).reshape(-1,3)]
           for s in p['sections']])[:,:,[1,0,2]]*[-1,1,1] for p in load(archive)['parts']}
    notch=load(evidence/'Environment669/admission.json')
    mesh=Path(notch['fbx'])
    assert digest(mesh)==notch['fbxSHA']
    cut=unpack(mesh)['tris'][:,:,[1,0,2]]
    report={}
    for h in (720,1080):
        folders=[evidence/'Foreground665/terminal/shipping'/str(h),evidence/'BeltFinish683/shipping'/str(h),
                 evidence/'Notch713/normal/shipping'/str(h)]
        name='approach-far.png'
        paths=[p/name for p in folders]
        hashes=[digest(p) for p in paths]
        assert hashes[:2]==load(folders[1]/'same-view.json')['images'][name]
        assert hashes[2]==load(folders[2]/'captures.json')['images'][name]
        samples=[next(s for s in load(p/'phase-108.json')['presentationMetrics']['samples'] if s['file']==name) for p in folders]
        s=samples[-1]
        assert all(all(other[k]==s[k] for k in ('siteCameraCm','siteRoot','rotation','fov','exposure')) for other in samples)
        eye=xyz(s['siteCameraCm'])
        basis=ue_basis(xyz(s['rotation']))@ue_basis(xyz(s['siteRoot'].split('|')[1])).T
        w=h*16//9
        lens=w/(2*np.tan(np.deg2rad(s['fov']/2)))
        x,y,r,b=[round(v*h/720) for v in (295,20,457,177)]
        region=np.s_[y:b,x:r]
        old,other,new=[np.full((b-y,r-x),np.inf) for _ in range(3)]
        for row in rows:
            axes=np.array([row[k+'AxisUe'] for k in 'xyz'])
            def project(tris,buf):
                site=tris@axes*row['scale']+row['locationUeCm']
                raster(buf,(site-eye)@basis.T,lens,np.array([w,h])/2,np.array([x,y]))
            project(stock[row['asset']],old if row['id']=='C00' else other)
            if row['id']=='C00':
                project(cut,new)
        visible=(old<other)&(new<other)
        same=np.zeros_like(visible)
        same[visible]=np.abs(old[visible]-new[visible])<0.1  # one millimetre in site space
        mask=np.asarray(Image.fromarray(same.astype('uint8')*255).filter(ImageFilter.MinFilter(5)))>0
        base,finish,live=[np.asarray(Image.open(p).convert('RGB'),dtype='int16') for p in paths]
        drift=np.max(np.abs(base[region]-live[region]),axis=2)
        safe=mask&(drift<=8)
        assert safe.sum()>.8*visible.sum()
        amended=live.copy()
        amended[region][safe]=np.clip(live[region][safe]+(finish[region]-base[region])[safe],0,255)
        Image.fromarray(amended.astype('uint8')).save(output/f'composition-{h}.png')
        report[h]=dict(sources=[dict(path=str(path),sha256=sha) for path,sha in zip(paths,hashes)],
            commonVisiblePixels=int(visible.sum()),sampledPixels=int(safe.sum()),
            changedOver12=int((np.max(np.abs(amended[region]-live[region]),axis=2)[safe]>12).sum()),
            unchangedOutsideMask=bool(np.array_equal(amended[region][~safe],live[region][~safe])
                  and np.array_equal(amended[:y],live[:y]) and np.array_equal(amended[b:],live[b:])
                  and np.array_equal(amended[:, :x],live[:, :x]) and np.array_equal(amended[:,r:],live[:,r:])))
    write(output/'scope.json',dict(method='Screen-space transfer of the measured MAIN683-vs-665 RGB delta to MAIN713. '
          'Matching camera, exposure and mesh depth. Silhouettes, new faces, nearer rocks and unstable pixels keep MAIN713 values. '
          'Existing image estimate only. New cut-face UVs and moving-camera appearance are unknown.',resolutions=report))


if __name__=='__main__':
    run()
