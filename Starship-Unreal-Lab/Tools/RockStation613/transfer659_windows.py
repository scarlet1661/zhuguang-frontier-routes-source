"""CPU visibility survey for the author's transfer greybox, in installed station metres."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

folder = Path(__file__).resolve().parent
sys.path[:0] = [str(folder), str(folder.parent/'Foundation574')]
from check_views import ue_basis, xyz
from transfer659_sight import evidence, read, site


def survey():
    scene, lo, hi = site()
    # Include the final bridge conservatively. Its bounds are in station centimetres
    # in the assembly, converted to station metres by site().
    corners = np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
    sides = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    scene['bridge-bounds'] = corners[[tri for a,b,c,d in sides for tri in ((a,b,c),(a,c,d))]]
    owners = np.repeat(list(scene),[len(mesh) for mesh in scene.values()])
    vertices = np.concatenate(list(scene.values())).reshape(-1,3)
    tree = BVHTree.FromPolygons(vertices.tolist(),np.arange(len(vertices)).reshape(-1,3).tolist(),all_triangles=True)
    src = evidence/'BerthContact641/terminal/shipping/720'
    photos = {}
    cameras = {}
    for shot in read(src/'phase-108.json')['presentationMetrics']['samples']:
        name = Path(shot['file']).stem
        if name not in ('berth-wide','approach-near'):
            continue
        path = src/shot['file']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == read(src/'originals.json')[shot['file']]
        photos[name] = dict(path=str(path),sha256=digest)
        cameras[name] = (xyz(shot['siteCameraCm'])/100,
                         ue_basis(xyz(shot['rotation']))@ue_basis(xyz(shot['siteRoot'].split('|')[1])).T,
                         640/np.tan(np.deg2rad(shot['fov']/2)))

    def project(name, point):
        eye, basis, focal = cameras[name]
        ray = point-eye
        front,right,up = basis@ray
        assert front>0
        pixel = [round(640+focal*right/front,1),round(360-focal*up/front,1)]
        hit = tree.ray_cast(Vector(eye),Vector(ray).normalized(),float(np.linalg.norm(ray))-.015)[2]
        clear = hit is None
        if name=='berth-wide' and 530<=pixel[0]<=770 and 313<=pixel[1]<=407:
            clear = False
        if name=='approach-near' and 476<=pixel[0]<=854 and 222<=pixel[1]<=502:
            clear = False
        # The source frames show open space under the top bar by y=56.
        clear = clear and 0<=pixel[0]<1280 and 56<=pixel[1]<610
        return pixel,bool(clear),str(owners[hit]) if hit is not None else None

    data = read(evidence/'FeedPocket629/study.json')
    start,end = (np.array(data[key]) for key in ('skipLip','crusherHopperTop'))
    direct = {name:[project(name,start+t*(end-start)) for t in np.linspace(0,1,101)] for name in cameras}
    # Sample alternate positions within the transfer area. The test target spans
    # 4 m parallel to station X and 2 m in height. Nine rays reduce pinhole hits.
    candidates = []
    supported = 0
    dx = np.array([[x,0,z] for x in (-2,0,2) for z in (-1,0,1)])
    for x in range(-136,-15,8):
        for y in range(64,145,4):
            for z in range(4,39,4):
                pos = np.array([x,y,z])
                below,n,face,drop = tree.ray_cast(Vector(pos),Vector((0,0,-1)),70)
                if face is None or drop<=1 or abs(n.z)<=.65:
                    continue
                # Only consider a site floor/deck/rock under the transfer point.
                if owners[face] not in ('foundation574/rock00','004','005','006','007','008','009','northWall'):
                    continue
                supported += 1
                views = {}
                for name in cameras:
                    samples = [project(name,pos+offset) for offset in dx]
                    if all(row[1] for row in samples):
                        views[name] = samples[4][0]
                if views:
                    candidates.append(dict(siteM=pos.tolist(),views=views,below=str(owners[face]),dropM=round(drop,2)))
    # Low north-deck alternatives near the west side of the existing gantry.
    # Choose the closest tested point to (-48,68,4) that exposes both face directions.
    deck = [row for row in candidates if row['below']=='009' and len(row['views'])==2 and row['siteM'][2]<=12]
    deck.sort(key=lambda row:np.linalg.norm(np.array(row['siteM'])-[-48,68,4]))
    for row in deck:
        reference = np.array(row['siteM'])
        if all(project(name, reference+off)[1] for name in cameras for off in dx[:,[1,0,2]]):
            break
    else:
        raise ValueError('No low deck sample exposes both face directions')
    probe = next(row for row in candidates if row['siteM']==reference.tolist())
    assert probe['below']=='009' and len(probe['views'])==2
    projected = {}
    for name in cameras:
        projected[name] = {}
        for orientation, offsets in (('X',dx),('Y',dx[:,[1,0,2]])):
            samples = [project(name,point) for point in reference+offsets]
            pixels = np.array([sample[0] for sample in samples])
            projected[name][orientation] = dict(sizePx=np.ptp(pixels,axis=0).round(1).tolist(),
                                               visibleSamples=sum(sample[1] for sample in samples))
    result = dict(direct=direct,photos=photos,supported=supported,visible=candidates,
                  reference=dict(**probe,orientations=projected),
                  scope='CPU visibility of nine sample points on a 4 x 2 m vertical rectangle. Ground is one downward ray. No proposed route, swept clearance, fixture or structural acceptance.')
    (evidence/'Transfer659/view-windows.json').write_text(json.dumps(result,ensure_ascii=False),encoding='utf8')
    print('Ground ray / visible / both:',supported,{name:sum(name in p['views'] for p in candidates) for name in cameras},sum(len(p['views'])==2 for p in candidates))


if __name__=='__main__':
    survey()
