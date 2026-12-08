"""Fit the frozen robot action to the actual bench. Run with budgeted background Blender."""
import gzip
import hashlib
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parents[2]
d = root / 'Automation/Evidence/RobotBench325'
package = root.parent / 'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1'


def read(path):
    return json.loads(path.read_text('utf-8-sig'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(polys):
    vertices = [tuple(v) for face in polys for v in face]
    return BVHTree.FromPolygons(vertices, [(i,i+1,i+2) for i in range(0,len(vertices),3)], all_triangles=True)


with gzip.open(d/'station-triangles.json.gz','rt') as source:
    pieces = json.load(source)
faces, labels = [], []
for piece in pieces:
    faces.extend(piece['triangles'])
    labels.extend([piece['label']] * len(piece['triangles']))
scene = tree(faces)


def ray(start, direction):
    point, normal, face, _ = scene.ray_cast(Vector(start), Vector(direction), 500)
    assert point is not None, start
    if normal.dot(Vector(direction)) > 0:
        normal = -normal
    return np.array(point), np.array(normal), labels[face]


def axes(yaw_degrees):
    a = math.radians(yaw_degrees)
    forward = np.array([math.cos(a), math.sin(a), 0])
    right = np.array([-math.sin(a), math.cos(a), 0])
    return np.array([forward,-right,[0,0,1]]).T  # Blender +Y = port


def footprint(base, rotation):
    heights = []
    for x in (-13,13):
        for y in (-13,13):
            wheel = base + rotation @ [x,y,0]
            ground, _, _ = ray([*wheel[:2],24], [0,0,-1])
            heights.append(float(ground[2]))
    return heights


# Same physical module at both resolutions, not the HUD/widget plane.
receipt_root = root/'Automation/Evidence/Robot324-r3/normal'
stops = []
for height in (720,1080):
    receipt = read(receipt_root/f'patch{height}.json')
    assert receipt['passed'] and not receipt['personalSaveAccessed']
    frame = next(s for s in read(Path(receipt['output'])/'phase-80.json')['presentationMetrics']['samples'] if s['frame']=='station')
    assert frame['robotVisible'] and frame['fold']==0
    stops.append([frame['workerX'],frame['workerY']])
assert np.linalg.norm(np.subtract(*stops)) < 0.1
display = next(t for t in read(root/'SourceData/runtime-cabin-bindings.json')['texts'] if t['key']=='terminal_engineering')
current = np.array([*stops[-1],0.])
delta = np.array(display['position'])-current
current_axes = axes(math.degrees(math.atan2(delta[1],delta[0])))
current[2] = max(footprint(current,current_axes)) + .08
target, normal, label = ray([-839.5,135,125],[0,1,0])
assert label.startswith('part_01608') and normal[1]<-.95 and abs(normal[2])<.001
yaw = math.degrees(math.atan2(-normal[1],-normal[0]))
rotation = axes(yaw)
nominal = read(package/'reports/parts.json')['A']['panelDemoXZ']
base = target - rotation @ [nominal[0]+.20,-21.2,0]
heights = footprint(base,rotation)
assert max(heights)-min(heights)<.1, heights
base[2] = max(heights)+.08
target, normal, label = ray([target[0],135,base[2]+nominal[1]],[0,1,0])
assert label.startswith('part_01608')
source_file = package/'source/Robot_P1_source.blend'
assert Path(bpy.data.filepath).resolve()==source_file.resolve()
arm = bpy.data.objects['Armature']
action = bpy.data.actions['A_work']
arm.animation_data.action = action
if action.slots:
    arm.animation_data.action_slot = action.slots[0]
start,end = map(round,action.frame_range)
assert end-start+1==211
bind_inverse = arm.data.bones['arm_tool'].matrix_local.inverted()
mesh_faces = []
for lod in range(3):
    obj = bpy.data.objects[f'SK_RobotA_LOD{lod}']
    obj.hide_viewport = False
    obj.data.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in obj.data.loop_triangles]
    mesh_faces.append((obj,tris))

touch_gaps, live_gaps, work_tips = [], [], []
overlap = [dict() for _ in mesh_faces]
for frame in range(start,end+1):
    bpy.context.scene.frame_set(frame)
    tool = arm.pose.bones['arm_tool'].matrix @ bind_inverse
    local_tip = np.array(tool @ Vector((2,-21.2,115)))
    tip = base + rotation @ local_tip
    live_tip = current + current_axes @ local_tip
    touch_gaps.append(float(np.linalg.norm(tip-target)))
    live_gaps.append(float(np.linalg.norm(live_tip-target)))
    work_tips.append(tip.tolist())
    graph = bpy.context.evaluated_depsgraph_get()
    for lod,(obj,tris) in enumerate(mesh_faces):
        posed = obj.evaluated_get(graph)
        coords = np.empty(len(posed.data.vertices)*3,dtype=np.float32)
        posed.data.vertices.foreach_get('co',coords)
        coords = coords.reshape(-1,3) @ rotation.T + base
        robot = BVHTree.FromPolygons(coords.tolist(),tris,all_triangles=True)
        for _,i in robot.overlap(scene):
            overlap[lod].setdefault(labels[i],frame)

best = int(np.argmin(touch_gaps))
screen_distance = np.linalg.norm(current[:2]-np.array(display['position'][:2]))
report = dict(task='MAIN325', units='Unreal centimetres, XYZ; yaw degrees', mapComponents=len(pieces),
              nativeTriangles=len(faces), mapGeometrySHA=digest(d/'station-triangles.json.gz'),
              sourceSHA=digest(source_file), stage324StopsXY=stops, screen=display['position'],
              screenHorizontalCm=screen_distance, currentMinDistanceToContactCm=min(live_gaps),
              part=label, surfacePoint=target.tolist(), outwardNormal=normal.tolist(), benchRoot=base.tolist(),
              yaw=yaw, wheelGroundZ=heights, shiftXY=(base-current)[:2].tolist(), frameCount=len(touch_gaps),
              lodTriangles=[len(t) for _,t in mesh_faces], overlapsByLod=overlap,
              closestDistanceCm=touch_gaps[best], closestFrame=start+best, closestPoint=work_tips[best],
              finalTipReturnCm=float(np.linalg.norm(np.subtract(work_tips[-1],work_tips[0]))),
              visualRuntimeInstalled=False, nativeMapSections=True, authorActionInBlender=True)
(d/'station-fit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('MAIN325 fit', json.dumps(report,ensure_ascii=True))
assert not any(overlap),overlap
assert min(live_gaps)>10 and touch_gaps[best]<.5 and report['finalTipReturnCm']<.01
