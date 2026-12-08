"""One folded rub panel, below the handrail on the cargo-facing side of the service wall."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy

lab=Path(__file__).resolve().parents[2]
evidence=lab/'Automation/Evidence'
baseline=evidence/'ServiceGrip'
full_width='--full-width' in sys.argv
low=full_width or '--low-panel' in sys.argv
out=evidence/('ServiceGuardPanelFull' if full_width else 'ServiceGuardPanelLow' if low else 'ServiceGuardPanel')
out.mkdir(exist_ok=True)
design=json.loads((baseline/'design.json').read_bytes())
bpy.ops.wm.open_mainfile(filepath=str(baseline/'K01_ServiceGrip.blend'))
jamb=bpy.data.objects['Original jamb']
wall=design['wallX']
origin=design['originCm']
materials=[bpy.data.materials[n] for n in ['mat_0034','mat_0080','mat_0032']]

def component(name, vertices, faces, slots):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([((wall+x-origin[0])/100,-(y-origin[1])/100,(z-origin[2])/100)
                      for x,y,z in vertices],[],faces)
    mesh.update()
    for mat in materials:
        mesh.materials.append(mat)
    for polygon,slot in zip(mesh.polygons,slots,strict=True):
        polygon.material_index=slot
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    uv=mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(v.y+v.x,v.z)
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def folded(name,rings,band_slots,cap):
    n=len(rings[0])
    faces=[tuple(range(n))]
    slots=[band_slots[0]]
    for j,slot in enumerate(band_slots):
        for i in range(n):
            a=j*n+i
            b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
            slots.append(slot)
    faces.append(tuple(range((len(rings)-1)*n,len(rings)*n)))
    slots.append(cap)
    return component(name,sum(rings,[]),faces,slots)

def perimeter(x,y0,y1,z0,z1,corner):
    # Asymmetric door-side corner keeps the bent return visible against the jamb.
    return [(x,y,z) for y,z in [(y0,z0+corner),(y0+corner,z0),(y1-2,z0),
        (y1,z0+2),(y1,z1-2),(y1-2,z1),(y0+corner,z1),(y0,z1-corner)]]

# Preserve the earlier tall panel as a reproducible study.
panel_start,panel_end=104,281
if full_width:
    parts={p['id']:p for p in json.loads((lab/'SourceData/import-manifest.json').read_bytes())['parts']}
    # A 2.5 mm fitting gap at the jamb and at the outside edge of the wall skin.
    panel_start=round(parts['part_01067']['boundsMax'][1],3)+.25
    panel_end=round(parts['part_01064']['boundsMax'][1],3)-.25
if low:
    folded('Low wall strike plate',[
        perimeter(-.15,panel_start,panel_end,.2,48,2.0),
        perimeter(.65,panel_start,panel_end,.2,48,2.0),
        perimeter(1.35,panel_start+.7,panel_end-.7,.9,47.3,1.7)], [0,1],1)
else:
    folded('Carrier gasket',[perimeter(-.25,104,281,2.1,82.4,8),
                             perimeter(1.25,104,281,2.1,82.4,8)],[0],0)
    folded('Pressed replaceable rub sheet',[
        perimeter(.95,104.7,280.5,2.7,82.0,8.1),
        perimeter(2.55,104.7,280.5,2.7,82.0,8.1),
        perimeter(5.25,108,278.7,5.2,78.2,7.2),
        perimeter(5.45,108.5,278.3,5.6,77.8,7.0)], [0,1,2],1)

    # A separate retaining toe channel seats the sheet at deck level.
    folded('Toe retainer',[perimeter(.1,108.5,278.1,.1,5.5,1.4),
                            perimeter(5.5,108.5,278.1,.1,5.5,1.4),
                            perimeter(5.95,109.3,277.3,.5,4.9,1.2)],[0,2],0)

def fastener(y,z):
    # A shallow rolled seat with six tool flats and a steel bottom.
    sections=[]
    for x,r in [(5.42,1.45),(5.64,1.24),(5.64,.63),(5.48,.53)]:
        if low:
            x=1.35+(x-5.42)*.65
            r*=.72
        sections.append([(x,y+r*math.cos(i*math.tau/6),z+r*math.sin(i*math.tau/6)) for i in range(6)])
    folded('Flush captive hex',sections,[1,2,0],0)
for y in (panel_start+10.8,panel_end-10):
    for z in ((7,40) if low else (13,70)):
        fastener(y,z)

bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'K01_ServiceGuardPanel.blend'))
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=jamb
bpy.ops.object.join()
jamb.name='batch_005_part_01067'
jamb.data.calc_loop_triangles()
tris=len(jamb.data.loop_triangles)
bpy.ops.export_scene.fbx(filepath=str(out/(jamb.name+'.fbx')),use_selection=True,object_types={'MESH'},
    axis_forward='-Y',axis_up='Z',apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',
    mesh_smooth_type='OFF',bake_anim=False)
design.update(triangles=tris,addedPanelTriangles=tris-design['triangles'],panelY=[panel_start,panel_end],topCm=48 if low else 82.4,
    toeCm=.2 if low else .1,maxProjectionCm=1.493 if low else 5.95,lowerGripShoeBottomCm=88.2,sourceBlendSha256=hashlib.sha256((baseline/'K01_ServiceGrip.blend').read_bytes()).hexdigest())
(out/'design.json').write_text(json.dumps(design,indent=2))
