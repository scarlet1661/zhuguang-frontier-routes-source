"""C: a wall-fixed bedside pocket, secured journal, wet-side return and doorway kick plate."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo


BASE = geo.STUDY / "living-service-wall-b/a1-flush-panels"
OUT = geo.STUDY / "galley-berth-pocket-c/model"
HOST = "part_00199"
LINER, SHELL, METAL = "mat_0132", "mat_0020", "mat_0002"
CLOTH, PAGES, RUBBER = "mat_0035", "mat_0128", "mat_0000"


def rounded_xy(part, bounds, r, levels, material):
    x0, x1, y0, y1 = bounds
    profiles = []
    for height, inset in levels:
        outline = geo.ring(x0+inset, x1-inset, y0+inset, y1-inset, r-inset, 5)
        profiles.append([(x,y,height) for x,y in outline])
    part.loft(profiles, material, closed=False, caps=True)


def pocket():
    part = geo.Part("C-Pocket")
    # A pressed steel tub in front of the fixed kick panel. The floor slopes up
    # into a low retention lip; the ceiling and both jambs turn into the liner.
    # Widen toward the mouth so the wall and the book remain legible off-axis.
    front, back = -276.2, -307.65
    sections = [
        (24.3,87.2,46.2,77.1,2.7,back),
        (23.8,87.7,45.7,77.6,3.2,back+.42),
        (23.3,88.2,45.5,78.0,3.5,front-.8),
        (23.42,88.08,45.66,77.86,3.34,front-.31),
        (23.77,87.73,46.02,77.50,3.00,front),
        (25.68,85.82,49.52,75.60,1.78,front),
        (25.90,85.60,49.65,75.39,1.70,front-.20),
        (26.20,85.30,49.54,75.04,1.65,front-.61),
        (26.32,85.18,48.72,74.93,1.56,front-1.16),
        (26.54,84.96,48.30,74.71,1.49,front-1.60),
        (29.14,82.36,48.30,71.90,2.08,back+4.1),
        (29.80,81.70,48.49,71.40,1.78,back+2.4),
        (30.72,80.78,49.23,70.66,1.48,back+1.73)]
    loops = [part.loop(geo.plane(geo.ring(*s[:5],n=9),s[5])) for s in sections]
    part.face(loops[0][::-1],SHELL)
    mats = [SHELL,SHELL,SHELL,SHELL,LINER,LINER,LINER,LINER,LINER,LINER,LINER,LINER]
    for a,b,mat in zip(loops,loops[1:],mats):
        for i in range(len(a)):
            j = (i+1) % len(a)
            part.face((a[i],a[j],b[j],b[i]),mat)
    part.face(loops[-1],LINER)
    # Four rear lugs reach the existing formed wall in the upper and lower zones.
    for x in (33.5,64.0):
        for z, landing in ((52.,-308.57),(72.,-308.29)):
            part.box(x,x+3.2,landing,back+.12,z,z+2.45,SHELL)
    return part


def journal():
    part = geo.Part("C-Book")
    # Bound log laid on its back. Rounded board overhang, exposed page block,
    # convex spine and small olive retention band on the wall side.
    x0,x1,y0,y1 = 42.0,75.8,-298.72,-278.35
    z = 48.32
    for h in (z,z+2.07):
        rounded_xy(part,(x0,x1,y0,y1),1.02,
                   [(h,.16),(h+.11,0.),(h+.38,0.),(h+.48,.14)],CLOTH)
    for h0,h1,edge in ((.46,1.00,0.),(.99,1.57,.06),(1.56,2.09,0.)):
        rounded_xy(part,(x0+.48,x1-.45,y0+.32,y1-.63-edge),.61,
                   [(z+h0,.075),(z+h0+.07,0.),(z+h1-.07,0.),(z+h1,.075)],PAGES)
    spine = [(y0+.84,z+.05),(y0+.08,z+.06),(y0-.26,z+.30),(y0-.37,z+.64),
             (y0-.39,z+1.70),(y0-.27,z+2.13),(y0+.07,z+2.46),(y0+.84,z+2.49),
             (y0+.84,z+2.12),(y0+.12,z+1.96),(y0+.10,z+.59),(y0+.84,z+.43)]
    part.loft([[(x,y,h) for y,h in spine] for x in (x0+.8,x1-.8)],CLOTH,False,True)
    # Anchored to the tray on either edge of the cover. One slim textile loop
    # retains it without obscuring the pages or blocking the forward lip.
    strip = [(x0-1,z-.05),(x0+.02,z+1.34),(x0+.78,z+2.71),
             (x1-.79,z+2.71),(x1-.03,z+1.35),(x1+1,z-.05),
             (x1+.62,z-.05),(x1-.27,z+1.24),(x1-.94,z+2.55),
             (x0+.96,z+2.55),(x0+.25,z+1.27),(x0-.60,z-.05)]
    part.loft([[(x,y,h) for x,h in strip] for y in (y0+3.5,y0+4.87)],RUBBER,False,True)
    return part


def splash():
    part = geo.Part("C-Splash")
    # Installed counter at x=-151.72, port bulkhead at x=-190.8. The bridge
    # fills only the rear of the gap. Its forward edge folds down and under.
    side = [(-305.8,107.79),(-243.15,107.79),(-242.55,107.62),
            (-242.30,107.27),(-242.30,106.00),(-242.7,105.73),
            (-243.70,105.73),(-243.7,106.14),(-242.90,106.14),
            (-242.90,107.03),(-243.24,107.20),(-305.8,107.20)]
    part.loft([[(x,y,z) for y,z in side] for x in (-190.74,-151.78)],METAL,False,True)
    # Short tapered upstand. The section has a hemmed crown and a folded
    # bottom flange rather than an infinitely thin triangle.
    def cross_section(y,high):
        return [(-190.73,y,107.80),(-190.73,y,high-.28),(-190.64,y,high),
                (-190.35,y,high+.10),(-190.12,y,high-.03),(-190.03,y,high-.36),
                (-190.03,y,108.53),(-189.84,y,108.25),(-189.53,y,108.16),
                (-187.87,y,108.16),(-187.87,y,107.81)]
    part.loft([cross_section(y,h) for y,h in ((-305.77,130.7),(-303,130.7),
              (-300,130.32),(-248.4,111.72),(-244.1,110.15),(-243.38,109.67))],
              METAL,False,True)
    # Formed reinforcement clips under the return meet the cabinet carrier.
    for y in (-300.8,-248.0):
        xz=[(-190.75,107.18),(-151.80,107.18),(-151.80,105.89),
            (-186.85,100.26),(-190.75,100.26)]
        part.loft([[(x,t,h) for x,h in xz] for t in (y,y+.57)],SHELL,False,True)
    return part


def foot():
    part = geo.Part("C-Foot")
    # Fixed cockpit pocket has its wall plane at x=406.5; use the flat face
    # between the wall joint at y=-200 and the moving door farther inboard.
    xz=[]
    for x,inset in ((406.53,.29),(406.40,.08),(405.93,0.),
                    (405.52,0.),(405.28,.15),(405.21,.30)):
        yz=geo.ring(-198.1+inset,-161.45-inset,3.15+inset,24.50-inset,1.22-inset,5)
        xz.append([(x,y,z) for y,z in yz])
    part.loft(xz,SHELL,False,True)
    # Only two shallow torx heads, with a recessed six-lobed tool well.
    for y,z in ((-194.8,6.75),(-164.7,20.85)):
        n=36
        rim=[]
        for x,r,amplitude in ((405.25,.48,0),(405.12,.53,0),(405.06,.43,0),
                               (405.06,.21,.05),(405.16,.19,.04)):
            ring=[]
            for i in range(n):
                a=i*math.tau/n
                rr=r+amplitude*math.cos(6*a)
                ring.append((x,y+rr*math.cos(a),z+rr*math.sin(a)))
            rim.append(part.loop(ring))
        part.face(rim[0][::-1],METAL)
        for a,b in zip(rim,rim[1:]):
            for i in range(n):
                j=(i+1)%n
                part.face((a[i],a[j],b[j],b[i]),METAL)
        part.face(rim[-1],RUBBER)
    return part


def emit(part):
    # Reuse the K-01 world-space builder and metric UV convention. The mesh
    # gets its own artist-facing name; the stock host supplies no default slots.
    geo.rows[part.name] = {"slots":[]}
    return part.object()


def build(factories=None, fit=None):
    OUT.mkdir(exist_ok=True,parents=True)
    scene=BASE/"K01-Living-Service-Wall-A1.blend"
    baseline=json.loads((BASE/"geometry.json").read_bytes())
    assert geo.digest(scene)==baseline["blendSha256"]
    bpy.ops.wm.open_mainfile(filepath=str(scene))
    bpy.context.preferences.filepaths.save_version=0
    source=bpy.data.objects[HOST]
    for other in list(bpy.context.scene.objects):
        if other!=source:
            bpy.data.objects.remove(other,do_unlink=True)
    baseline_row=baseline["assets"][HOST]
    source.data.calc_loop_triangles()
    assert len(source.data.loop_triangles)==baseline_row["triangles"]
    components = [emit(f()) for f in (factories or (pocket,journal,splash,foot))]
    groups={}
    for obj in components:
        verts,tri=geo.geometry(obj)
        groups[obj.name] = dict(boundsShipCm=[verts.min(0).round(4).tolist(),verts.max(0).round(4).tolist()],
                                triangles=len(tri))
    # The two moving fronts are on the aisle side. The pocket stays inside
    # the space between fixed carcasses and behind either door face.
    assert groups["C-Pocket"]["boundsShipCm"][0][0]>22.5
    assert groups["C-Pocket"]["boundsShipCm"][1][0]<90
    assert groups["C-Pocket"]["boundsShipCm"][1][1] < -274
    editable=OUT/"K01-Galley-Berth-Pocket-C.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(editable))
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [source,*components]:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=source
    bpy.ops.object.join()
    assert len(bpy.context.scene.objects)==1
    assert len(source.data.uv_layers)==2,[uv.name for uv in source.data.uv_layers]
    geo.OUT=OUT
    records=geo.export([source])
    candidate=records[HOST]
    candidate["sourceTriangles"]=baseline_row["triangles"]
    candidate["sourceSlots"]=baseline_row["slots"]
    candidate["sha256"]=geo.digest(OUT/"fbx"/(Path(candidate["asset"]).name+".fbx"))
    assert candidate["triangles"] == baseline_row["triangles"]+sum(group["triangles"] for group in groups.values())
    summary=dict(design="C - galley berth pocket",baselineAsset=baseline_row,
                 blendSha256=geo.digest(editable),assets=records,components=groups,
                 installed=False,addedLights=0,editableCoordinates="Blender x,-y,z in ship cm")
    if fit is not None:
        summary["assemblyFit"]=fit
    (OUT/"geometry.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
    print(HOST,candidate["triangles"],candidate["slots"],flush=True)


if __name__=="__main__":
    build()
