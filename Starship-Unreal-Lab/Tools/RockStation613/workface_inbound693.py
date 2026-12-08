"""Test the two ends of the proposed mine handling chain along a recorded inbound leg."""
from collections import Counter
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

from transfer659_sight import evidence, lab, mine_rows, read, site
sys.path.insert(0, str(lab/'Tools/Foundation574'))
from check_views import sha, write, xyz, ue_basis


def sight(scene, target, eyes, *, reverse=False):
    rays = eyes-target
    a,b,c = np.moveaxis(np.concatenate(list(scene.values())),1,0)
    names = np.repeat(list(scene),[len(tri) for tri in scene.values()])
    ab,ac = b-a,c-a
    offset = target-a
    cross = np.cross(offset,ab)
    numerator = (cross*ac).sum(1)
    blockers = []
    for ray in rays:
        p = np.cross(ray,ac)
        det = (ab*p).sum(1)
        valid = abs(det)>1e-9
        div = np.where(valid,det,1.)
        u,v = (offset*p).sum(1)/div,(cross*ray).sum(1)/div
        t = numerator/div
        # Exclude only contacts within 5 cm of either sampled endpoint.
        eps = .05/np.linalg.norm(ray)
        hit = valid & (u>=0) & (v>=0) & (u+v<=1) & (t>eps) & (t<1-eps)
        weight = 1-t if reverse else t
        blockers.append(str(names[np.argmax(np.where(hit,weight,-1))]) if hit.any() else None)
    return blockers


def main():
    out = evidence/'Boulder019'
    scene,lo,hi = site()
    released = mine_rows('ServiceLamp691')
    assert mine_rows('Foreground665') == released
    sys.path.insert(0,str(lab/'Tools/Outer561'))
    from review import unpack
    gantry = read(evidence/'Gantry618/review/admission.json')
    assembly = read(evidence/'Surface577/connections/main-review.json')
    sources = [Path(gantry['fbx'])]+[Path(p['source']) for p in assembly['parts']]
    hashes = [gantry['fbxSHA']]+[p['sourceSHA'] for p in assembly['parts']]
    for key,source,digest in zip(('000','001','002'),sources,hashes,strict=True):
        row = released['belt_mine/'+key]
        assert sha(source)==digest and row['visualAsset'].endswith('/'+source.stem)
        basis = np.array([row[a+'AxisUe'] for a in 'xyz'])
        tris = (unpack(source)['tris'][...,[1,0,2]]@basis*row['scale']+row['locationUeCm'])/100
        assert np.array_equal(scene[key],tris),key
    crusher = scene['002']
    cap = crusher[np.all(np.isclose(crusher[:,:,2],35.),axis=1)]
    assert len(cap)==2
    # Sample the actual two top faces independently, away from shared edges.
    top_points = np.array([a+(b-a)*(i+.25)/9+(c-a)*(j+.25)/9
                           for a,b,c in cap for i in range(9) for j in range(9-i)])
    # The later south bridge is represented by its envelope. Distinguish a
    # conservative bridge hit from a confirmed hit on a model.
    box = np.array([[x,y,z] for z in (lo[2],hi[2]) for y in (lo[1],hi[1]) for x in (lo[0],hi[0])])
    sides = [(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)]
    scene['bridge-envelope'] = box[[t for a,b,c,d in sides for t in ((a,b,c),(a,c,d))]]
    path = evidence/'Foreground665/terminal/shipping/720/phase-108.json'
    record = read(path)
    assert record['actualPackagedClient'] and record['passed']
    track = []
    for row in record['presentationMetrics']['track']:
        if not row['outbound'] and (not track or row['s']-track[-1]['s']>=.20):
            track.append(row)
    eyes = np.array([xyz(r['camera'])/100 for r in track])
    anchors = evidence/'Pickup675/anchors.json'
    hopper = evidence/'FeedPocket629/study.json'
    targets = dict(cut=read(anchors)['anchors']['cuttingHeadContact']['siteM'],
                   receiver=read(anchors)['anchors']['chuteOutlet']['siteM'],
                   crusher=read(hopper)['crusherHopperTop'])
    blockers = {name:sight(scene,np.array(target),eyes) for name,target in targets.items()}
    # Hopper centre can be inside its own wall. Probe above its rim and just
    # outside the quarry edge to distinguish self-occlusion from the gantry.
    offsets = dict(cut=[0.,-1.,1.],receiver=[0.,0.,1.],crusher=[0.,0.,2.])
    clearance = {k:sight(scene,np.array(p)+offsets[k],eyes) for k,p in targets.items()}
    samples = [dict(s=row['s'],eyeM=eye.tolist(),external=row['external'],
                    blockers={name:values[i] for name,values in blockers.items()})
               for i,(row,eye) in enumerate(zip(track,eyes))]
    summary = {name:dict(Counter(v or 'clear' for v in values)) for name,values in blockers.items()}
    clear = [i for i,r in enumerate(samples) if not any(r['blockers'].values())]
    groups = np.split(clear,np.where(np.diff(clear)!=1)[0]+1)
    windows = [dict(first=samples[g[0]]['s'],last=samples[g[-1]]['s'],samples=len(g))
               for g in groups if len(g)]
    flexible = sum(all(b[i] is None or clearance[k][i] is None for k,b in blockers.items())
                   for i in range(len(track)))
    verification, top_checks = {}, {}
    for shot in record['presentationMetrics']['samples']:
        eye = xyz(shot['siteCameraCm'])[None,:]/100
        verification[shot['file']] = {k:sight(scene,np.array(p),eye)[0] for k,p in targets.items()}
        top_checks[shot['file']] = dict(Counter(v or 'clear' for v in sight(scene,eye[0],top_points,reverse=True)))
        if shot['file']=='berth-wide.png':
            photo = path.parent/shot['file']
            assert sha(photo)==read(path.parent/'originals.json')[photo.name]
            board = Image.open(photo).convert('RGB')
            pen = ImageDraw.Draw(board)
            basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
            focal = board.width/2/np.tan(np.deg2rad(shot['fov']/2))
            for label,point in targets.items():
                z,r,u = basis @ (np.array(point)-eye[0])
                x,y = np.rint([board.width/2+focal*r/z,board.height/2-focal*u/z]).astype(int)
                colour = '#fcb65b' if verification[shot['file']][label] else '#65dfd6'
                pen.ellipse((x-5,y-5,x+5,y+5),outline=colour,width=2)
                pen.text((x+7,y-7),label,fill=colour,stroke_width=1,stroke_fill='#151b1e')
            board.save(out/'berth-targets.png')
    write(out/'inbound-sight.json',dict(sources={str(p):sha(p) for p in (path,anchors,hopper)},
          targetSiteM=targets, sampleCount=len(track), counts=summary,
          allThreeClearWindows=windows, offsetProbeM=offsets,
          offsetCounts={k:dict(Counter(v or 'clear' for v in b)) for k,b in clearance.items()},
          allThreeClearAllowingOffsets=flexible, capturedCameraChecks=verification,samples=samples,
          machinerySources=dict(zip(map(str,sources),hashes)),crusherTopSamples=top_checks,
          crusherTopBoundsM=[cap.min((0,1)).tolist(),cap.max((0,1)).tolist()],
          limits='Recorded inbound camera origins sampled at >=0.20 s. Two-sided geometric line of sight to three points, not three visible objects. No camera orientation, ship, HUD, lighting or screen size test.'))
    print(len(track),summary,windows,'offsets allowed',flexible,'cap',top_checks)


if __name__=='__main__':
    main()
