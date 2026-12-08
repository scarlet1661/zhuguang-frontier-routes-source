"""Check the old MAIN612 XY cutting pattern against the visible MAIN665 berth quarry."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from beacon664_compare import evidence, lab, xyz, ue_basis
sys.path.insert(0,str(lab/'Tools'))
from Workflow.builds import digest, write


def read(path):
    return json.loads(path.read_bytes())


def sample_surface(height, geometry, target, photo_record):
    folder = evidence/'Foreground665/terminal/shipping'/str(height)
    shot = next(s for s in read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
    old = next(s for s in read(evidence/f'Mouth624/terminal/shipping/{height}/phase-108.json')['presentationMetrics']['samples'] if s['file']==shot['file'])
    assert all(old[k]==shot[k] for k in ('siteCameraCm','siteRoot','rotation','fov','exposure'))
    photo = folder/shot['file']
    assert digest(photo)==photo_record['sha256']
    rgb = np.array(Image.open(photo).convert('RGB'))
    footprint = evidence/f'Mouth624/workface-study/berth-wide-{height}-footprint.npz'
    with np.load(footprint) as source:
        ys,xs = np.nonzero(source['mask'])
    h,w = rgb.shape[:2]
    eye = xyz(shot['siteCameraCm'])/100
    fwd,right,up = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = w/2 / np.tan(np.deg2rad(shot['fov']/2))
    rays = fwd + ((xs+.5-w/2)/focal)[:,None]*right - ((ys+.5-h/2)/focal)[:,None]*up
    depth = np.full(len(xs), np.inf)
    normals = np.zeros((len(xs),3))
    hits = np.full(len(xs),-1)
    for face in target:
        a,b,c=geometry[face]
        e1,e2=b-a,c-a
        n=np.cross(e1,e2)
        det=rays@n
        t=np.divide((a-eye)@n,det,out=np.full_like(det,-1.),where=np.abs(det)>1e-9)
        rel=eye+t[:,None]*rays-a
        u=np.cross(rel,e2)@n / (n@n)
        v=np.cross(e1,rel)@n / (n@n)
        match=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)&(t>0)&(t<depth)
        depth[match]=t[match]
        normals[match]=n/np.linalg.norm(n)
        hits[match]=face
    assert np.isfinite(depth).all()
    pos=eye+depth[:,None]*rays
    return photo,footprint,rgb,ys,xs,hits,pos,normals,depth,rays,right,up,focal


def probe(height, geometry, target, mask, layout, photo_record, out):
    photo,footprint,rgb,ys,xs,hits,pos,normals,depth,rays,right,up,focal=sample_surface(height,geometry,target,photo_record)
    h,w=rgb.shape[:2]
    # Use author coordinates and the R macro-pass channel. Bilinear at mip 0
    # describes source detail only; no claim about UE mip selection or exposure response.
    uv=(pos[:,:2]*100-[layout['x0Cm'],layout['y0Cm']])/[layout['lxCm'],layout['lyCm']]
    assert (uv>=0).all() and (uv<=1).all()
    ij=uv*np.array(mask.shape[::-1])-.5
    lo=np.floor(ij).astype(int)
    tx,ty=(ij-lo).T
    x,y=lo.T
    red=((1-tx)*(1-ty)*mask[y,x]+tx*(1-ty)*mask[y,x+1]+(1-tx)*ty*mask[y+1,x]+tx*ty*mask[y+1,x+1])
    clip=rgb.copy()
    clip[ys,xs]=np.round(red[:,None]).astype('uint8')
    Image.fromarray(clip).save(out/f'macro-mask-{height}.png')
    luma=rgb[ys,xs]@[.2126,.7152,.0722]
    nz=np.abs(normals[:,2])
    def distribution(values):
        return np.percentile(values,[5,50,95]).round(2).tolist()
    result={}
    for key,choice in [('riser',nz<.5),('tread',nz>=.5)]:
        result[key]=dict(pixels=int(choice.sum()),visiblePercent=round(100*choice.mean(),2),
                         xyAreaOverSurfaceP5P50P95=distribution(nz[choice]),
                         neutralRedPercent=round(100*np.mean(abs(red[choice]-128)<.5),2),
                         unfilteredRedP5P50P95=distribution(red[choice]),
                         nativeDisplayLumaP5P50P95=distribution(luma[choice]))
    # Faces 78 and 484 form the same unbroken riser. Compare both mappings
    # using identical one-metre squares in site coordinates.
    panel=(hits==78)|(hits==484)
    points=pos[panel]
    cells=[]
    for axes in [(0,1),(0,2)]:
        cells.append((np.floor(points[:,axes[0]]).astype(int)+np.floor(points[:,axes[1]]).astype(int))%2)
    board=Image.new('RGB',(w,h*2))
    for i,pat in enumerate(cells):
        diag=rgb.copy()
        diag[ys[panel],xs[panel]]=np.where(pat[:,None]!=0,180,65)
        board.paste(Image.fromarray(diag),(0,i*h))
    board.save(out/f'riser-grid-{height}.png')
    pbox=[int(xs[panel].min()),int(ys[panel].min()),int(xs[panel].max()+1),int(ys[panel].max()+1)]
    # Singular values are metres per pixel along the two screen-space principal axes.
    n=normals[panel];v=rays[panel]
    dp=[]
    for step in [right/focal,-up/focal]:
        dp.append(depth[panel,None]*(step-v*((n@step)/np.sum(n*v,axis=1))[:,None]))
    footprints=np.linalg.svd(np.stack(dp,axis=2),compute_uv=False)
    scale=distribution(footprints[:,0])
    panel_data=dict(faces=[78,484],visiblePixels=int(panel.sum()),boundsPx=pbox,
                    worstDirectionMetresPerPixelP5P50P95=scale,
                    neutralRedPercent=round(100*np.mean(abs(red[panel]-128)<.5),2),
                    newProjection='u=(siteX_m+169)/26, v=(9-siteZ_m)/18; single shared 26x18 m face; mask only these two source triangles')
    return dict(height=height,photo=photo_record['path'],sha256=digest(photo),originalFootprintSHA=digest(footprint),
                samples=len(xs),groups=result,panel=panel_data)


def main():
    base=evidence/'Mouth624'
    source=read(base/'workface-source.json')
    path=Path(source['geometry']['path'])
    assert digest(path)==source['geometry']['sha256']
    geo=read(path)
    triangles=np.array(geo['vertices'])[geo['faces']]
    draft=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/wip-cut-channel-main612/draft'
    spec=read(draft/'mask-report.json')
    texture=draft/'T_W14_CutChannel_M.png'
    assert digest(texture)==spec['texture']['sha256']
    mask=np.asarray(Image.open(texture))[:,:,0]
    images=read(evidence/'Foreground665/normal/visual-review.json')['images']
    out=evidence/'CutMapping673'
    out.mkdir(exist_ok=True)
    target=[row['faceInClearBlockout'] for row in source['faces']]
    rows=[probe(p['height'],triangles,target,mask,spec['layout'],p,out) for p in images if p['state']=='berth-wide']
    assert [r['height'] for r in rows]==[720,1080]
    write(out/'mapping.json',dict(sourceMaskSHA=digest(texture),geometrySHA=digest(path),sourceFaces=target,
          areaExplanation='Absolute Z normal = XY projection area / true area. Images show raw R in grayscale only on the selected visible patch.',
          scope='MAIN624 visibility footprint transferred to matching MAIN665 cameras. Before HUD/post-process, excluding other cut faces. No material install, renderer or new native capture.',views=rows))
    print([r['groups'] for r in rows])


if __name__=='__main__':
    main()
