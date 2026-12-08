"""Original K-01 wet-rotor cartridge, storage saddle and bayonet pump head.

Dimensions are centimetres in the game. The cartridge datum is the bottom of
the inlet guard. The same mesh is used in the locker, on the bench and in C-02.
Run in Blender background mode. No project or existing asset is opened.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/PumpCore737'
OUT.mkdir(parents=True, exist_ok=True)
STEEL, CASE, RUBBER, AMBER, INK = 'mat_0252', 'mat_0253', 'mat_0000', 'mat_0254', 'mat_0004'
PALETTE = {r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['materials']}
spec = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0


def material(key):
    m = bpy.data.materials.get(key)
    if not m:
        m = bpy.data.materials.new(key)
        c = PALETTE[key]['color']
        m.diffuse_color = (c['r'],c['g'],c['b'],1)
        m.metallic = PALETTE[key]['metallic']
        m.roughness = PALETTE[key]['roughness']
    return m


class Part:
    def __init__(self,name):
        self.name=name
        self.vertices=[]
        self.faces=[]
        self.slots=[]
        self.indices=[]

    def face(self,indices,mat):
        if mat not in self.slots:
            self.slots.append(mat)
        self.indices.append(self.slots.index(mat))
        self.faces.append(tuple(reversed(indices)))  # UE +Y right to Blender -Y

    def ring(self,points):
        start=len(self.vertices)
        self.vertices.extend(points)
        return list(range(start,len(self.vertices)))

    def connect(self,a,b,mat,closed=True):
        for j in range(len(a) if closed else len(a)-1):
            k=(j+1)%len(a)
            self.face((a[j],a[k],b[k],b[j]),mat)

    def revolve(self,profile,mat,arc=(0,360),count=40,center=(0,0)):
        # Cross-section traces exterior upwards then returns down the bore.
        full=arc[1]-arc[0]==360
        angles=[math.radians(arc[0]+(arc[1]-arc[0])*j/count) for j in range(count+int(not full))]
        rings=[self.ring([(center[0]+r*math.cos(a),center[1]+r*math.sin(a),z) for a in angles]) for r,z in profile]
        for j,ring in enumerate(rings):
            self.connect(ring,rings[(j+1)%len(rings)],mat,full)
        if not full:
            self.face([s[0] for s in reversed(rings)],mat)
            self.face([s[-1] for s in rings],mat)

    def prism(self,outline,z0,z1,mat):
        lo=self.ring([(x,y,z0) for x,y in outline])
        hi=self.ring([(x,y,z1) for x,y in outline])
        self.face(lo[::-1],mat)
        self.connect(lo,hi,mat)
        self.face(hi,mat)

    def bar(self,start,end,r,mat,sides=8):
        u=Vector(end)-Vector(start)
        n=u.normalized()
        axis=Vector((0,0,1)) if abs(n.z)<.9 else Vector((0,1,0))
        h=n.cross(axis).normalized()
        v=n.cross(h)
        def section(p):
            return self.ring([tuple(Vector(p)+r*(h*math.cos(math.tau*i/sides)+v*math.sin(math.tau*i/sides))) for i in range(sides)])
        a,b=section(start),section(end)
        self.face(a[::-1],mat)
        self.connect(a,b,mat)
        self.face(b,mat)

    def handle(self):
        # A broad folded bridge leaves a hand-sized opening, with two bolted feet.
        outline=[(-7.3,18.7),(-7.3,24.1),(-6.0,26.2),(-4.8,26.8),(4.8,26.8),
                 (6.0,26.2),(7.3,24.1),(7.3,18.7),(5.15,18.7),(5.15,23.1),
                 (4.4,24.0),(-4.4,24.0),(-5.15,23.1),(-5.15,18.7)]
        a=self.ring([(x,-1.2,z) for x,z in outline])
        b=self.ring([(x,1.2,z) for x,z in outline])
        self.face(a[::-1],AMBER);self.connect(a,b,AMBER);self.face(b,AMBER)
        for x in (-6.3,6.3):
            self.revolve([(1.9,18.1),(1.9,18.6),(1.5,19.15),(.35,19.15),(.35,18.1)],STEEL,center=(x,0),count=16)
        for x in (-3.6,-1.8,0,1.8,3.6):
            self.bar((x,-1.24,24.65),(x,-1.24,25.85),.12,RUBBER,6)

    def lettering(self,text,centre,size):
        font=bpy.data.curves.new('Plate characters','FONT')
        font.body=text
        font.size=size
        font.align_x='CENTER'
        font.align_y='CENTER'
        font.resolution_u=2
        obj=bpy.data.objects.new('Lettering',font)
        bpy.context.collection.objects.link(obj)
        ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        geo=ev.to_mesh()
        geo.calc_loop_triangles()
        # Looking toward ship +Y, screen right points along ship -X.
        pos=self.ring([(centre[0]-v.co.x,centre[1],centre[2]+v.co.y) for v in geo.vertices])
        for tri in geo.loop_triangles:
            self.face([pos[i] for i in reversed(tuple(tri.vertices))],INK)
        ev.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(font)

    def export(self):
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x*.01,-y*.01,z*.01) for x,y,z in self.vertices],[],self.faces)
        mesh.validate()
        mesh.update()
        obj=bpy.data.objects.new(self.name,mesh)
        bpy.context.collection.objects.link(obj)
        for key in self.slots:
            mesh.materials.append(material(key))
        for poly,idx in zip(mesh.polygons,self.indices,strict=True):
            poly.material_index=idx
        uv=mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            ns=poly.normal
            axis=max(range(3),key=lambda i:abs(ns[i]))
            aa,bb=[i for i in range(3) if i!=axis]
            for j in poly.loop_indices:
                co=mesh.vertices[mesh.loops[j].vertex_index].co
                uv.data[j].uv=(co[aa],co[bb])
        mesh.calc_loop_triangles()
        spec[self.name]=dict(slots=self.slots,triangles=len(mesh.loop_triangles),
            bounds=[[f(p[i] for p in self.vertices) for i in range(3)] for f in (min,max)])
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.fbx(filepath=str(OUT/(self.name+'.fbx')),use_selection=True,
            object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)


def octagon(x,y,w,d,b):
    return [(x-w+b,y-d),(x+w-b,y-d),(x+w,y-d+b),(x+w,y+d-b),
            (x+w-b,y+d),(x-w+b,y+d),(x-w,y+d-b),(x-w,y-d+b)]


core=Part('SM_K01_C02_Cartridge')
# Open inlet bell and seven swept impeller vanes under the drive can.
core.revolve([(5.9,.0),(6.5,.6),(6.5,1.35),(6.15,1.65),(4.75,1.65),(4.55,.55),(4.85,0)],STEEL)
for index in range(7):
    a=math.tau*index/7
    blade=[]
    for j in range(7):
        f=j/6; t=a+.62*f; r=1.8+4.45*f
        blade.append((r*math.cos(t),r*math.sin(t)))
    rim=[(x-.35*math.sin(a+.62*j/6),y+.35*math.cos(a+.62*j/6)) for j,(x,y) in enumerate(blade)]
    core.prism(blade+rim[::-1],1.1,4.95,STEEL)
core.revolve([(2,.75),(2.45,1.35),(2.45,4.95),(.25,4.95),(.25,.75)],CASE)
core.revolve([(6.4,4.9),(7.1,5.55),(7.1,10.55),(7.9,11.0),(8.6,11.5),(8.6,12.5),
              (7.8,13.25),(7.65,17.3),(6.85,18.65),(.22,18.65),(.22,4.9)],STEEL)
for z in (6.2,7.65):
    core.revolve([(7.03,z-.43),(7.41,z-.27),(7.5,z+.05),(7.31,z+.36),(7.03,z+.4)],RUBBER)
for j in range(3):
    a=j*120
    core.revolve([(7.08,8.65),(8.85,8.65),(9.15,9.0),(9.15,9.7),(8.75,9.95),(7.08,9.95)],STEEL,(a-8,a+8),5)
core.revolve([(7.6,13.35),(8.15,13.8),(8.15,16.65),(7.6,17.15)],CASE)
core.prism(octagon(0,-7.25,4.1,1.0,.45),13.9,16.4,CASE)
core.lettering('C-02',(0,-8.28,15.12),2.65)
core.handle()
core.export()


rack=Part('SM_K01_C02_Saddle')
# Rubber lands support the inlet rim. The open front exposes the impeller and
# the socket key while the larger back ears protect the spare during docking.
rack.prism(octagon(0,0,9.65,9.35,1.25),0,1.2,CASE)
for a in (22,138,251):
    rack.revolve([(4.65,1.2),(6.9,1.2),(6.9,1.65),(6.4,2.0),(4.9,2.0)],RUBBER,(a,a+48),8)
for a in (5,97):
    rack.revolve([(7.35,1.2),(8.9,1.2),(9.3,2.4),(9.3,7.0),(8.75,7.75),(7.95,7.75),(7.6,6.85)],STEEL,(a,a+67),12)
rack.prism(octagon(0,8.25,6.5,.95,.35),5.8,10.1,CASE)
rack.lettering('C-02',(0,7.27,8.1),3.1)
for x in (-7.85,7.85):
    rack.revolve([(1.0,1.2),(1.0,1.45),(.70,1.61),(.26,1.61),(.26,1.22)],STEEL,count=12,center=(x,-7.3))
    rack.prism(octagon(x,-7.3,.38,.11,.06),1.43,1.55,RUBBER)
rack.export()


socket=Part('SM_K01_C02_Socket')
# A raised service port with its own blind well on the installed 592 cover.
# At the installed datum the impeller clears the real bottom by 0.6 cm.
socket.revolve([(10.5,0),(12.05,.5),(12.05,1.35),(11.5,1.95),(10.5,2.15),
                (10.3,8.6),(10.3,9.35),(9.6,9.75),(9.35,9.75),(7.45,9.15),(7.45,.58),(3.5,.58),(3.5,0)],CASE)
socket.revolve([(9.35,.50),(9.35,.65),(.12,.65),(.12,.50)],RUBBER)
# Interrupted lips leave three keyed slots. After insertion the three keys
# rotate 30 degrees under these catches.
for a in (0,120,240):
    socket.revolve([(9.35,9.4),(10.32,9.4),(10.32,11.85),(9.95,12.1),(9.30,12.1),(9.30,9.4)],STEEL,(a+15,a+102),15)
    socket.revolve([(7.6,11.45),(9.5,11.45),(9.5,12.08),(7.65,12.08)],STEEL,(a+17,a+51),7)
    socket.revolve([(9.5,12.08),(10.0,12.08),(10.0,12.18),(9.5,12.18)],AMBER,(a+28,a+33),3)
for a in (45,165,285):
    u=math.radians(a); x,y=11.1*math.cos(u),11.1*math.sin(u)
    socket.revolve([(.54,1.3),(.64,1.46),(.51,1.85),(.23,1.85),(.23,1.3)],STEEL,count=12,center=(x,y))
socket.export()
(OUT/'geometry.json').write_text(json.dumps(spec,indent=2),'utf8')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-service.blend'))
