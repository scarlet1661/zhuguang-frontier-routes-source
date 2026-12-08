"""One colour-only control for the 019 boulder; compare at the real 734 m camera."""
from pathlib import Path

import numpy as np
from PIL import Image

from boulder019_surface import art, digest, evidence, lab, load, sample, scene, write


def srgb_to_linear(rgb):
    rgb=rgb/255.
    return np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)


def linear_to_srgb(rgb):
    rgb=np.maximum(rgb,0)
    return np.uint8(np.clip(255*np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)+.5,0,255))


def main():
    folder=evidence/'DriftCut719/boulder019'
    source=load(folder/'material-source.json')
    sec,=next(p for p in load(Path(source['nativeSource']))['parts'] if p['asset']==source['visual'])['sections']
    row,=[r for r in load(lab/'Content/World428/Data/assembly.json')['pieces'] if r['id']==source['instance']]
    frame=Path(scene.cameras()['approach-near']['image'])
    assert digest(frame)==source['frameSHA'] and digest(Path(source['nativeSource']))==source['nativeSha']
    original=np.array(Image.open(frame).convert('RGB'))
    camera=scene.cameras()['approach-near']
    axes=np.asarray([row[k+'AxisUe'] for k in 'xyz'])
    vi=np.asarray(sec['indices']).reshape(-1,3)
    local=np.asarray(sec['vertices'])*row['scale']/100
    positions=(local[:,[1,0,2]]*[-1,1,1]@axes+np.array(row['locationUeCm'])/100)[vi]
    uv0=np.asarray(sec['uv'])[vi]
    n0=np.asarray(sec['normals'])[vi]
    # Sample old and new colour through the same 4x4 pixel footprints. Use actual
    # installed photo detail, at the previously accepted physical scales.
    old_path=Path(source['texture'])
    assert digest(old_path)==source['textureSHA']
    photo_path=art/'ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/textures/T_W14_RockPhoto_BC.png'
    expected=load(evidence/'RockStation614/surface/photo/plan.json')['photographicMidscale']['sha256']
    assert digest(photo_path)==expected
    old_tex=Image.open(old_path).convert('RGB')
    photo_tex=Image.open(photo_path).convert('RGB')
    ss=4
    depth,_,face=scene.raster(camera,[positions],ss=ss)
    yy,xx=np.where(face>=0); ids=face[yy,xx]
    focal=640*ss/np.tan(np.deg2rad(camera['fov']/2))
    rays=camera['basis'][0]+((xx+.5-640*ss)[:,None]*camera['basis'][1]-(yy+.5-360*ss)[:,None]*camera['basis'][2])/focal
    points=camera['eye']+rays*depth[yy,xx,None]
    edges=positions[ids,1:]-positions[ids,:1]
    bary=np.linalg.solve(edges@edges.transpose(0,2,1),edges@(points-positions[ids,0])[:,:,None])[:,:,0]
    def interp(values):
        corners=values[ids]
        return corners[:,0]+np.einsum('ij,ijk->ik',bary,corners[:,1:]-corners[:,:1])
    rock=interp(local[vi]);normal=interp(n0)
    normal/=np.linalg.norm(normal,axis=1,keepdims=True)
    weight=abs(normal)**4
    weight/=weight.sum(1,keepdims=True)
    old=srgb_to_linear(sample(np.asarray(old_tex,dtype=float),interp(uv0)))
    # Box-filter photo detail before subsampling; one screen pixel is about
    # 0.42 m facing the camera. The same three projection planes cover the shell.
    def stone(period,lod,theta):
        axis=np.deg2rad(theta)
        rotate=np.array([[np.cos(axis),np.sin(axis)],[-np.sin(axis),np.cos(axis)]])
        tex=np.asarray(photo_tex.resize((lod,lod),Image.Resampling.BOX),float)
        return sum(weight[:,i,None]*srgb_to_linear(sample(tex,(rock[:,pair]/period)@rotate))
                   for i,pair in enumerate(([1,2],[2,0],[0,1])))
    new=.65*stone(3,64,0)+.35*stone(7.5,128,37)
    sun=np.array([.878,-.252,.407]);sun/=np.linalg.norm(sun)
    diffuse=np.clip((normal[:,[1,0,2]]*[-1,1,1]@axes)@sun,0,1)
    pixel_x,pixel_y=xx//ss,yy//ss
    x0,x1=int(pixel_x.min()),int(pixel_x.max())
    y0,y1=int(pixel_y.min()),int(pixel_y.max())
    x,y=pixel_x-x0,pixel_y-y0
    index=y*(x1-x0+1)+x
    count=np.bincount(index,minlength=(y1-y0+1)*(x1-x0+1))
    def reduce(data):
        return np.stack([np.bincount(index,weights=c,minlength=len(count))/np.maximum(count,1)
                         for c in data.T],axis=1)
    full=count==ss*ss
    visible=count>0
    before=original[y0:y1+1,x0:x1+1].copy()
    target=srgb_to_linear(before.reshape(-1,3))
    # Fit a positive ambient and key on stock inside the silhouette. Apply
    # identical coefficients to both materials, no candidate-specific gain.
    def basis(colour):
        return reduce(colour),reduce(colour*diffuse[:,None])
    ambient,key=basis(old)
    a2,k2=basis(new)
    fit=[];pred=[];candidate=[]
    for i in range(3):
        design=np.stack([ambient[:,i],key[:,i]],axis=-1)
        samples,actual=design[full],target[full,i]
        coeff=np.linalg.lstsq(samples,actual,rcond=None)[0]
        if np.any(coeff<0):
            candidates=[np.zeros(2)]
            for column in range(2):
                axis=samples[:,column]
                if axis@axis>0:
                    boundary=np.zeros(2)
                    boundary[column]=max(0,(axis@actual)/(axis@axis))
                    candidates.append(boundary)
            coeff=min(candidates,key=lambda c: np.linalg.norm(samples@c-actual))
        fit.append(coeff.tolist())
        pred.append(design@coeff)
        candidate.append(a2[:,i]*coeff[0]+k2[:,i]*coeff[1])
    pred=np.array(pred).T
    candidate=np.array(candidate).T
    # Signed radiance delta leaves the common lighting residual in the photo.
    revised=target.copy()
    revised[visible]+=(candidate-pred)[visible]*count[visible,None]/ss**2
    viewed=original.copy()
    viewed[y0:y1+1,x0:x1+1]=linear_to_srgb(revised).reshape(before.shape)
    Image.fromarray(viewed).save(folder/'photo-design-720.png')
    rect=(x0-8,y0-5,x1+9,y1+6)
    pair=Image.new('RGB',((rect[2]-rect[0])*2+5,rect[3]-rect[1]),'#3c3c3c')
    for i,im in enumerate((original,viewed)):
        pair.paste(Image.fromarray(im).crop(rect),(i*(rect[2]-rect[0]+5),0))
    pair.save(folder/'photo-before-after-native.png')
    report=dict(stock=digest(frame),newPhotoSHA=digest(photo_path),instance=row['id'],
                ss=ss,coefficients=fit,bounds=[x0,y0,x1,y1],coverage=int(visible.sum()),
                stockMeanAbsoluteErrorSRGB=float(np.abs(linear_to_srgb(pred[full]).astype(float)-before.reshape(-1,3)[full]).mean()),
                meanRGBBefore=before.reshape(-1,3)[full].mean(axis=0).tolist(),
                meanRGBAfter=viewed[y0:y1+1,x0:x1+1].reshape(-1,3)[full].mean(axis=0).tolist(),
                projected='Single CPU colour experiment with native geometry, sample frequencies 3/7.5 m, stock-derived fixed ambient and diffuse; no new normal or roughness. Not an in-engine frame.')
    write(folder/'photo-design.json',report)
    print(report)


if __name__=='__main__':
    main()
