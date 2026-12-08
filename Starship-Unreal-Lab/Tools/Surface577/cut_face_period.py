"""Check the cut channel's image-space repetitions against its installed 16 m UV tile."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from diagnose import A, E, L, read, ref, sha, write
from compare_rock_relief import mesh_delta

sys.path.insert(0, str(L / 'Tools/Foundation574'))
from check_views import xyz, ue_basis


def sample_mesh(mesh, sample, rect):
    """First hit on the whole mother rock; interpolate original FBX UV at pixel centres."""
    root_pos, rotation, scale = sample['siteRoot'].split('|')
    root = ue_basis(xyz(rotation))
    eye = (xyz(sample['camera']) - xyz(root_pos)) @ root.T
    assert np.allclose(eye, xyz(sample['siteCameraCm']), atol=.005, rtol=0) and np.allclose(xyz(scale),1)
    axes = ue_basis(xyz(sample['rotation'])) @ root.T
    focal = 640 / np.tan(np.deg2rad(sample['fov']/2))
    x0,y0,x1,y1 = rect
    yy,xx = np.mgrid[y0:y1,x0:x1]
    rays = axes[0] + (xx[...,None]+.5-640)/focal*axes[1] - (yy[...,None]+.5-360)/focal*axes[2]
    triangles = mesh['triangles'][:,:,[1,0,2]]
    camera_points = (triangles-eye) @ axes.T
    # Reject only fully-behind triangles or positive-depth triangles wholly outside the ROI.
    screen = camera_points[:,:,1:]/camera_points[:,:,:1]*[focal,-focal] + [640,360]
    front = camera_points[:,:,0]
    eligible = (front.max(1)>0) & ((front.min(1)<=0) | ((screen.max(1)>[x0,y0]) & (screen.min(1)<[x1,y1])).all(1))
    depth = np.full(xx.shape,np.inf)
    ids = np.full(xx.shape,-1)
    coords = np.zeros((*xx.shape,2))
    for i in np.flatnonzero(eligible):
        a,b,c = triangles[i]
        ab,ac = b-a,c-a
        normal = np.cross(ab,ac)
        denom = rays @ normal
        t = np.divide((a-eye) @ normal,denom,out=np.zeros_like(denom),where=abs(denom)>1.e-9)
        close = (t>0) & (t<depth)
        if not close.any():
            continue
        p = eye-a+t[...,None]*rays
        u = p @ np.cross(ac,normal)/(normal@normal)
        v = p @ np.cross(normal,ab)/(normal@normal)
        use = close & (u>=0) & (v>=0) & (u+v<=1)
        depth[use] = t[use]
        ids[use] = i
        uv0,uv1,uv2 = mesh['uv'][i]
        coords[use] = uv0+u[use,None]*(uv1-uv0)+v[use,None]*(uv2-uv0)
    coords[...,1] = 1-coords[...,1]  # actual FBX importer V convention
    return coords, ids, (ids>=0) & (mesh['slots'][ids]==1)


def texture_values(image, uv):
    # Filter to this sample's projected footprint; source image wraps in both axes.
    h,w = image.shape[:2]
    p = uv*[w,h]-.5
    ij = np.floor(p).astype(int)
    x,y = ij[...,0],ij[...,1]
    fx,fy = (p-ij).transpose(2,0,1)
    a = image[y%h,x%w]*(1-fx)+image[y%h,(x+1)%w]*fx
    b = image[(y+1)%h,x%w]*(1-fx)+image[(y+1)%h,(x+1)%w]*fx
    return a*(1-fy)+b*fy


def correlate(a,b,mask):
    return round(float(np.corrcoef(a[mask],b[mask])[0,1]),3)


def surface_variation(a,faces,mask):
    result=a.copy()
    for i in np.unique(faces[mask]):
        same=mask & (faces==i)
        result[same]-=np.mean(a[same])
    return result


def main():
    out=E/'cut-tile'
    out.mkdir(exist_ok=True)
    rock=A/'ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/fbx/SM_W14_MotherRock.fbx'
    mesh=mesh_delta.arrays(mesh_delta.k.read(rock))
    recipe=A/'ART-WORLD-11-belt-mine-worksite-v1/candidate-cutface-p0/binding.json'
    bc=read(recipe)['materialInstance']['textures']['BC']
    tex=L.parent/bc['file']
    assert sha(tex)==bc['sha256']
    with Image.open(tex) as src:
        source=src.convert('RGB')
    reports=[]
    for tag,rect,base in [
        ('approach',(705,216,953,243),'RockEnvironment585'),
        ('berth',(1060,216,1198,252),'RockMaterial578')]:
        folder=L/'Automation/Evidence'/base/'terminal/shipping/720'
        phase=folder/'phase-108.json'
        name=('near-exterior' if tag=='approach' else 'berth-wide')+'-after.png'
        shot=folder/name
        assert sha(shot)==read(folder/'originals.json')[name]
        sample=next(s for s in read(phase)['presentationMetrics']['samples'] if s['file']==name)
        uv,faces,valid=sample_mesh(mesh,sample,rect)
        assert valid.mean()>.9, 'ROI does not predominantly hit the cut channel'
        with Image.open(shot) as im:
            full=im.convert('RGB')
        actual=np.asarray(full.crop(rect).convert('L'),dtype=float)
        # Typical footprint in source texels, using derivatives only within a face.
        widths=[]
        for axis in (0,1):
            same=(np.diff(faces,axis=axis)==0)
            widths.append(np.median(np.linalg.norm(np.diff(uv,axis=axis),axis=2)[same])*source.width)
        mip_px=int(np.clip(round(source.width/max(1,max(widths))),4,source.width))
        tile=np.asarray(source.resize((mip_px,mip_px),Image.Resampling.BOX).convert('L'),dtype=float)
        signal=surface_variation(actual,faces,valid)
        correlations={}
        for label,offset in [('aligned',[0,0]),('onePeriodU',[1,0]),('quarterU',[.25,0]),('quarterV',[0,.25]),('halfUV',[.5,.5])]:
            filtered=texture_values(tile,uv+offset)
            correlations[label]=correlate(signal,surface_variation(filtered,faces,valid),valid)
        assert correlations['onePeriodU']==correlations['aligned']
        x0,y0,x1,y1=rect
        centre=uv[(y1-y0)//2]
        grad=np.median(np.diff(centre,axis=0),axis=0)
        mono=texture_values(tile,uv)
        mono_image=Image.fromarray(np.clip(mono.round(),0,255).astype('uint8'))
        # Compare at native pixel scale. The inset is the BC prediction, not a game image.
        board=full.copy()
        draw=ImageDraw.Draw(board)
        draw.rectangle((x0-1,y0-1,x1,y1),outline='#ffce79')
        board.paste(mono_image,(x0,620))
        draw.rectangle((x0-1,619,x1,620+y1-y0),outline='#7cf3fe')
        draw.text((x0,600),'UV / BaseColor',fill='#7cf3fe',stroke_width=1,stroke_fill='black')
        img=out/(tag+'-registered.png')
        board.save(img)
        reports.append(dict(view=tag,source=ref(shot),receipt=ref(phase),roi=rect,cutSlotPixels=int(valid.sum()),
                            sampledPixels=int(valid.size),uniqueCutFaces=int(len(np.unique(faces[valid]))),
                            sourceTexelsPerPixel=widths,filteredTileWidth=mip_px,
                            horizontalUvPerPixel=grad.tolist(),withinFaceCorrelation=correlations,overlay=ref(img)))
    write(out/'measurement.json',dict(mother=ref(rock),baseColor=ref(tex),binding=ref(recipe),views=reports,
          method='Manually selected unobstructed native pixels. Camera rays, FBX UVs and V flip; compare source BC to measured screenshot luma after removing each triangle mean. Offset controls use the same mips and faces.',
          limitation='Source BC prediction omits normal and ORM sampling, shadowing, tone mapping, BC1 compression and exact GPU mip selection. Correlation does not assign all contrast to BC.'))
    for r in reports:
        print(r['view'],r['cutSlotPixels'],r['filteredTileWidth'],r['horizontalUvPerPixel'],r['withinFaceCorrelation'])


if __name__=='__main__':
    main()
