"""Check the two existing roof fixtures against the installed and revised hulls, in ship cm."""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
LAB = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from K01Shoulder837.clay import geometry, load_overlay, fbx

FIXTURES = {'part_02507': 'spineRail', 'part_01908': 'aerial'}
REFERENCE_PIXELS = {'grille': (840,445), 'lidAftLatch': (1040,449),
                    'lidCentre': (1120,457), 'lidForeLatch': (1200,455)}


def triangles(raw, pivot):
    points = raw['V'] * [100., -100., 100.] + pivot
    return points[raw['corners'][fbx.triangles(raw)]]


def tree(tris):
    points = tris.reshape((-1, 3))
    return BVHTree.FromPolygons(points.tolist(),np.arange(len(points)).reshape(-1,3).tolist(),all_triangles=True)


def in_view(targets, eye, bvh):
    retained = []
    for index, target in enumerate(targets):
        ray = target-eye
        point = bvh.ray_cast(Vector(eye),Vector(ray).normalized(),float(np.linalg.norm(ray))-.06)[0]
        if point is None:
            retained.append(index)
    return retained


def reference_hits(scene, groups, sample):
    """Which physically visible object lies under key landmarks in the selected image?"""
    eye = Vector(tuple(float(v.split('=')[1]) for v in sample['camera'].split()))
    pitch,yaw = np.radians([float(v.split('=')[1]) for v in sample['rotation'].split()[:2]])
    forward = np.array([np.cos(pitch)*np.cos(yaw), np.cos(pitch)*np.sin(yaw), np.sin(pitch)])
    right = np.array([-np.sin(yaw),np.cos(yaw),0])
    up = np.cross(forward,right)
    focal = 960/np.tan(np.radians(sample['fov']/2))
    names = list(groups)
    ends = np.cumsum([len(groups[k]) for k in names])
    result = {}
    for name,(x,y) in REFERENCE_PIXELS.items():
        ray = forward+right*(x+.5-960)/focal-up*(y+.5-540)/focal
        point,_,index,_ = scene.ray_cast(eye,Vector(ray))
        if point is None:
            result[name] = None
            continue
        group = int(np.searchsorted(ends,index,side='right'))
        result[name] = dict(part=names[group],triangle=int(index-(ends[group-1] if group else 0)),
                            shipCm=[round(v,2) for v in point])
    return result


def main():
    rows, meshes, pivots, _ = geometry()
    for old in ('K01Nozzle832','K01Cowl835','K01Service838'):
        load_overlay(meshes,pivots,TOOLS/old/'model')
    hull_key = 'part_02484'
    for key in FIXTURES:
        if key not in meshes:
            meshes.update(fbx.batch_models(LAB/'SourceData/FBX'/rows[key]['fbx'],{key}))
    sources = {k: triangles(v,pivots.get(k,rows.get(k,{}).get('origin',[0,0,0]))) for k,v in meshes.items()}
    before_hull = sources.pop(hull_key)
    surroundings = np.concatenate(list(sources.values()))
    old_scene = tree(np.concatenate([surroundings,before_hull]))
    before = tree(before_hull)
    native = json.loads((LAB/'Automation/Evidence/K01Service838/shipping/after/1080/captures.json').read_bytes())
    # These are the actual measured game camera locations, in ship coordinates.
    eyes = {a['file']:np.array([float(v.split('=')[1]) for v in a['camera'].split()])
            for a in native['samples'] if a['file'] in ('haven-glass.png','stern-whole.png')}
    boarding = next(a for a in native['samples'] if a['file']=='haven-glass.png')
    landmarks = {'MAIN838': reference_hits(old_scene,{**sources,hull_key:before_hull},boarding)}
    spec = HERE/'model/manifest.json'
    after = None
    if spec.is_file():
        latest = load_overlay(meshes,pivots,HERE/'model')
        final_mesh = triangles(meshes[hull_key], pivots[hull_key])
        after = tree(final_mesh)
        complete = tree(np.concatenate([surroundings,final_mesh]))
        landmarks['candidate'] = reference_hits(complete,{**sources,hull_key:final_mesh},boarding)
        sys.path.insert(0,str(HERE))
        from visibility import projected_groups
        spans = json.loads((HERE/'model/geometry.json').read_bytes())['features']
        projected_groups(complete,len(surroundings),spans,boarding,latest[hull_key]['sha256'])
    result = {'underDesignPhotoLandmarks':landmarks}
    for key,name in FIXTURES.items():
        tris = sources[key]
        fixture = tree(tris)
        targets = tris.mean(1)
        info = dict(triangles=len(tris),boundsCm=[tris.min((0,1)).round(2).tolist(),tris.max((0,1)).round(2).tolist()],
                    originalFixtureFacesTouchingHull=sorted({i for i,_ in fixture.overlap(before)}), views={})
        if after is not None:
            new_touch = sorted({i for i,_ in fixture.overlap(after)})
            info['newFixtureFacesTouchingHull'] = sorted(set(new_touch)-set(info['originalFixtureFacesTouchingHull']))
        for fname,eye in eyes.items():
            baseline = in_view(targets,eye,old_scene)
            view = dict(baselineVisibleCentroids=len(baseline))
            if after is not None:
                visible = in_view(targets[baseline],eye,after)
                view['newlyHiddenCentroids'] = sorted(set(baseline)-{baseline[i] for i in visible})
            info['views'][fname] = view
        result[name] = info
    if after is not None:
        result['candidateFBX'] = latest[hull_key]['sha256']
        out = LAB/'Automation/Evidence/K01Roof839/review'
        out.mkdir(parents=True,exist_ok=True)
        (out/'fixture-clearance.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
