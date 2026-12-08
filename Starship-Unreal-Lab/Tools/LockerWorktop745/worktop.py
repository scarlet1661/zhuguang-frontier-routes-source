"""Build the shelf and sliding top about their two actual ship pivots (study cm)."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'LockerDrawer744'))
import model as art

OUT = art.LAB / 'Automation/Evidence/LockerWorktop745'
art.OUT = OUT
(OUT / 'fbx').mkdir(parents=True, exist_ok=True)
scene = art.scene
fixed = art.Assembly('ServiceWorktop')
moving = art.Assembly('FrontDisplayDrawer')
CX, CY = -9.85, 18.88
LEFT, RIGHT, FRONT, BACK = -32.35, 12.65, -13.62, 51.38
SKIN = bpy.data.materials['Graphite painted sheet']
held = {}


def linear(value, knots):
    for (a, b), (c, d) in zip(knots, knots[1:]):
        if value <= c:
            return b + (value-a)*(d-b)/(c-a)
    return d + (value-c)*(d-b)/(c-a)


def shift(x=0, y=0, z=0):
    return lambda p: (p[0]+x, p[1]+y, p[2]+z)


def receiver(p):
    x, y, z = p
    # Move the guide to centre. Keep the drain/ferrule and the guide bore round.
    x = linear(x, [(LEFT, LEFT), (-12.2, -21.1), (-9.2, -18.1),
                   (-5.3, CX-5.3), (5.3, CX+5.3), (6., 6.), (RIGHT, RIGHT)])
    return x, y+CY, z


def collect(group, obj, transform=shift(), keep=False):
    piece = art.Assembly('piece')
    piece.append(obj)
    points = [transform(v) for v in piece.vertices]
    base = len(group.vertices)
    group.vertices.extend(points)
    for i, tri in enumerate(piece.faces):
        normals = []
        for j, k in enumerate(tri):
            v = piece.vertices[k]
            n = piece.normals[3*i+j]
            # All authored warps are positive, axis-aligned piecewise linear maps.
            steps = [list(v) for _ in range(3)]
            for axis in range(3):
                steps[axis][axis] += .001
            scale = [(transform(steps[a])[a]-points[k][a])/.001 for a in range(3)]
            normals.append(Vector([n[a]/scale[a] for a in range(3)]).normalized())
        group.triangle(tuple(base+k for k in tri), normals, piece.materials[piece.indices[i]])
    if keep:
        held[obj.name] = (points, piece.faces)


def solid(name, vertices, faces, material, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new('Fold radius', 'BEVEL')
        mod.width, mod.segments = bevel, 3
        obj.modifiers.new('Weighted sheet normals', 'WEIGHTED_NORMAL')
    return obj


def prism(name, outline, a, b, mat, bevel=.08, side=False):
    vertices = [(z,x,y) if side else (x,y,z) for z in (a,b) for x,y in outline]
    n = len(outline)
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return solid(name, vertices, faces, mat, bevel)


def rectangle(x0, x1, y0, y1):
    return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]


source_objects = list(scene.objects)
# Full-depth folded returns taper towards the operator. Only the wall end is
# 12 cm deep. The rear cover and the moving glass share the original table plane.
side_profile = [(FRONT,-4.65),(FRONT+1.1,-5.80),(20,-8.5),(BACK-2,-9.66),
                (BACK,-9.66),(BACK,2.34),(FRONT+.7,2.34),(FRONT,1.65)]
for side, a, b in [('Left',LEFT,LEFT+.34),('Right',RIGHT-.44,RIGHT)]:
    collect(fixed,prism(side+' full-depth return',side_profile,a,b,SKIN,.065,True))
collect(fixed,prism('Rear work surface',rectangle(LEFT+.34,RIGHT-.44,35.30,BACK),
                    1.94,2.34,SKIN,.08))
collect(fixed,prism('Rear folded attachment',rectangle(LEFT+.34,RIGHT-.44,BACK-.42,BACK),
                    -9.66,1.94,SKIN,.07))
# A shallow bottom return follows the taper; there is no separate load-bearing slab underneath.
for a,b in [(LEFT+.34,LEFT+1.75),(RIGHT-1.75,RIGHT-.44)]:
    lip=[(FRONT+1.1,-5.80),(20,-8.50),(BACK-2,-9.66),(BACK-.42,-9.66),
         (BACK-.42,-9.39),(BACK-2,-9.39),(20,-8.23),(FRONT+1.1,-5.53)]
    collect(fixed,prism('Folded underside edge',lip,a,b,SKIN,.055,True))

carrier = prism('Full-width sliding leaf',rectangle(-31.82,12.12,-13.08,34.91),
                1.68,2.25,SKIN,0)
bpy.ops.mesh.primitive_cylinder_add(vertices=80,radius=3.89,depth=3.,location=(CX,CY,2))
cutter=bpy.context.object
cut=carrier.modifiers.new('Open pilot socket','BOOLEAN')
cut.object,cut.operation=cutter,'DIFFERENCE'
edge=carrier.modifiers.new('Folded lip radius','BEVEL')
edge.width,edge.segments=.17,4
carrier.modifiers.new('Leaf face normals','WEIGHTED_NORMAL')
collect(moving,carrier,keep=True)
bpy.data.objects.remove(cutter,do_unlink=True)

screen_edges=(-31.15,11.45,-12.12,7.25)
def glazing(p):
    return (linear(p[0],[(-30.7,screen_edges[0]),(-10.6,screen_edges[1])]),
            linear(p[1],[(-10.8,screen_edges[2]),(10.9,screen_edges[3])]),p[2])

for obj in source_objects:
    if obj.type not in ('MESH','CURVE'):
        continue
    name=obj.name.split('.')[0]
    parent=obj.parent.name if obj.parent else ''
    if name in ('Studio bench','C-02 - removable pump core','Cabinet base skin','Cabinet side return',
                'Rear chassis seam','Sliding screen carrier') or name.startswith(('Laminated rolling','Copper trace')):
        continue
    if parent=='Telescopic intermediate runners':
        continue
    if parent=='Sliding display and storage saddle':
        if name in ('Hollow locating sleeve','SM_K01_C02_Saddle'):
            collect(moving,obj,shift(CX,CY),keep=True)
        elif name in ('Flush display','Display bonded gasket'):
            collect(moving,obj,glazing,keep=True)
        elif name=='Recessed carrier fixing':
            p=obj.matrix_world.translation
            collect(moving,obj,shift(y=18 if p.y>0 else 20))
        else:
            assert name in ('Travelling flex plug','Inner runner and drawer bracket'),name
            collect(moving,obj)
    elif name in ('Fixed folded channel','Runner stop at rear','Fixed flex strain relief'):
        collect(fixed,obj)
    elif name=='U-notched front crossmember':
        collect(fixed,obj,lambda p:(receiver(p)[0],p[1],p[2]+.53*max(0,-p[2]-4.65)))
    elif name in ('Fixed screen harness','Harness clamp'):
        collect(fixed,obj,lambda p:(p[0],linear(p[1],[(-10,-10),(-9.65,-9.65),(-1,CY-1),(16,16+CY)]),p[2]))
    else:
        collect(fixed,obj,receiver,keep=name.startswith(('Fixed one-piece','Rear bulkhead','Folded sides')))

def bounds(points):
    return [[round(f(p[i] for p in points),3) for i in range(3)] for f in (min,max)]

screen=bounds(held['Flush display'][0])
saddle=bounds(held['SM_K01_C02_Saddle'][0])
assert abs((screen[0][0]+screen[1][0])/2-CX)<.01
assert abs((saddle[0][0]+saddle[1][0])/2-CX)<.01
assert abs((saddle[0][1]+saddle[1][1])/2-CY)<.01
assert abs(screen[1][0]-screen[0][0]-42.6)<.02 and saddle[0][1]-screen[1][1]>2.2
fixed_tree=BVHTree.FromPolygons(fixed.vertices,fixed.faces,all_triangles=True)
for name in ('Hollow locating sleeve','Full-width sliding leaf'):
    verts,faces=held[name]
    for i in range(54):
        t=i/53
        surface=BVHTree.FromPolygons([(x,y-26.5*t,z) for x,y,z in verts],faces,all_triangles=True)
        assert not surface.overlap(fixed_tree),(name,round(t,3))
fixed.vertices=[(x-CX,y-CY,z+3.66) for x,y,z in fixed.vertices]
scene.unit_settings.scale_length=1.
for group in (fixed,moving):
    group.write()
assert all(abs(a-b)<.04 for r,s in zip(art.reports[fixed.name]['bounds'],
           [[-22.5,-32.5,-6],[22.5,32.5,6]]) for a,b in zip(r,s))
data=dict(source=str(art.SOURCE),sourceSha256=art.hashlib.sha256(art.SOURCE.read_bytes()).hexdigest(),
          meshes=art.reports,materials=art.study_materials,shelfTag='part_02652',stockCentreCm=[-145,255],
          glassWidthCm=round(screen[1][0]-screen[0][0],2),glassDepthCm=round(screen[1][1]-screen[0][1],2),
          glassToSaddleCm=round(saddle[0][1]-screen[1][1],2),strokeCm=26.5,
          fixedPivotCm=[-145,255,90],movingPivotCm=[-154.85,236.12,93.66],
          sleeveAndLeafSweepPoses=54)
(OUT/'geometry.json').write_text(json.dumps(data,indent=2),encoding='utf8')
print('WORKTOP:',[(k,v['triangles']) for k,v in art.reports.items()],screen,saddle)
