"""Locate the near teeth at native image scale, and review recorded Shipping motion."""
import sys

import numpy as np
from PIL import Image, ImageDraw

from feeder711_rotor import family, game, root, triangles_from_obj
from left_face699 import first_hits, ue_basis, xyz


def read_geometry():
    fixed, _ = triangles_from_obj(root/'fixed-fit/fixed-fit.obj')
    drum, _ = triangles_from_obj(root/'drum/drum.obj')
    params = game.read(family/'motion-drum-spin-p0/data/unreal-drum-spin.json')
    pivot = np.array(params['pivotUeCm'])
    axis = np.array(params['axisUnitUe'])
    return fixed, drum, pivot, axis/np.linalg.norm(axis), params


def reference(height):
    folder = root.parent/str(height)
    receipt = game.read(folder/'captures.json')
    photo = folder/'berth-wide.png'
    assert game.digest(photo) == receipt['images'][photo.name]
    shot, = (s for s in receipt['samples'] if s['file'] == photo.name)
    return photo, shot


def locate(height):
    photo, shot = reference(height)
    fixed, drum, pivot, axis, params = read_geometry()
    pivot = pivot/100
    eye = xyz(shot['siteCameraCm'])/100
    axes = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    focal = height*8/9 / np.tan(np.deg2rad(shot['fov']/2))
    centre = np.array([height*8/9, height/2])
    def screen(points):
        coords = (points-eye) @ axes.T
        return centre + coords[...,1:]*[focal,-focal]/coords[...,0,None]
    bounds = screen(drum.reshape(-1,3)+pivot)
    x0,y0 = np.floor(bounds.min(0)-4).astype(int)
    x1,y1 = np.ceil(bounds.max(0)+4).astype(int)
    xs, ys = np.arange(x0,x1)+.5, np.arange(y0,y1)+.5
    depth, owner, face = first_hits({'frame':fixed,'drum':drum+pivot},eye,axes,focal,xs,ys,height)
    ny,nx = np.nonzero(owner==1)
    pixels = np.column_stack((xs[nx],ys[ny]))
    rays = np.column_stack((np.ones(len(nx)),(pixels-centre)/[focal,-focal])) @ axes
    radial = eye + depth[ny,nx,None]*rays - pivot
    normals = np.cross(drum[:,1]-drum[:,0],drum[:,2]-drum[:,0])
    normals /= np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-10)
    front = abs(normals[face[ny,nx]] @ axis)<.8
    angle = np.deg2rad(params['degPerSec']/30)
    turned = radial*np.cos(angle) + np.cross(axis,radial)*np.sin(angle) + (radial@axis)[:,None]*axis*(1-np.cos(angle))
    projected = screen(pivot+turned)-pixels
    selected = front & (projected[:,1]<-.5)
    assert selected.any()
    photo_image = Image.open(photo).convert('RGB')
    crop = (x0-10,y0-8,x1+10,y1+8)
    marked = photo_image.copy()
    ImageDraw.Draw(marked).point([tuple(p) for p in pixels[selected].astype(int)],fill='#ecaa44')
    w,h=crop[2]-crop[0],crop[3]-crop[1]
    sheet=Image.new('RGB',(2*w+2,h))
    sheet.paste(photo_image.crop(crop));sheet.paste(marked.crop(crop),(w+2,0))
    sheet.resize((sheet.width*4,h*4),Image.Resampling.NEAREST).save(root/f'near-teeth-{height}.png')
    return dict(height=height,source=game.digest(photo),projectedDrumPixels=len(nx),mantlePixels=int(front.sum()),
                risingHalfPixelOrMore=int(selected.sum()),medianRisePx=float(-np.median(projected[selected,1])),
                scope='Static frame with CPU projection of split meshes. Other station geometry and temporal filtering excluded.')


def review(height,version='client-r2'):
    folder = root/version/str(height)
    receipt = game.read(folder/'captures.json')
    assert receipt['testOnly'] and receipt['clientSha256']==game.read(folder.parent/'build.json')['sha256']
    _, original = reference(height)
    _, _, pivot, axis, params = read_geometry()
    shots=[s for s in receipt['samples'] if s['file'].startswith('rotor-')]
    assert [s['file'] for s in shots] == [f'rotor-{i:03d}.png' for i in range(32)]
    for s in shots:
        assert game.digest(folder/s['file']) == receipt['images'][s['file']]
        assert s['fixed']==shots[0]['fixed']
        for key in ('siteCameraCm','siteRoot','rotation','fov','external','seated','exposure'):
            assert s[key]==original[key],key
        np.testing.assert_allclose(xyz(s['drumPivot']),pivot,atol=.005,rtol=0)
    tip=np.array([xyz(s['drumTip']) for s in shots])-pivot
    np.testing.assert_allclose(np.linalg.norm(tip,axis=1),250,atol=.005,rtol=0)
    np.testing.assert_allclose(tip@axis,0,atol=.005,rtol=0)
    gap=np.diff([s['rotorSeconds'] for s in shots])
    assert np.all(gap>0) and np.all(np.diff([s['tick'] for s in shots])>0)
    angles=np.rad2deg(np.arctan2(np.cross(tip[:-1],tip[1:])@axis,np.sum(tip[:-1]*tip[1:],axis=1)))
    expected=gap*params['degPerSec']
    angle_errors=(angles-expected+180)%360-180
    if version!='client':
        np.testing.assert_allclose(angle_errors,0,atol=.005,rtol=0)
    images=[Image.open(folder/s['file']).convert('RGB') for s in shots]
    duration=np.round(np.append(gap,gap[-1])*1000).astype(int)
    if version!='client':
        images[0].save(folder/'berth-rotor.webp',lossless=True,method=2,save_all=True,
                       append_images=images[1:],duration=duration.tolist(),loop=0)
    # Same near-side strip as the prior decoded author video, in native pixels.
    x0,y0,x1,y1=np.rint(np.array([767,175,778,190])*height/720).astype(int)
    margin=round(3*height/720)
    frames=[np.asarray(im.crop((x0,y0-margin,x1,y1+margin)).convert('L'),dtype=float) for im in images]
    drift={'up':0,'still':0,'down':0,'tie':0}
    for before,after in zip(frames[:-1],frames[1:]):
        errors=[np.abs(before[margin:margin+y1-y0]-after[i:i+y1-y0]).mean() for i in range(2*margin+1)]
        best=np.flatnonzero(np.isclose(errors,min(errors),atol=1.e-8,rtol=0))
        label='tie' if len(best)!=1 else ('up','still','down')[int(np.sign(best[0]-margin))+1]
        drift[label]+=1
    return dict(height=height,client=receipt['clientSha256'],intervals=len(gap),seconds=float(gap.sum()),
                maxGapMs=float(gap.max()*1000),halfToothPitchExceeded=int(sum(abs(angles)>=params['loop']['toothPitchDeg']/2)),
                imageStripXYXY=[int(n) for n in (x0,y0,x1,y1)],nearSideDisplacementCounts=drift,
                expectedAngleRange=[float(expected.min()),float(expected.max())],
                measuredAngleRange=[float(angles.min()),float(angles.max())],maxAngleErrorDeg=float(np.max(abs(angle_errors))),
                passedKinematics=bool(np.max(abs(angle_errors))<=.005))


if __name__=='__main__':
    action={'locate':locate,'review':review,'diagnose-r1':lambda h:review(h,'client')}[sys.argv[1]]
    results=[action(h) for h in (720,1080)]
    game.write(root/(sys.argv[1]+'-motion.json'),results)
    print(results)
