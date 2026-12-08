"""Normal-size composition test of one pressed lower face below the KESTREL lettering."""
import json
import numpy as np
from PIL import Image, ImageDraw
from berth_panels653 import L, read, ref, screen, surfaces, write
from hatch_review655 import project


def main():
    root=L/'Automation/Evidence/BinFold715/normal/shipping/720'
    receipts=read(root/'captures.json')
    shot=next(v for v in receipts['samples'] if v['file']=='approach-far.png')
    photo=root/shot['file']
    assert ref(photo)['sha256']==receipts['images'][photo.name]
    camera=dict(eye=shot['camera'],rot=shot['rotation'],fov=shot['fov'])
    original=np.asarray(Image.open(photo).convert('RGB'))
    tris,parts,slots,_=surfaces()
    target=(parts=='part_02463') & (slots=='mat_0237') & (abs(tris[:,:,0]-1067.8).max(1)<.05)
    assert target.sum()==26
    label=next(v for v in read(L/'SourceData/import-manifest.json')['labels'] if v['text']=='KESTREL' and v['id']=='text_part_01910')
    assert label['boundsMin'][2]>3 and label['boundsMin'][0]>1067.8
    ids=screen(tris,camera,1280,720,step=3)
    yy,xx=np.nonzero(ids>=0)
    face=ids[yy,xx]
    n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-10)
    n[n[:,0]<0]*=-1
    # Calibrate on centre samples of front-facing graphite surfaces with similar
    # orientation, excluding other materials and geometry outside the nose.
    use=(parts[face]=='part_02463') & (slots[face]=='mat_0237') & (n[face,0]>.52)
    normals=n[face[use]]
    intensities=original[yy[use]*3,xx[use]*3].astype(float).mean(1)
    design=np.column_stack([np.ones(len(normals)),normals])
    coeff=np.linalg.lstsq(design,intensities,rcond=None)[0]
    # A single folded panel: the upper face inclines inwards, the bottom returns
    # to the original plate. Ends taper before the stock nose corners.
    ys=[-100.,-79.,79.,100.]
    zs=[-30.,-22.,3.]
    verts=np.array([[[1067.8-(10. if j==1 and i in (1,2) else 0.),y,z]
                     for i,y in enumerate(ys)] for j,z in enumerate(zs)])
    mesh=[]
    for j in range(2):
        for i in range(3):
            a,b,c,d=verts[j,i],verts[j,i+1],verts[j+1,i+1],verts[j+1,i]
            mesh.extend([[a,b,c],[a,c,d]])
    mesh=np.array(mesh)
    # Project into the actual player frame. Compare the calibrated delta against
    # the stock frontal normal; preserve the photo's existing material colour.
    xy=project(mesh,camera,1280,720)[:,:,:2]
    out=original.copy()
    mask_total=np.zeros(original.shape[:2],bool)
    for t,poly in zip(mesh,xy):
        norm=np.cross(t[1]-t[0],t[2]-t[0]); norm/=np.linalg.norm(norm)
        delta=(norm-[1,0,0])@coeff[1:]
        mask=Image.new('1',(1280,720))
        ImageDraw.Draw(mask).polygon([tuple(v) for v in poly],fill=1)
        pixels=np.asarray(mask)
        out[pixels]=np.clip(original[pixels].astype(float)+delta,0,255).round().astype('uint8')
        mask_total|=pixels
    folder=L/'Automation/Evidence/Hood588/lower-return-study'
    folder.mkdir(exist_ok=True)
    Image.fromarray(out).save(folder/'composition-720.png')
    ys1,xs1=np.nonzero(mask_total)
    changed=np.max(abs(original.astype(float)-out),axis=2)
    report=dict(source=ref(photo),part='part_02463',material='MI_mat_0237',planeCm=1067.8,
                originalFaceCount=int(target.sum()),samplesForFit=len(normals),fitCoefficients=coeff.tolist(),
                rmsFitLevels=float(np.sqrt(np.mean((design@coeff-intensities)**2))),
                meshCm=mesh.tolist(),labelBoundsCm=[label['boundsMin'],label['boundsMax']],
                patchScreenBox=[int(xs1.min()),int(ys1.min()),int(xs1.max()),int(ys1.max())],
                pixelsOver6=int(np.sum(changed>6)),pixelsOver12=int(np.sum(changed>12)),
                approx='CPU camera projection with local grayscale fit on the actual capture. No native model, new shadows, game-state change or LOD measurement.')
    write(folder/'study.json',report)
    print({k:v for k,v in report.items() if k in ['samplesForFit','rmsFitLevels','patchScreenBox','pixelsOver6','pixelsOver12']})


if __name__=='__main__':
    main()
