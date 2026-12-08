"""E2 service bulkhead. Dimensions in ship cm, local mesh in Blender metres."""
import json
import math
import sys
from pathlib import Path

import bpy

lab = Path(__file__).resolve().parents[2]
evidence = lab / 'Automation/Evidence'
shoulder = '--shoulder' in sys.argv
level_header = shoulder or '--level-header' in sys.argv
out = evidence / ('ServiceShoulder732' if shoulder else 'ServiceHeader731' if level_header else 'ServiceEntryE2')
out.mkdir(exist_ok=True)
source = evidence / 'ServiceGuardPanelFour'
design = json.loads((source / 'design.json').read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(evidence/'ServiceGrip/K01_ServiceGrip.blend'))
jamb = bpy.data.objects['Original jamb']
ox, oy, oz = design['originCm']
slots = ['mat_0034', 'mat_0080', 'mat_0032']
meshes = []

def skin(name, face, verts, faces, indices):
    # u along the bulkhead, h above deck, d towards the observer on this side.
    normal = 1 if face == 'cargo' else -1
    pts = [((-730 + normal*(12.85+d)-ox)/100, (oy-u)/100, (h-oz)/100)
           for u,h,d in verts]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(pts, [], faces)
    for slot in slots:
        mesh.materials.append(bpy.data.materials[slot])
    for poly,slot in zip(mesh.polygons, indices, strict=True):
        poly.material_index = slot
        if poly.normal.x*normal < 0:
            poly.flip()
    uv = mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (v.y,v.z)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    meshes.append(obj)

def wall_leaf(face,side,span,lower,left=91.85):
    bot,top = (.22,47.87) if lower else (48.14,270)
    right = span
    if not lower:
        skin('Wall field '+face,face,[(side*u,h,0) for u,h in
            [(left,bot),(right,bot),(right,top),(left,top)]],[(0,1,2,3)],[0])
        return
    # Two recessed hex sockets. The perimeter and screw centres are at the
    # same depth as the upper wall. Only the tool recess is sunk into the sheet.
    columns=[left,left+6,right-6,right]
    levels=[bot,6.3,41.6,top]
    vs=[]; fs=[]; ids=[]
    def polygon(points,slot):
        start=len(vs)
        vs.extend((side*u,h,d) for u,h,d in points)
        fs.append(tuple(range(start,len(vs))))
        ids.append(slot)
    for i,(a,b) in enumerate(zip(columns,columns[1:])):
        for j,(c,d) in enumerate(zip(levels,levels[1:])):
            border=[(a,c,0),((a+b)/2,c,0),(b,c,0),(b,d,0),((a+b)/2,d,0),(a,d,0)]
            if (i,j) not in ((0,2),(2,0)):
                polygon(border,0)
                continue
            u,h=(a+b)/2,(c+d)/2
            old=border
            for radius,depth,mat in [(1.18,0,0),(1.04,-.09,1),(.54,-.09,1),(.43,-.26,1)]:
                ring=[(u+radius*math.cos(math.radians(angle)),
                       h+radius*math.sin(math.radians(angle)),depth)
                      for angle in (-150,-90,-30,30,90,150)]
                for k in range(6):
                    n=(k+1)%6
                    polygon([old[k],old[n],ring[n],ring[k]],mat)
                old=ring
            polygon(old,0)
    skin('Kick sheet '+face,face,vs,fs,ids)

def surround(face):
    # A continuous thin U, square against the old clear opening and softly
    # rounded on the outside. Neither the width nor depth flares at the foot.
    sections=[(89.02,250.02,.02,-.27),(89.26,250.26,.26,.03),
              (90.15,251.15,1.15,.03),(90.45,251.45,1.45,-.07),
              (91.70,252.70,2.70,-.07)]
    contour=[]
    for u,h,r,d in sections:
        half=[(u,.22,d)]
        for step in range(9):
            angle=step*math.pi/16
            half.append((u-r+r*math.cos(angle),h-r+r*math.sin(angle),d))
        contour.append(half+[(-x,z,v) for x,z,v in reversed(half)])
    n=len(contour[0])
    faces=[(i*n+k,i*n+k+1,(i+1)*n+k+1,(i+1)*n+k)
           for i in range(len(contour)-1) for k in range(n-1)]
    skin('Folded U '+face,face,sum(contour,[]),faces,
         [mat for mat in (1,1,0,0) for _ in range(n-1)])
    # Continuous wall between the return and the room identification plate.
    rim=contour[-1][1:-1]
    verts=[(u,z,0) for u,z,_ in rim]+[(u,270,0) for u,_,_ in rim]
    k=len(rim)
    # The central horizontal section and eight segments of each quarter arc.
    skin('Wall above return '+face,face,verts,
         [(i,i+1,k+i+1,k+i) for i in range(k-1)], [0]*(k-1))
    left,right=-92.5,92.5
    if level_header:
        # The original lintel reaches 280 cm. Carry its top edge through to
        # both wall ends, leaving the room placard on its existing backing.
        left,right=sorted(p['yCm'][1] for p in design['panelSpans'] if p['face']==face)
    skin('Header crown '+face,face,[(u,h,0) for u,h in
         [(left,270),(right,270),(right,280),(left,280)]],[(0,1,2,3)],[0])

for obj in tuple(bpy.context.scene.objects):
    if obj!=jamb:
        obj.location.x+=.0385  # seat the existing grip on the new wall
if shoulder:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import shoulder_frame as folded
    folded.seat_backing(jamb,oy)
for face in ('cargo','service'):
    if shoulder and face=='cargo':
        folded.make_front(skin,wall_leaf,design)
        continue
    surround(face)
    for span in [p for p in design['panelSpans'] if p['face']==face]:
        for lower in (True,False):
            wall_leaf(face,span['side'],abs(span['yCm'][1]),lower)

# The narrow shadow line exposes the original bulkhead behind it.
design.update(prototype='E2', skinOffsetFromOriginalWallCm=3.85,
              lowerToUpperStepCm=0, socketDepthCm=.26, seamCm=.27,
              openingCm=[178,250], facePlanesCm=[-717.15,-742.85],
              cornerInspectPoints=[[-717.15,91.85,47.87],[-717.15,-91.85,48.14],
                                   [-742.85,91.85,47.87],[-742.85,-91.85,48.14]])
bpy.context.preferences.filepaths.save_version=0
if level_header:
    design['headerTopCm']=280
    for p in design['panelSpans']:
        x=design['facePlanesCm'][0 if p['face']=='cargo' else 1]
        design['cornerInspectPoints'].append([x,p['yCm'][1],280])
if shoulder:
    design['prototype']='B'
    design['cornerInspectPoints']=[v for v in design['cornerInspectPoints'] if v[0] < -730]
    design['cornerInspectPoints'] += folded.witnesses(design)
bpy.ops.wm.save_as_mainfile(filepath=str(out/('K01_ServiceShoulder_B.blend' if shoulder else 'K01_E2.blend')))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=jamb
bpy.ops.object.join()
jamb.name='batch_005_part_01067'
jamb.data.calc_loop_triangles()
design['triangles']=len(jamb.data.loop_triangles)
bpy.ops.export_scene.fbx(filepath=str(out/(jamb.name+'.fbx')), use_selection=True,
    object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)
(out/'design.json').write_text(json.dumps(design,indent=2),encoding='utf8')
if shoulder:
    folded.export_backings(out,jamb.name,design)
