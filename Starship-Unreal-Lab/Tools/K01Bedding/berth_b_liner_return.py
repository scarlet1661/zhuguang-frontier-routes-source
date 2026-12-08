"""Close the stringer-to-door-pocket joint behind the foot of the berth. Ship coordinates, cm."""
from math import cos, hypot, pi, sin
from pathlib import Path
import json
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sliding_fronts as geo

BASE = geo.STUDY / "berth-reading-zone-b"
OUT = geo.STUDY / "berth-reading-zone-b-joints/backing"


def main():
    prior = json.loads((BASE / "geometry.json").read_bytes())["assets"]["part_01301"]
    filename = Path(prior["asset"]).name + ".fbx"
    assert geo.digest(BASE / "fbx" / filename) == prior["sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(BASE / "backing/K01-B-berth-liner.blend"))
    old = bpy.data.objects["part_01301"]
    section = [(float(-v.co.y), float(v.co.z)) for v in old.data.vertices if v.co.x > 388]
    assert len(section) == 16
    bpy.data.objects.remove(old, do_unlink=True)
    face_y = max(y for y, z in section)
    end_x = 407.26  # face of the existing cockpit pocket is at 407.50
    bend_x = 391.60  # bend beyond the edge of the adjacent fixed wall frame
    depth = 11.8
    stations = [(88.82, 0., 0.)]
    for i in range(17):
        t = i / 16
        # Ends tangent to both broad panels. The shallow offset absorbs the recess
        # of the exposed hull frame, then seats the sheet against the pocket wall.
        displacement = -depth * (1 - cos(pi*t)) / 2
        slope = -depth*pi*sin(pi*t) / (2*(end_x-bend_x))
        stations.append((bend_x + t*(end_x-bend_x), displacement, slope))
    rings = []
    abscissa = [stations[0][0]]
    for i,(x, d, slope) in enumerate(stations):
        n = hypot(1., slope)
        rings.append([(x - slope/n*(y-face_y), face_y+d+(y-face_y)/n, z) for y,z in section])
        if i:
            abscissa.append(abscissa[-1]+hypot(x-stations[i-1][0],d-stations[i-1][1]))
    sheet = geo.Part("part_01301")
    sheet.loft(rings, prior["slots"][0], False, True)
    obj = sheet.object()
    mesh = obj.data
    width = len(section)
    normals = [Vector((0,0,0)) for _ in mesh.loops]
    sides = {}
    for face in mesh.polygons:
        if len(face.vertices) != 4:
            for loop in face.loop_indices:
                normals[loop] = face.normal.copy()
            continue
        section_edge = frozenset(v % width for v in face.vertices)
        face.use_smooth = True
        for loop in face.loop_indices:
            vertex = mesh.loops[loop].vertex_index
            sides.setdefault((vertex, section_edge), []).append((loop, face.normal.copy()))
            # Carry the paint projection continuously around the bend.
            if abs(face.normal.z) < .65:
                for layer in mesh.uv_layers:
                    layer.data[loop].uv = (abscissa[vertex // width]/100., mesh.vertices[vertex].co.z/100.)
    for entries in sides.values():
        avg = sum((n for _,n in entries), Vector()).normalized()
        for loop,_ in entries:
            normals[loop] = avg
    mesh.normals_split_custom_set(normals)
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "K01-Liner-Corner-Return.blend"))
    geo.OUT = OUT
    assets = geo.export([obj])
    row = assets[sheet.name]
    row["bindings"] = prior["bindings"]
    row["sha256"] = geo.digest(OUT / "fbx" / filename)
    assert max(v[0] for ring in rings for v in ring) <= end_x+.0001
    report = dict(assets=assets, previousFbxSha256=prior["sha256"], testOnly=True,
                  originalEndCm=388.10, pocketFaceXCm=407.50, jointCm=round(407.5-end_x,2),
                  endFrontYCm=round(face_y-depth,3))
    (OUT / "geometry.json").write_text(json.dumps(report, indent=2), encoding="utf8")


if __name__ == "__main__":
    if sys.argv[-1] == "fit":
        # Sample the exported mesh, including its edge and side flanges, against the real
        # cabin pocket, frame and the two backing skins next to it.
        import numpy as np
        from mathutils.bvhtree import BVHTree
        import berth_fold_clearance as rays
        from berth_header_rays import overlay
        addon = next(Path(bpy.app.binary_path).parent.glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
        sys.path.insert(0, str(addon.parent))
        neighbours = ("part_01009", "part_02369", "part_02370", "part_02371", "part_02239")
        site = {}
        for name in neighbours:
            row = geo.rows[name]
            site.update(rays.raw_fbx(rays.ROOT / "SourceData/FBX" / row["fbx"], {name:row}))
        for folder in ("living-service-wall-b/r2-stock-face", "berth-header-plain-a"):
            overlay(site, geo.STUDY / folder / "fbx", {n: geo.rows[n] for n in neighbours})
        part = "part_01301"
        vertices, faces = dict(rays.raw_fbx(next((OUT/"fbx").glob("*.fbx")), geo.rows))[part]
        curved = BVHTree.FromPolygons(vertices, [f for f in faces if max(vertices[f,0])>388.10])
        contacts = {k:len(curved.overlap(BVHTree.FromPolygons(v, f))) for k,(v,f) in site.items()}
        assert not any(contacts.values()), contacts
        pocket = rays.Scene({"part_01009":site["part_01009"]})
        x = float(vertices[:,0].max())
        y = float(vertices[vertices[:,0] > x-.001,1].max())
        samples = []
        for z in (75., 115., 155., 190.):
            origin = np.array((x,y,z))
            owner, distance, point = pocket.cast(origin, origin+np.array((1.,0.,0.)))
            assert owner == "part_01009" and .22 < distance < .26, (owner, distance)
            samples.append(dict(zCm=z, jointCm=round(distance,3)))
        evidence = dict(exportSha256=geo.digest(next((OUT/"fbx").glob("*.fbx"))),
                        intersectingFacePairs=contacts, pocketJoint=samples)
        (OUT/"fit.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
        print(evidence)
    else:
        main()
