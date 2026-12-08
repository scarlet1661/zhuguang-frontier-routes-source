"""Measure the eight changed parts in the fixed camera against a same-run return to stock."""
import sys
import numpy as np
from PIL import Image,ImageDraw
from berth_panels653 import ue_basis,xyz,family,module
from gear686 import L,out,read,ref,write,validate


def review(height, passive=False):
    folder=(out/'passive' if passive else out)/str(height)
    receipt=read(folder/'phase-108.json')
    if passive:
        from gear686_finish import validate as check_bindings
    else:
        check_bindings=validate
    check_bindings(receipt)
    stock,coat,restored=receipt['presentationMetrics']['samples']
    frames=[folder/s['file'] for s in (stock,coat,restored)]
    files=read(folder/'originals.json')
    images=[]
    for p in frames:
        assert ref(p)['sha256']==files[p.name]
        images.append(np.asarray(Image.open(p).convert('RGB'),dtype=float)@[.2126,.7152,.0722])
    h,w=images[0].shape
    assert h==height and w==height*16//9
    manifest=read(L/'SourceData/import-manifest.json')
    ids={row['mesh'][-10:] for row in stock['bindings']}
    parts=[p for p in manifest['parts'] if p['id'] in ids]
    assert len(parts)==8 and len({p['fbx'] for p in parts})==1
    source=L/'SourceData/FBX'/parts[0]['fbx']
    reader=module('gear_mesh',family/'candidate-port-section-p0/source/k1_fbx.py')
    meshes=reader.batch_models(source,wanted=ids)
    floor=read(out.parent/'LiftPlate678/720/phase-108.json')['presentationMetrics']['samples'][0]['floorTop']
    pads={p['id']:round(p['boundsMin'][2]-floor,5) for p in manifest['parts'] if p['id'] in ('part_02191','part_02202','part_02219','part_02230')}
    assert len(pads)==4 and max(abs(v) for v in pads.values())<.01
    annotated=Image.open(frames[0]).convert('RGB')
    draw=ImageDraw.Draw(annotated)
    eye=xyz(stock['eye']); axes=ue_basis(xyz(stock['rot']))
    focal=w*.5/np.tan(np.deg2rad(stock['fov']/2))
    measured={}
    outside=np.ones((h,w),dtype=bool)
    for half in ('front','rear'):
        faces=[]
        for p in parts:
            if (p['origin'][0]>0)!=(half=='front'):continue
            m=meshes[p['id']]
            verts=m['V']*[100,-100,100]+p['origin']
            faces.append(verts[m['corners'].reshape(-1,3)])
        tri=np.concatenate(faces)
        cam=(tri-eye)@axes.T
        uv=np.array([w/2,h/2])+cam[:,:,1:]/cam[:,:,:1]*[focal,-focal]
        low=np.floor(uv.min(axis=(0,1))).astype(int)-2
        high=np.ceil(uv.max(axis=(0,1))).astype(int)+2
        x,y=low;right,bottom=high
        assert x>=0 and y>=0 and right<w and bottom<h
        outside[y-2:bottom+2,x-2:right+2]=False
        # Count intersection at actual pixel centres; nearer scene geometry may occlude the gear.
        yy,xx=np.mgrid[y:bottom,x:right]
        a,b,c=uv[:,0],uv[:,1],uv[:,2]
        def cross(u,v): return u[...,0]*v[...,1]-u[...,1]*v[...,0]
        xy=np.stack([xx+.5,yy+.5],axis=-1)
        hit=np.zeros(xx.shape,dtype=bool)
        for p,q,r in zip(a,b,c):
            area=cross(q-p,r-p)
            if abs(area)<1e-8:continue
            s=cross(q-p,xy-p)/area;t=cross(xy-p,r-p)/area
            hit|=(s>=0)&(t>=0)&(s+t<=1)
        samples=[im[y:bottom,x:right][hit] for im in images]
        original,paint,back=samples
        # Require the candidate to exceed both stock observations.
        delta=np.minimum(paint-original,paint-back)
        measured[half]=dict(box=[int(q) for q in (x,y,right,bottom)],projectedPixels=int(hit.sum()),
            medianLuma=[round(float(np.median(s)),2) for s in samples],brighterBy12=int((delta>12).sum()),
            controlNoiseP95=round(float(np.percentile(abs(original-back),95)),2))
        draw.rectangle((int(x)-2,int(y)-2,int(right)+2,int(bottom)+2),outline='#dfb652',width=1)
    annotated.save(folder/'located.png')
    offTarget=[int(((abs(a-images[0])>12)&outside).sum()) for a in images[1:]]
    write(folder/'review.json',dict(sources=[ref(source),*[ref(p) for p in frames]],padToFloorCm=pads,regions=measured,
        treatment='Non-emissive casings and shoe tops, original metal rods' if passive else 'Visibility control with emissive MI_mat_0015',
        outsideBoxesChangeOver12=dict(coating=offTarget[0],restored=offTarget[1]),
        sampling='Rest-pose exact eight-part source silhouette. Counts can include pixels hidden by other meshes. Paired brightness changes use stock and restored frames.'))
    print(measured)


if __name__=='__main__': review(int(sys.argv[1]),'--passive' in sys.argv[2:])
