"""Where the H01 changes fall in each frame: renders/marks.json for the comparison sheets.

blender K01-HAB-H01.blend --background --python h01_marks.py -- <cameras.json> <out.json> <width> <height>
A feature is a box in ship cm. It is marked in a frame when rays from the eye reach at least a quarter of
its sample points before anything else (leaves listed in openDoors are passed through) and its outline
falls inside the picture. Labels are for the author's comparison sheets only; nothing is written on the parts.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

FEATURES = [  # label, box min, box max (ship cm)
    ("顶棚衬板与分缝（右舷）", (40, 90, 254.4), (224, 290, 254.6)),
    ("顶棚衬板与分缝（左舷）", (40, -290, 254.4), (224, -90, 254.6)),
    ("过道衬板（两灯之间）", (153, -82, 254.4), (197, 82, 254.6)),
    ("过道衬板（后段）", (-142, -82, 254.4), (-53, 82, 254.6)),
    ("回风格栅", (54, 124, 252.9), (116, 150, 254.5)),
    ("回风格栅", (235.5, -150, 252.9), (297.5, -124, 254.5)),
    ("检修盖", (244.5, 121, 253.7), (288.5, 153, 254.5)),
    ("检修盖", (63, -153, 253.7), (107, -121, 254.5)),
    ("顶棚扶手", (-110, 102, 247.4), (110, 106, 254.5)),
    ("线槽", (130, -107, 252.2), (310, -101, 254.5)),
    ("线槽", (-140, -107, 252.2), (40, -101, 254.5)),
    ("压条", (130, 188, 254.0), (310, 192, 254.5)),
    ("门扇观察窗", (-58, 326.2, 147), (58, 327, 173)),
    ("门扇拉手", (-16, 326.3, 100), (16, 327, 126)),
    ("门扇踢脚板", (-86, 326.6, 5), (86, 327, 32)),
    ("状态指示位与控制板", (96.5, 320.1, 108), (106.5, 321, 166)),
    ("门框压条、饰带与护角", (-113, 319.9, 2.4), (-90, 321, 200)),
    ("门槛踏板", (-88, 311, 1.7), (88, 320.6, 2.2)),
    ("阅读灯", (178, 270, 240.5), (214, 282, 254.5)),
    ("维护口", (361, 307.6, 82), (385, 308.6, 114)),
    ("后舱门防滑踏区", (-146, -66, 1.7), (-104, 66, 2.2)),
    ("前舱门防滑踏区", (352, -66, 1.6), (394, 66, 2.1)),
    ("厨房前踏垫", (-125, -186, 1.7), (5, -148, 2.2)),
    ("铺位前踏垫", (190, -170, 1.6), (334, -134, 2.1)),
    ("甲板紧固件", (-64, 70, 1.6), (174, 80, 1.9)),
    ("甲板紧固件", (-64, -130, 1.6), (174, -120, 1.9)),
    ("甲板紧固件", (186, 73, 1.6), (424, 81, 1.9)),
]
CAPTIONS = {"ceiling": "顶棚补了浅色衬板、分缝、格栅、检修盖、扶手和线槽", "door": "气闸内门补了观察窗、拉手、踢脚板和门框件",
            "wall": "右舷补了阅读灯造型和维护口", "deck": "甲板补了紧固件、防滑踏区和踏垫"}
ZONE = {"顶棚": "ceiling", "过道": "ceiling", "回风": "ceiling", "检修": "ceiling", "线槽": "ceiling", "压条": "ceiling",
        "门扇": "door", "状态": "door", "门框": "door", "门槛": "door", "阅读": "wall", "维护": "wall",
        "后舱": "deck", "前舱": "deck", "厨房": "deck", "铺位": "deck", "甲板": "deck"}


def main():
    table, out, width, height = sys.argv[sys.argv.index("--") + 1:]
    width, height = int(width), int(height)
    views = json.loads(Path(table).read_text(encoding="utf-8"))["frames"]
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    doc = {}
    for name, view in views.items():
        eye, aim = np.array(view["eye"], dtype="f8"), np.array(view["aim"], dtype="f8")
        f = (aim - eye) / np.linalg.norm(aim - eye)
        r = np.cross([0, 0, 1.0], f)                    # ship frame is left-handed: right = up x forward
        r /= np.linalg.norm(r)
        u = np.cross(f, r)
        k = math.tan(math.radians(view["fov"]) / 2)
        passable = set(view.get("openDoors", []))

        def reaches(point):
            origin = Vector((eye[0], -eye[1], eye[2]))
            target = Vector((point[0], -point[1], point[2]))
            d = target - origin
            length = d.length
            d.normalize()
            done = 0.0
            for _ in range(30):
                hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, d, distance=length - done - 0.3)
                if not hit:
                    return True
                if obj.get("ship_pose_leaf") in passable or (obj.active_material and obj.active_material.name.startswith("label_")):
                    step = (p - origin).length + 0.05
                    done += step
                    origin = origin + d * step
                    continue
                return False
            return False

        marks, zones = [], []
        for label, lo, hi in FEATURES:
            pts = np.array([[x, y, z] for x in np.linspace(lo[0], hi[0], 5) for y in np.linspace(lo[1], hi[1], 5)
                            for z in np.linspace(lo[2], hi[2], 2)])
            rel = pts - eye
            depth = rel @ f
            if depth.min() < 5:
                continue
            px = width / 2 * (1 + (rel @ r) / depth / k)
            py = height / 2 - (rel @ u) / depth / k * width / 2
            seen = np.array([reaches(p) for p in pts])
            inside = (px > 0) & (px < width) & (py > 0) & (py < height)
            good = seen & inside
            if good.sum() < max(8, len(pts) * 0.25):
                continue
            x0, x1, y0, y1 = px[good].min(), px[good].max(), py[good].min(), py[good].max()
            if max(x1 - x0, y1 - y0) < 26:
                continue
            marks.append(dict(label=label, cx=round(float(x0 + x1) / 2, 1), cy=round(float(y0 + y1) / 2, 1),
                              rx=round(float(x1 - x0) / 2 + 14, 1), ry=round(float(y1 - y0) / 2 + 14, 1),
                              seenShare=round(float(good.mean()), 2)))
            zone = ZONE[label[:2]]
            if zone not in zones:
                zones.append(zone)
        caption = "；".join(CAPTIONS[z] for z in zones) + "。" if zones else "本机位看不到改动处。"
        doc[name] = dict(caption=caption, marks=marks)
        print("MARKS", name, len(marks), [m["label"] for m in marks])
    Path(out).write_text(json.dumps(dict(size=[width, height], note="author annotation for the comparison sheets", frames=doc),
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("MARKS DONE")


main()
