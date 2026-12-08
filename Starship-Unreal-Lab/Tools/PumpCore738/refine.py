"""Rework only the C-02 lifting bow and the identifiers cut into the original collar and saddle on the 737 mesh."""
import hashlib
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engraving import Collar, Shelf, cut


LAB = Path(__file__).resolve().parents[2]
OLD = LAB / 'Automation/Evidence/PumpCore737'
OUT = LAB / 'Automation/Evidence/PumpCore738r3'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(OLD / 'C02-service.blend'))
bpy.context.preferences.filepaths.save_version = 0
PALETTE = {m['id']:m for m in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['materials']}
font = bpy.data.fonts.load(str(LAB/'Content/Slate/Wayfarer298/BarlowSemiCondensed-SemiBold.ttf'), check_existing=True)
font.pack()
STEEL, YELLOW, RUBBER = 'mat_0252','mat_0254','mat_0000'
stats = {}


def cm(point):
    x,y,z = point
    return (x*.01, -y*.01, z*.01)


class Detail:
    def __init__(self, obj, core):
        self.obj = obj
        self.mesh = bmesh.new()
        self.mesh.from_mesh(obj.data)
        self.uv = self.mesh.loops.layers.uv.verify()
        pending = set(self.mesh.verts)
        remove = []
        while pending:
            first = pending.pop()
            island, work = [first], [first]
            while work:
                for edge in work.pop().link_edges:
                    for v in edge.verts:
                        if v in pending:
                            pending.remove(v)
                            island.append(v)
                            work.append(v)
            zs = [100*v.co.z for v in island]
            # All 737 characters were the only islands wholly on the old ink slot.
            faces = {f for v in island for f in v.link_faces}
            ink = faces and all(obj.data.materials[f.material_index].name=='mat_0004' for f in faces)
            old_bow = core and min(zs)>18.0
            old_plate = core and min(zs)>13.85 and max(zs)<16.5 and min(v.co.y for v in island)>.06
            saddle_sign = not core and min(zs)>5.75 and max(zs)>10.0
            if ink or old_bow or old_plate or saddle_sign:
                remove.extend(island)
        assert remove
        bmesh.ops.delete(self.mesh, geom=remove, context='VERTS')
        self.protected = list(self.mesh.faces)
        self.before = self.fingerprint()

    def fingerprint(self):
        # Area outside the selected islands keeps its positions, UVs, materials and winding.
        rows = sorted(tuple((tuple(l.vert.co),tuple(l[self.uv].uv),f.material_index)
                            for l in f.loops) for f in self.protected)
        return hashlib.sha256(repr(rows).encode()).hexdigest()

    def material(self, name):
        index = self.obj.data.materials.find(name)
        if index >= 0:
            return index
        mat = bpy.data.materials.get(name)
        if mat is None:
            s=PALETTE[name]
            mat=bpy.data.materials.new(name)
            mat.diffuse_color=tuple(s['color'][k] for k in 'rgba')
            mat.metallic=s['metallic']
            mat.roughness=s['roughness']
        self.obj.data.materials.append(mat)
        return len(self.obj.data.materials)-1

    def solid(self, rings, mat, smooth=False, pole=True):
        ids = self.material(mat)
        rings = [[self.mesh.verts.new(cm(p)) for p in ring] for ring in rings]
        pieces = []
        for a,b in zip(rings,rings[1:]):
            for i in range(len(a)):
                j=(i+1)%len(a)
                pieces.append(self.mesh.faces.new((a[i],a[j],b[j],b[i])))
                pieces[-1].smooth=smooth
        if pole:
            pieces.extend((self.mesh.faces.new(rings[0][::-1]),self.mesh.faces.new(rings[-1])))
        bmesh.ops.recalc_face_normals(self.mesh,faces=pieces)
        for f in pieces:
            f.material_index=ids
            self.project_uv(f)

    def project_uv(self,f):
        f.normal_update()
        direction=max(range(3),key=lambda i:abs(f.normal[i]))
        a,b=[i for i in range(3) if i!=direction]
        for l in f.loops:
            l[self.uv].uv=(l.vert.co[a],l.vert.co[b])

    def save(self,letters):
        assert self.before==self.fingerprint()
        self.mesh.to_mesh(self.obj.data)
        self.mesh.free()
        mesh=self.obj.data
        mesh.update()
        mesh.calc_loop_triangles()
        co=[(100*v.co.x,-100*v.co.y,100*v.co.z) for v in mesh.vertices]
        stats[self.obj.name]=dict(slots=[m.name for m in mesh.materials if any(p.material_index==mesh.materials.find(m.name) for p in mesh.polygons)],
            triangles=len(mesh.loop_triangles),bounds=[[fn(v[i] for v in co) for i in range(3)] for fn in (min,max)],
            preservedFaces=len(self.protected),preservedSHA256=self.before,engraving=letters)
        bpy.ops.object.select_all(action='DESELECT')
        self.obj.select_set(True)
        bpy.context.view_layer.objects.active=self.obj
        bpy.ops.export_scene.fbx(filepath=str(OUT/(self.obj.name+'.fbx')),use_selection=True,
            object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='FACE',bake_anim=False)


def handle(d):
    # The slightly angled span serves both the locker and the locked 30-degree pump pose.
    turn=math.radians(-17)
    def place(x,y,z):
        return (x*math.cos(turn)-y*math.sin(turn),x*math.sin(turn)+y*math.cos(turn),z)
    for s in (-1,1):
        shoe=[(-1.35,-1.48),(-.90,-1.95),(.91,-1.95),(1.34,-1.48),
              (1.34,1.48),(.91,1.95),(-.90,1.95),(-1.35,1.48)]
        d.solid([[place(s*6.15+k*x,k*y,z) for x,y in shoe] for z,k in
                 ((18.04,.95),(18.48,1),(18.74,.92),(19.78,.77),(20.0,.61))],STEEL)
    # Bent metal bow with tangent shoulders and an oval cross section.
    half=[(-6.15,19.50),(-6.38,20.05),(-6.62,21.0),(-6.67,22.45)]
    for step in range(1,8):
        t=math.pi-(math.pi/2)*step/7
        half.append((-4.15+2.52*math.cos(t),22.45+2.91*math.sin(t)))
    path=half+[(-x,z) for x,z in reversed(half)]
    rings=[]
    for i,(x,z) in enumerate(path):
        dx=path[min(i+1,len(path)-1)][0]-path[max(0,i-1)][0]
        dz=path[min(i+1,len(path)-1)][1]-path[max(0,i-1)][1]
        norm=math.hypot(dx,dz)
        rings.append([place(x-.83*dz/norm*math.cos(t),1.06*math.sin(t),z+.83*dx/norm*math.cos(t))
                      for t in [math.tau*j/12 for j in range(12)]])
    d.solid(rings,YELLOW,True)
    # A single moulded rubber sleeve. Three broad grooves live in its section.
    section=[(-4.51,.84),(-4.42,1.02),(-4.14,1.25),(-3.87,1.32)]
    for x in (-2.5,0,2.5):
        section.extend([(x-.30,1.34),(x-.12,1.17),(x+.12,1.17),(x+.30,1.34)])
    section.extend([(3.87,1.32),(4.14,1.25),(4.42,1.02),(4.51,.84)])
    d.solid([[place(x,r*1.18*math.cos(j*math.tau/16),25.36+r*math.sin(j*math.tau/16))
             for j in range(16)] for x,r in section],RUBBER,True)
    for s in (-1,1):
        # Recessed transverse fixings sit on either face of the cast shoulder.
        for side in (-1,1):
            d.solid([[place(s*6.45+r*math.cos(j*math.tau/12),side*y,20.63+r*math.sin(j*math.tau/12))
                      for j in range(12)] for y,r in ((.82,.49),(1.03,.56),(1.14,.46),(1.14,.25),(1.01,.25))],STEEL)


cartridge=Detail(bpy.data.objects['SM_K01_C02_Cartridge'],True)
# The stored and bayonet-locked cartridge present different sides to the player.
# Space the two impressions far enough apart that only one faces either station.
letters={station:cut(cartridge,Collar(bearing),font) for station,bearing in
         [('locker',-36),('pump',-180)]}
handle(cartridge)
cartridge.save(letters)

saddle=Detail(bpy.data.objects['SM_K01_C02_Saddle'],False)
saddle.save(cut(saddle,Shelf(),font))
(OUT/'geometry.json').write_text(json.dumps(stats,indent=2),'utf8')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-service.blend'))
