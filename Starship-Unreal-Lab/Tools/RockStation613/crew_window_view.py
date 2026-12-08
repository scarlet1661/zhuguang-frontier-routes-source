"""Is the existing watch-cabin glazing visible from the published berth camera?"""
from pathlib import Path
import numpy as np
from PIL import Image
from beacon664_compare import evidence, lab, mine_rows, read, sha, ue_basis, unpack, write, xyz

def main():
    row = mine_rows('Foreground665')['belt_mine/reuse00']
    assert row['forcedLod'] == 1 and 'visualAsset' not in row and row['scale'] == 1
    ref = read(lab/'Docs/ArtContracts/ART-WORLD-11-crew-module-main616.json')['sources']['fbx0']
    src = lab.parent/ref['path']
    assert sha(src) == ref['sha256']
    mesh = unpack(src)
    glass = mesh['names'].index('MI_AGP006_WindowWarm')
    dark = mesh['names'].index('MI_AGP006_StructureDark')
    tri = (mesh['tris'][:,:,[1,0,2]] @ np.array([row[k+'AxisUe'] for k in 'xyz']) + row['locationUeCm']) / 100
    base = evidence/'Foreground665/terminal/shipping/720'
    image = np.array(Image.open(base/'berth-wide.png').convert('RGB'))
    shot = next(s for s in read(base/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
    axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    camera = (tri-xyz(shot['siteCameraCm'])/100) @ axes.T
    assert camera[:,:,0].min() > 0
    h,w = image.shape[:2]
    depth = np.full((h,w),np.inf)
    owner = np.full((h,w),-1)
    all_glass = np.zeros((h,w),bool)
    screen = [w/2,h/2]+w*.5/np.tan(np.deg2rad(shot['fov']*.5))*camera[:,:,1:]*[1,-1]/camera[:,:,:1]
    for face,z,material in zip(screen,camera[:,:,0],mesh['slots'],strict=True):
        lo = np.maximum(np.floor(face.min(0)).astype(int),0)
        hi = np.minimum(np.ceil(face.max(0)).astype(int),[w,h])
        x,y = lo
        r,b = hi
        if x>=r or y>=b:
            continue
        yy,xx=np.mgrid[y:b,x:r]+.5
        a,c,d=face
        ux,uy=c-a
        vx,vy=d-a
        den=ux*vy-uy*vx
        if abs(den)<1e-9:
            continue
        s=((xx-a[0])*vy-(yy-a[1])*vx)/den
        t=(ux*(yy-a[1])-uy*(xx-a[0]))/den
        inside=(s>=0)&(t>=0)&(s+t<=1)
        iz=(1-s-t)/z[0]+s/z[1]+t/z[2]
        dist=1/np.maximum(iz,1e-9)
        crop=np.s_[y:b,x:r]
        nearer=inside & (dist<depth[crop])
        depth[crop][nearer]=dist[nearer]
        owner[crop][nearer]=material
        if material==glass:
            all_glass[crop]|=inside
    window=owner==glass
    ys,xs=np.where(window)
    paneVertices=tri[mesh['slots']==glass].reshape(-1,3)
    report=dict(photo=sha(base/'berth-wide.png'),source=sha(src),geometry='Module-only two-sided depth buffer; excludes other actors.',
        glazingSiteXRangeM=[round(float(paneVertices[:,0].min()),2),round(float(paneVertices[:,0].max()),2)],
        glazingFaces=int((mesh['slots']==glass).sum()),glazingProjectedPx=int(all_glass.sum()),glazingAfterSelfOcclusionPx=int(window.sum()),
        glazingBounds=None if not len(xs) else [int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],
        darkBlockSampleSlot=mesh['names'][owner[139,632]],darkBlockSampleRGB=image[139,632].tolist())
    assert owner[139,632]==dark
    write(evidence/'Apron681/crew-window-visibility.json',report)
    print(report)

if __name__=='__main__':
    main()
