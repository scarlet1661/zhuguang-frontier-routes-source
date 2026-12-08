"""Detail the two visible plinth skins of the selected C display model."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01RoofTurret842R3.model import build as prior

s = prior.s
TOP = prior.DECK + 20.5


def fixed_trim(q, roof):
    # Small recessed butt joints follow the belt over each alternate corner.
    lengths = np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1)
    arc = np.r_[0., np.cumsum(lengths)]
    joints = arc[7 * np.arange(0, len(q)//7, 2) + 3]
    samples = np.unique(np.r_[arc[:-1], (joints[:, None] + [-.75, -.30, .30, .75]).ravel()])
    perimeter = np.vstack([q, q[0]])
    xy = np.column_stack([np.interp(samples, arc, v) for v in perimeter.T])
    dist = np.min(abs(samples[:, None] - joints), axis=1)
    recess = np.clip((.75 - dist) / .45, 0, 1)
    radial = xy / np.linalg.norm(xy, axis=1)[:, None]

    def fitted(scale, clearance):
        points = xy * scale
        heights = [roof.hit(x-300, y) - 373 + clearance for x, y in points]
        return s.horizon(points, heights)

    mesh = s.Part()
    foot = fitted(1.048, -.65)
    heel = fitted(1.059, .55)
    # The dark shoe meets a sloping roof. Roll its lip locally rather than
    # cutting it with a horizontal ring that would vanish at the high end.
    return_z = np.minimum(-1.2, heel[:, 2] + 1.3)
    low_belt = 2.85 - np.clip((-heel[:, 2]-4.)*.19, 0, 3.8)
    profiles = [(heel, s.SEAM), (s.horizon(xy*1.061, return_z), s.DARK),
                (s.horizon(xy*1.062, low_belt-.82), s.SEAM),
                (s.horizon(xy*1.057, low_belt-.38), s.SEAM)]
    for scale, z, cut, material in [
            (1.058, low_belt, .28, 'DoorReturn'), (1.057, low_belt+.55, .72, 'DoorReturn'),
            (1.021, 11.9, .72, 'DoorReturn'), (1.015, 12.44, .40, s.RIM),
            (1.010, 12.80, 0., 'DoorReturn'), (.992, 12.82, 0., s.SEAM)]:
        points = xy*scale - radial*(cut*recess)[:, None]
        profiles.append((s.horizon(points, z), material))
    last = foot
    for loop, material in profiles:
        s.strip(mesh, last, loop, material, [0., 0., -40.])
        last = loop
    s.top(mesh, foot, s.DARK, False)
    s.top(mesh, last, s.SEAM)
    return mesh


def edge_cover(top):
    # Follow the two visible outer facets. The short access cover ends well
    # before either support and shares the plate's finish.
    def front(x):
        a, b = top, np.roll(top, -1, axis=0)
        use = (a[:, 0] > x) != (b[:, 0] > x)
        f = (x - a[use, 0]) / (b[use, 0] - a[use, 0])
        return np.max(a[use, 1] + (b[use, 1] - a[use, 1])*f)
    xs = [-31., -26., -16., -11., 22., 28., 34., 44., 47.]
    shape = [(x, front(x)-1.9-(2. if x in (xs[0], xs[-1]) else 0.)) for x in xs]
    shape += [(x, front(x)-16.+(3. if x in (xs[0], xs[-1]) else 0.)) for x in reversed(xs)]
    return prior.smooth_polygon(shape, 1.15), [np.array([x, front(x)-8.7]) for x in (-22., 33.)]


def screw(mesh, pos, z, phase):
    outer = s.ring2(3.35, 32) + pos
    rings = [s.horizon(s.ring2(r, 32)+pos, z+h) for r, h in
             [(3.35, 0.), (2.95, -.40), (2.62, -.80), (2.36, -.80), (2.11, -.36)]]
    def join(a, b, mat, inside=False):
        for i in range(len(a)):
            j = (i+1) % len(a)
            n = pos - (a[i, :2]+a[j, :2])/2 if inside else [0., 0.]
            mesh.skin([a[i], a[j], b[j], b[i]], [*n, 1.], mat)
    for a, b, mat in zip(rings, rings[1:], (s.RIM, s.DARK, s.DARK, s.RIM)):
        join(a, b, mat)
    socket = s.ring2(1.06, 6, phase)+pos
    s.planar(mesh, [rings[-1][:, :2], socket], lambda pts:s.horizon(pts, z-.36), [0,0,1], s.RIM)
    opening = s.horizon(socket, z-.36)
    bottom = s.horizon(s.ring2(.86, 6, phase)+pos, z-1.40)
    join(opening, bottom, s.DARK, inside=True)
    s.top(mesh, bottom, s.DARK)
    return outer


def top_plate(q):
    mesh = s.Part()
    top = q*.992
    profiles = [(.89, 2.90, s.DARK), (.89, 3.65, s.DARK), (.995, 3.65, s.DARK),
                (1.011, 3.93, s.RIM), (1.011, 4.72, s.WHITE),
                (1.007, 5.18, s.WHITE), (.995, 6.55, s.WHITE), (.992, TOP, s.WHITE)]
    rings = [s.horizon(q*scale, z) for scale, z, _ in profiles]
    for a, b, (_, _, mat) in zip(rings, rings[1:], profiles[1:]):
        s.strip(mesh, a, b, mat, [0,0,-24])
    s.top(mesh, rings[0], s.DARK, False)
    cover, fixings = edge_cover(top)
    assert s.edge_clearance(cover, top)>1.
    loops = [cover, s.inset(cover, .40), s.inset(cover, .77), s.inset(cover, 1.06)]
    levels = [TOP, TOP-.63, TOP-.63, TOP-.18]
    for i, mat in enumerate((s.RIM, s.DARK, s.WHITE)):
        a, b = s.horizon(loops[i], levels[i]), s.horizon(loops[i+1], levels[i+1])
        for j in range(len(a)):
            k = (j+1) % len(a)
            mesh.skin([a[j], a[k], b[k], b[j]], [0,0,1], mat)
    cover_holes = [screw(mesh, p, levels[-1], .32*i) for i, p in enumerate(fixings)]
    assert all(s.edge_clearance(h, loops[-1])>.3 for h in cover_holes)
    s.planar(mesh, [loops[-1], *cover_holes], lambda p:s.horizon(p, levels[-1]), [0,0,1], s.WHITE)
    holes = []
    for i, pixel in enumerate([(195,349.5), (358,284), (217,281)]):
        p = prior.onto(pixel, np.array([0.,0.,1.]), prior.DECK)[0,:2]
        holes.append(screw(mesh, p, TOP, .25+.3*i))
    assert all(s.edge_clearance(h, top)>1. for h in holes)
    s.planar(mesh, [top, cover, *holes], lambda p:s.horizon(p, TOP), [0,0,1], s.WHITE)
    return mesh


def main(only_base=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    roof_dir = TOOLS/'K01Roof840r1/model'
    row = json.loads((roof_dir/'manifest.json').read_bytes())['parts']['part_02484']
    roof = s.Roof(s.source.batch_models(roof_dir/row['fbx'], {'part_02484'})['part_02484'], row['pivot'])
    previous = json.loads((prior.HERE/'manifest.json').read_bytes())['parts']
    q = prior.outline()
    manifest = HERE/'manifest.json'
    result = json.loads(manifest.read_bytes())['parts'] if only_base else {}
    parts = [('SM_K01Def_base_T2', fixed_trim(q, roof))]
    if not only_base:
        parts.append(('SM_K01Def_yaw', top_plate(q)))
    for key, mesh in parts:
        old = previous[key]
        counts = Counter(mesh.slots)
        assert set(counts)==set(old['slots'])
        mesh.slots = [old['slots'].index(m) for m in mesh.slots]
        path = HERE/old['fbx']
        result[key] = dict(old, **s.export_surface(key, mesh, np.zeros(3), old['slots'], ['UVMap','UV1'], path))
        verts = s.source.batch_models(path,{key})[key]['V']*[100.,-100.,100.]
        axes = [(-.7,.5,.68), (.9,-.67,.38), (-.21,-.43,-.78)]
        result[key].update(sectionTriangles=dict(counts), orientationWitnessesLocalCm=
                           [verts[(verts @ axis).argmax()].round(6).tolist() for axis in axes])
    manifest.write_text(json.dumps({'parts':result},indent=2), encoding='utf8')


if __name__ == '__main__':
    main(only_base='--fixed-base' in sys.argv)
