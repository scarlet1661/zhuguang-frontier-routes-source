"""B service bench. All dimensions are ship centimetres relative to the stock pivot."""
import importlib.util
import json
import math
from pathlib import Path

import bpy

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/PumpTray739'
ASSET = 'batch_002_part_00269'
FRAME, PAN, INSIDE = 'mat_0003', 'mat_0026', 'mat_0028'
spec = importlib.util.spec_from_file_location('wheel_mesh', LAB/'Tools/PumpHandwheel739/model.py')
wheel_mesh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wheel_mesh)
wheel_mesh.OUT = OUT


def rectangle(x0, x1, v0, v1, radius, steps):
    """Four rounded corners, starting with lower right. Straight edges stay explicit."""
    assert 0 < 2*radius < min(x1-x0,v1-v0), (x0,x1,v0,v1,radius)
    corners = [(x1-radius, v0+radius), (x1-radius, v1-radius),
               (x0+radius, v1-radius), (x0+radius, v0+radius)]
    return [(x+radius*math.cos((q-1+i/steps)*math.pi/2),
             v+radius*math.sin((q-1+i/steps)*math.pi/2))
            for q,(x,v) in enumerate(corners) for i in range(steps+1)]


class Sheet(wheel_mesh.Geometry):
    def __init__(self, name, steps):
        super().__init__(name)
        self.steps = steps
        self.index = {}

    def face(self, points, material):
        if material not in self.slots:
            self.slots.append(material)
        vertices = []
        for point in points:
            key = tuple(round(v, 6) for v in point)
            if key not in self.index:
                self.index[key] = len(self.vertices)
                self.vertices.append(key)
            vertices.append(self.index[key])
        self.faces.append(tuple(vertices))
        self.styles.append((self.slots.index(material), False))

    def xy(self, z, *outline):
        return [(x,y,z) for x,y in rectangle(*outline, self.steps)]

    def xz(self, y, *outline):
        return [(x,y,z) for x,z in rectangle(*outline, self.steps)]

    def bridge(self, a, b, material, omit=()):
        for i in range(len(a)):
            if i in omit:
                continue
            j = (i+1) % len(a)
            self.face([a[i],a[j],b[j],b[i]], material)

    def annulus(self, square, rounded, material):
        """Rectangular face around a rounded hole; weld outer corners to neighbouring walls."""
        count = self.steps+1
        for q in range(4):
            start = q*count
            for i in range(start, start+count-1):
                self.face([square[q],rounded[i],rounded[i+1]], material)
            next_q = (q+1) % 4
            self.face([square[q],square[next_q],rounded[next_q*count],rounded[start+count-1]], material)

    @property
    def top_edge(self):
        return 2*(self.steps+1)-1

    @property
    def bottom_edge(self):
        return 4*(self.steps+1)-1


def rails(mesh, x0, x1, y0, y1, bottom):
    """Two longitudinal bearing lands pressed into the bay floor, with tapered ends."""
    xs = [x0+.5,-27.0,-26.5,-24.4,-23.9,23.9,24.4,26.5,27.0,x1-.5]
    heights = [0,0,.355,.355,0,0,.355,.355,0,0]
    rows = [[(x,y,bottom+scale*h) for x,h in zip(xs,heights)] for y,scale in
            ((y0+.45,0.),(y0+1.25,1.),(y1-1.25,1.),(y1-.45,0.))]
    for a,b in zip(rows, rows[1:]):
        for i in range(len(xs)-1):
            mesh.face([a[i],a[i+1],b[i+1],b[i]], INSIDE)
    outer = [(x0,y0,bottom),(x1,y0,bottom),(x1,y1,bottom),(x0,y1,bottom)]
    runs = [rows[0],[row[-1] for row in rows],rows[-1][::-1],[row[0] for row in reversed(rows)]]
    for i, run in enumerate(runs):
        a,b = outer[i],outer[(i+1)%4]
        mesh.face([a,b,run[-1]], INSIDE)
        for j in range(len(run)-1):
            mesh.face([a,run[j+1],run[j]], INSIDE)


def fixed_frame(mesh, near):
    # Frame includes the two original full-height contact areas and the drawer bay.
    base = mesh.xy(-4.50,-35.62,35.62,-28.62,28.62,.94)
    lower = mesh.xy(-4.12,-36,36,-29,29,1.32)
    upper = mesh.xy(4.08,-36,36,-29,29,1.32)
    deck = mesh.xy(4.50,-35.58,35.58,-28.58,28.58,.90)
    mesh.face(base, FRAME)
    mesh.bridge(base,lower,FRAME)
    mesh.bridge(lower,upper,FRAME,omit=(mesh.top_edge,))
    mesh.bridge(upper,deck,FRAME)

    # A pressed depression in the otherwise flat deck feeds a real obround opening.
    rim = mesh.xy(4.50,-14.4,14.4,20.85,26.55,2.60)
    slope = mesh.xy(4.02,-12.45,12.45,22.03,25.37,1.55)
    opening = mesh.xy(3.92,-11.80,11.80,22.52,24.88,1.12)
    throat = mesh.xy(1.77,-11.59,11.59,22.70,24.70,.94)
    mesh.bridge(deck,rim,FRAME)
    mesh.bridge(rim,slope,FRAME)
    mesh.bridge(slope,opening,FRAME)
    mesh.bridge(opening,throat,FRAME)

    front = mesh.xz(29,-33.30,33.30,-2.99,1.90,.83)
    interior_front = mesh.xz(28.54,-33.14,33.14,-2.88,1.77,.70)
    interior_back = mesh.xz(11.1,-33.14,33.14,-2.88,1.77,.70)
    f = mesh.top_edge
    mesh.annulus([lower[f],upper[f],upper[f+1],lower[f+1]],front,FRAME)
    mesh.bridge(front,interior_front,FRAME)
    mesh.bridge(interior_front,interior_back,INSIDE,omit=(mesh.top_edge,mesh.bottom_edge))
    mesh.face(interior_back,INSIDE)
    xedge = 33.14-.70
    ceiling = [(xedge,11.1,1.77),(xedge,28.54,1.77),(-xedge,28.54,1.77),(-xedge,11.1,1.77)]
    mesh.annulus(ceiling,throat,INSIDE)
    if near:
        rails(mesh,-xedge,xedge,11.1,28.54,-2.88)
    else:
        mesh.face([(xedge,11.1,-2.88),(xedge,28.54,-2.88),
                   (-xedge,28.54,-2.88),(-xedge,11.1,-2.88)],INSIDE)


def removable_pan(mesh):
    # The finger cup is blind and separate from the wet side of the folded pan.
    # Its mouth and the top of the bowl belong to the same removable metal shell.
    back = mesh.xz(12.35,-32.45,32.45,-2.32,1.23,.44)
    rear_rim = mesh.xz(12.58,-32.65,32.65,-2.50,1.40,.61)
    front_rim = mesh.xz(28.54,-32.65,32.65,-2.50,1.40,.61)
    face = mesh.xz(28.76,-32.43,32.43,-2.28,1.20,.41)
    mesh.face(back,PAN)
    mesh.bridge(back,rear_rim,PAN)
    mesh.bridge(rear_rim,front_rim,PAN,omit=(mesh.top_edge,))
    mesh.bridge(front_rim,face,PAN)

    mouth = mesh.xy(1.40,-31.55,31.55,13.55,25.42,.82)
    well = mesh.xy(1.21,-31.28,31.28,13.82,25.15,.70)
    floor = mesh.xy(-2.12,-30.89,30.89,14.25,24.90,.65)
    xedge = 32.65-.61
    top = [(xedge,12.58,1.40),(xedge,28.54,1.40),(-xedge,28.54,1.40),(-xedge,12.58,1.40)]
    mesh.annulus(top,mouth,PAN)
    mesh.bridge(mouth,well,PAN)
    mesh.bridge(well,floor,PAN)
    mesh.face(floor,PAN)

    cup = mesh.xz(28.76,-12.0,2.4,-1.89,.79,.91)
    lip = mesh.xz(28.49,-11.83,2.23,-1.62,.57,.71)
    back_cup = mesh.xz(26.04,-11.22,1.62,-1.03,.95,.61)
    mesh.bridge(face,cup,PAN)
    mesh.bridge(cup,lip,PAN)
    mesh.bridge(lip,back_cup,PAN)
    mesh.face(back_cup,INSIDE)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    manifest = json.loads((LAB/'SourceData/import-manifest.json').read_bytes())
    stock = next(p for p in manifest['parts'] if p['id']=='part_00269')
    assert stock['fbx']=='batch_002.fbx' and stock['slots']==[FRAME]
    assert all(abs(v-w)<.001 for v,w in zip(stock['origin'],[-860,-185,77]))
    result = {}
    for name,corner_steps in ((ASSET,4),(ASSET+'_LOD1',1)):
        mesh = Sheet(name,corner_steps)
        fixed_frame(mesh,corner_steps>1)
        removable_pan(mesh)
        spec = mesh.export()
        if name==ASSET:
            result.update(spec)
        else:
            result['low'] = spec
            bpy.data.objects[name].hide_set(True)
            bpy.data.objects[name].hide_render = True

    # Leave the two manufactured parts individually selectable in the editable source.
    original = bpy.data.objects[ASSET]
    bpy.ops.object.select_all(action='DESELECT')
    original.select_set(True)
    bpy.context.view_layer.objects.active = original
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    parts = sorted(bpy.context.selected_objects,key=lambda o:o.dimensions.x)
    assert len(parts)==2 and parts[0].dimensions.x < .68 < parts[1].dimensions.x
    parts[0].name,parts[1].name='Removable catch pan','Fixed pump bench'
    for material in manifest['materials']:
        existing = bpy.data.materials.get(material['id'])
        if existing:
            existing.diffuse_color=tuple(material['color'][c] for c in 'rgba')
            existing.roughness=material['roughness']
            existing.metallic=material['metallic']
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'C02-service-tray-B.blend'),compress=True)
    (OUT/'geometry.json').write_text(json.dumps({ASSET:result},indent=2)+'\n','utf8')
    print('Service tray FBX',result,flush=True)


if __name__=='__main__':
    main()
