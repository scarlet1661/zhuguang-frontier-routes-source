"""Measure available depth behind the starboard access cover in two real berth frames."""
import numpy as np
from PIL import Image, ImageDraw

from berth_panels653 import L, family, read, ref, surfaces, write, xyz, ue_basis
from passage650 import axis_hits


def pixels(points, camera, size):
    d=(points-xyz(camera['eye']))@ue_basis(xyz(camera['rotation'])).T
    assert (d[:,0]>0).all()
    return np.array(size)/2+d[:,1:]*[1,-1]/d[:,:1]*size[0]/(2*np.tan(np.deg2rad(camera['fov']/2)))


def main():
    evidence=L/'Automation/Evidence'
    out=evidence/'Shoulder670'
    out.mkdir(exist_ok=True)
    tri,part,_,_=surfaces()
    cover='part_02492'
    shoulder='part_02488'
    select=np.isin(part,[cover,shoulder])
    t,p=tri[select],part[select]
    # Cast at each longitudinal FBX segment centre and at three interior heights.
    rows=[]
    for x in np.arange(-740,-439,40):
        for z in (60,95,135):
            hits=axis_hits(t,p,[x,0,z],1)
            face=max(h for name,h in hits if name==cover)
            backing=max(h for name,h in hits if name==shoulder)
            rows.append([float(x),face,float(z),backing])
    data=np.array(rows)
    face=data[:,:3]
    backing=face.copy()
    backing[:,1]=data[:,3]
    clearance=face[:,1]-backing[:,1]
    assert len(rows)==24 and min(clearance)>0
    views={}
    manifest=read(L/'SourceData/import-manifest.json')
    original=next(r for r in manifest['parts'] if r['id']==cover)
    whole=tri[part==cover].reshape(-1,3)
    for height in (720,1080):
        folder=evidence/f'Canopy657/terminal/shipping/{height}'
        shot=folder/'haven-glass.png'
        assert ref(shot)['sha256']==read(folder/'originals.json')[shot.name]
        capture=read(folder/'phase-108.json')
        cam,=[s for s in capture['presentationMetrics']['samples'] if s['file']==shot.name]
        picture=Image.open(shot).convert('RGB')
        outer=pixels(whole,cam,picture.size)
        front=pixels(face,cam,picture.size)
        rear=pixels(backing,cam,picture.size)
        projected=np.linalg.norm(front-rear,axis=1)
        low,high=np.floor(outer.min(0)).astype(int),np.ceil(outer.max(0)).astype(int)
        crop_bounds=(*map(int,low-12),*map(int,high+12))
        image=picture.crop(crop_bounds)
        image.save(out/f'original-crop-{height}.png')
        diagram=picture.copy()
        draw=ImageDraw.Draw(diagram)
        draw.rectangle(crop_bounds,outline='#f4c76a',width=1)
        for a,b in zip(front,rear):
            draw.line([tuple(a),tuple(b)],fill='#ffcd62',width=1)
            cx,cy=np.round(a).astype(int)
            draw.point((cx,cy),fill='#32e0d0')
        diagram.save(out/f'sampled-{height}.png')
        views[str(height)]=dict(original=ref(shot),camera=cam,coverBoundsPx=[*map(int,low),*map(int,high)],
            projectedSideClearancePx=[round(float(projected.min()),3),round(float(projected.max()),3)])
    write(out/'cover-section.json',dict(cover=original['sourcePath'],source=ref(L/'SourceData/FBX'/original['fbx']),
        backing=ref(family/'candidate-starboard-surface-p0/fbx/part_02488.fbx'),
        views=views,samplesXYZAndBackingYInShipCm=data.round(4).tolist(),spanAlongShipYcm=[float(clearance.min()),float(clearance.max())],
        scope='Source meshes in installed bindings; measurements along ship +Y, not face normal. Pixel spacing is the displacement of an existing point, not a visibility threshold for bevel shading.',
        verdict='Do not cut a deep handle pocket into the cover alone: the power shoulder fills the space. Do not assign a new coating or revive the small latch experiment on this evidence.'))
    print(views['720']['coverBoundsPx'],views['1080']['coverBoundsPx'],clearance.min(),clearance.max(),[v['projectedSideClearancePx'] for v in views.values()])


if __name__=='__main__':
    main()
