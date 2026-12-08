"""Author the B duty tablet in ship centimetres, on the eight clipboard asset pivots."""
from collections import Counter
from math import cos, sin, radians, tau
from pathlib import Path
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo


OUT = geo.LAB / "Automation/Evidence/K01DutyTablet822/model"
SCENE = OUT / "K01-Duty-Tablet-B.blend"
PACKAGE = "/Game/Wayfarer/K01DutyTablet/"
TOP = 86.75
CX, CY = 238., 239.
ANGLE = radians(20.)
C, S = cos(ANGLE), sin(ANGLE)
CZ = TOP + 1.77 + 11.9*S
DISPLAY = (36., 20.25)
COAT, SOFT, EDGE, AMBER, BRASS, SCREEN = (
    "TabletGraphite", "TabletGrip", "TabletEdge", "TabletAmber", "TabletBrass", "DutyScreen")
SURFACES = {
    COAT: ((.054,.061,.065),.52,.39), SOFT: ((.047,.069,.048),.04,.71),
    EDGE: ((.25,.263,.255),.83,.35), AMBER: ((.72,.291,.055),.17,.42),
    BRASS: ((.54,.32,.098),.76,.32), SCREEN: ((.025,.042,.05),.04,.36)}
ROLES = {
    193: ("Graphite enclosure and display gasket", COAT), 194: ("Display", SCREEN),
    1365: ("Left elastomer end cap", SOFT), 1366: ("Right elastomer end cap", SOFT),
    1367: ("Dock with pitched bearing pads", COAT), 1368: ("Front retention stops", COAT),
    1369: ("Three charging contacts", BRASS), 1370: ("Amber side release", AMBER)}


def tilted(u, v, n):
    # U is screen-right for a seated observer. V runs away from the front stop.
    return (CX-u, CY+v*C-n*S, CZ+v*S+n*C)


def table(u, v, h):
    return (CX-u, CY+v, TOP+h)


class Form(geo.Part):
    def __init__(self, number):
        super().__init__(f"part_{number:05}")
        self.number = number
        self.original = geo.rows[self.name]["slots"][0]
        self.native = {ROLES[number][1]: self.original}

    def slot(self, surface):
        return self.native.setdefault(surface, "Duty" + surface.removeprefix("Tablet"))

    def profile(self, rings, surface, caps=True, bands=None):
        self.loft(rings, self.slot(surface), closed=False, caps=caps,
                  materials=[self.slot(s) for s in bands] if bands else None)


def rectangle(width, height, radius, n, *, center=(0.,0.), frame=tilted):
    u, v = center
    return [frame(x,y,n) for x,y in geo.ring(u-width/2,u+width/2,v-height/2,v+height/2,radius,7)]


def hull():
    part = Form(193)
    # One formed housing with a returned gasket. The display closes the opening.
    sections = [
        (38.73,22.17,1.72,-.77), (39.43,22.89,1.92,-.70),
        (39.88,23.35,2.01,-.48), (40.00,23.50,2.05,-.31),
        (40.00,23.50,2.05,.18), (39.96,23.46,2.03,.33),
        (39.83,23.33,1.98,.44), (39.80,23.30,1.97,.49),
        (39.88,23.38,2.00,.55), (39.82,23.32,1.97,.66),
        (39.48,22.98,1.83,.79), (37.33,21.56,1.00,.79),
        (36.85,21.10,.79,.77), (36.23,20.48,.55,.77),
        (35.96,20.21,.445,.68), (35.96,20.21,.445,.60)]
    bands = [COAT,COAT,COAT,COAT,COAT,COAT,COAT,COAT,EDGE,EDGE,
             COAT,COAT,COAT,COAT,COAT]
    rings = [part.loop(rectangle(*row)) for row in sections]
    part.face(rings[0][::-1], part.slot(COAT))
    for a,b,surface in zip(rings[:-1],rings[1:],bands,strict=True):
        for i in range(len(a)):
            j = (i+1) % len(a)
            part.face((a[i],a[j],b[j],b[i]), part.slot(surface))
    part.face(rings[-1], part.slot(COAT))
    return part


def screen():
    part = Form(194)
    # The rounded glass overshoots the opening by .02 cm and sits under its narrow return.
    part.profile([rectangle(*DISPLAY,.46,n) for n in (.625,.70)], SCREEN)
    return part


def cap_section(sign, width, height, radius, level):
    # Cut the inner edge back along the sides, while retaining the corner ears.
    x1, high = width/2, height/2
    inner = x1-1.51
    ear = x1-3.15
    path = [(inner-.03,-high+1.95),(ear+.23,-high+1.12),(ear,-high+.53),
            (ear,-high+.16),(ear+.16,-high)]
    for start, z in ((-90,-high+radius),(0,high-radius)):
        for i in range(9):
            theta = radians(start + 90*i/8)
            path.append((x1-radius+radius*cos(theta),z+radius*sin(theta)))
    path += [(ear+.16,high),(ear,high-.16),(ear,high-.53),(ear+.23,high-1.12),
             (inner-.03,high-1.95),(inner+.12,high-2.5),(inner+.12,-high+2.5)]
    return [tilted(sign*x,v,level) for x,v in path]


def grip(number, sign):
    part = Form(number)
    profiles = [(39.98,23.39,2.05,-.68),(40.50,23.93,2.22,-.50),
                (40.78,24.12,2.30,-.25),(40.80,24.14,2.31,.38),
                (40.70,24.05,2.27,.62),(40.46,23.83,2.17,.78),
                (40.16,23.55,2.04,.865)]
    part.profile([cap_section(sign,*row) for row in profiles],SOFT)
    return part


def dock():
    part = Form(1367)
    for x in (-13.,13.):
        # The broad bottom pads land directly on the measured table top.
        part.profile([rectangle(w,h,r,z,center=(x,0),frame=table)
                      for w,h,r,z in ((4.26,18.6,.84,0),(4.65,19.0,.99,.15),
                                      (4.65,19.0,.99,.42))], SOFT)
    part.profile([rectangle(w,h,r,z,center=(0,-1.0),frame=table)
                  for w,h,r,z in ((38.04,22.02,1.35,.39),(38.44,22.42,1.46,.58),
                                  (38.44,22.42,1.46,.86),(38.10,22.08,1.34,1.0))], COAT)
    # Two open triangular webs support the rear of the tablet. The horizontal
    # through-openings stay visible from both ends of the cradle.
    outer = [(-8.9,1.),(9.1,1.),(9.5,1.4),(9.35,8.68),(8.75,8.83),
             (-8.2,2.65),(-8.9,2.15)]
    inner = [(-3.7,1.76),(7.75,1.76),(8.12,2.02),(8.13,6.92),
             (7.76,7.16),(-3.14,3.17),(-3.70,2.85)]
    for x in (-12.5,12.5):
        a,b,c,d = [part.loop([table(x+side,v,z) for v,z in path])
                   for side,path in ((-.52,outer),(.52,outer),(.52,inner),(-.52,inner))]
        for p,q in ((a,b),(b,c),(c,d),(d,a)):
            for i in range(len(p)):
                j=(i+1)%len(p)
                part.face((p[i],p[j],q[j],q[i]),part.slot(COAT))
        part.profile([rectangle(2.28,18.05,.40,n,center=(x,-.10)) for n in (-1.04,-.742)],SOFT)
    return part


def front_stops():
    part=Form(1368)
    # A return curls over the lower front edge, with a softer bearing strip inside.
    shape=[(-12.21,.65),(-10.75,.65),(-10.75,1.17),(-11.21,1.32),
           (-11.51,2.63),(-11.71,2.88),(-12.06,2.89),(-12.37,2.65),(-12.46,.96)]
    for u in (-15.20,15.20):
        for profile, mat, ends in ((shape,COAT,(-1.25,1.25)),
                ([(-11.72,2.74),(-11.43,2.72),(-11.13,2.02),(-11.34,1.89)],
                 SOFT,(-.97,.97))):
            part.profile([[table(u+delta,v,z) for v,z in profile] for delta in ends],mat)
    return part


def contacts():
    part = Form(1369)
    # A graphite insert shields the connectors in the front face. Its three exposed
    # domes face the aisle and can be seen between the two retention stops.
    def outward(u,h,d):
        return table(u,-12.20-d,h+1.43)
    part.profile([rectangle(w,h,r,d,frame=outward) for w,h,r,d in
                  ((3.34,1.40,.35,0.),(3.42,1.48,.40,.10),(3.18,1.27,.32,.19))],COAT)
    for x in (-.91,0.,.91):
        part.profile([[outward(x+radius*cos(tau*j/16),.02+radius*sin(tau*j/16),d)
                       for j in range(16)] for radius,d in ((.23,.17),(.22,.25),(.16,.29))],BRASS)
    return part


def release():
    part = Form(1370)
    # The rocker wraps the bevel so the amber thumb surface reads from above as well as the side.
    def key_frame(v,n,u):
        return tilted(u, v+.30, n+.025)
    part.profile([rectangle(w,h,r,u,frame=key_frame) for w,h,r,u in
                  ((4.58,1.20,.43,20.05),(4.58,1.20,.43,20.40),(4.38,1.10,.39,20.51))],COAT)
    # Sloping thumb face chamfered back toward the screen at its upper end.
    contour = geo.ring(-1.90,1.90,-.40,.63,.29,6)
    part.profile([[key_frame(v*scale,n*scale,offset - max(n,0)*.75)
                   for v,n in contour] for scale,offset in ((.93,20.32),(1.,20.58),(.92,20.77))],AMBER)
    return part


def source_labels():
    manifest=json.loads((geo.LAB/"SourceData/import-manifest.json").read_bytes())
    stock=[geo.rows[f"part_{n:05}"] for n in ROLES]
    return [r["id"] for r in manifest["labels"] if any(
        all(r["boundsMin"][i] <= part["boundsMax"][i] and
            r["boundsMax"][i] >= part["boundsMin"][i] for i in range(3))
        for part in stock)]


def make():
    OUT.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    forms = [hull(),screen(),grip(1365,-1),grip(1366,1),dock(),front_stops(),contacts(),release()]
    objects = []
    metadata = {}
    export_slots = {}
    for f in forms:
        obj=f.object()
        obj["role"]=ROLES[f.number][0]
        me=obj.data
        if f.number==194:
            # Blender UV0 has its origin at bottom-left. FBX/UE converts V to top-left.
            for i,loop in enumerate(me.loops):
                x,y,z=me.vertices[loop.vertex_index].co
                v=(-y-CY)*C+(z-CZ)*S
                me.uv_layers[0].data[i].uv=((CX-x)/DISPLAY[0]+.5,v/DISPLAY[1]+.5)
        for poly in me.polygons:
            poly.use_smooth=True
        me.set_sharp_from_angle(angle=radians(38.))
        me.update()
        me.calc_loop_triangles()
        counts=Counter(me.materials[t.material_index].name for t in me.loop_triangles)
        binds={slot: PACKAGE+"M_K01_"+surface for surface,slot in f.native.items()}
        assert set(counts)==set(binds)=={m.name for m in me.materials},obj.name
        export_slots[obj.name] = list(me.materials)
        for index,slot in enumerate(export_slots[obj.name]):
            surface=next(key for key,val in f.native.items() if val==slot.name)
            color,metal,rough=SURFACES[surface]
            mat=geo.material("M_K01_"+surface)
            me.materials[index]=mat
            mat.diffuse_color=(*color,1.)
            mat.use_nodes=True
            shader=mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value=(*color,1.)
            shader.inputs["Metallic"].default_value=metal
            shader.inputs["Roughness"].default_value=rough
        metadata[obj.name]={"role":ROLES[f.number][0],"bindings":binds,"sectionTrianglesBySlot":dict(counts)}
        objects.append(obj)
    pts=np.concatenate([geo.geometry(o)[0] for o in objects])
    lower,upper=pts.min(0),pts.max(0)
    assert abs(lower[2]-TOP)<.001 and lower[0]>211 and upper[0]<279
    aperture=objects[1].data
    face=max((poly for poly in aperture.polygons if len(poly.vertices)>4),key=lambda poly:poly.center.z)
    xyz=np.array([aperture.vertices[i].co[:] for i in face.vertices])*geo.MIRROR
    uv=np.array([aperture.uv_layers[0].data[i].uv[:] for i in face.loop_indices])
    assert np.allclose(uv.min(0),0,atol=.0002) and np.allclose(uv.max(0),1,atol=.0002)
    assert np.allclose(-np.diff(xyz[:,0])/DISPLAY[0],np.diff(uv[:,0]),atol=1e-5)
    # Editable geometry is absolute in cm. FBX output uses each original actor pivot.
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE))
    for obj in objects:
        for index,mat in enumerate(export_slots[obj.name]):
            obj.data.materials[index]=mat
    geo.OUT=OUT
    assets=geo.export(objects)
    for key,row in assets.items():
        row.update(metadata[key])
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    report={"assets":assets,"blendSha256":geo.digest(SCENE),"design":"B duty tablet and desk cradle",
            "surfaceDefinitions":SURFACES,"deskTopZCm":TOP,"screenTiltDeg":20.,"displayCm":DISPLAY,
            "screenCenterShipCm":tilted(0,0,.70),"screenOutNormalShip":[0,-S,C],
            "boundsShipCm":[lower.round(3).tolist(),upper.round(3).tolist()],
            "nearestMealTrayEdgeCm":round(float(lower[0]-211.),3),
            "sourcePartLabels":source_labels(),"installed":False}
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Duty tablet ready",[(key,row["triangles"]) for key,row in assets.items()],flush=True)


if __name__=="__main__":
    make()
