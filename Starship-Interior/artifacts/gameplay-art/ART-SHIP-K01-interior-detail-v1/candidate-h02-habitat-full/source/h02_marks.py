"""Where the H02 changes fall in each frame: renders/marks.json for the comparison sheets.

blender K01-HAB-H02.blend --background --python h02_marks.py -- <cameras.json> <out.json> <width> <height>
A feature is a box in ship cm. It is marked in a frame when rays from the eye reach at least a quarter of
its sample points before anything else (leaves listed in openDoors, labels and the client keep-out boxes are
passed through) and its outline falls inside the picture. Labels are for the author's comparison sheets
only; nothing is written on the parts.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

FEATURES = [  # zone, label, box min, box max (ship cm)
    ("ceiling", "顶棚衬板与分缝", (40, 90, 254.4), (224, 290, 254.6)),
    ("ceiling", "顶棚衬板与分缝", (-126, -188, 254.4), (40, -90, 254.6)),
    ("ceiling", "过道衬板", (153, -82, 254.4), (197, 82, 254.6)),
    ("ceiling", "过道衬板", (-142, -82, 254.4), (-53, 82, 254.6)),
    ("ceiling", "星图留口收边", (144, -293, 254.0), (289, -148, 254.5)),
    ("ceiling", "回风格栅", (54, 124, 252.9), (116, 150, 254.5)),
    ("ceiling", "回风格栅", (328, -150, 252.9), (390, -124, 254.5)),
    ("ceiling", "检修盖", (244.5, 121, 253.7), (288.5, 153, 254.5)),
    ("ceiling", "检修盖", (-107, -153, 253.7), (-63, -121, 254.5)),
    ("ceiling", "筒灯座", (93, -147, 253.3), (107, -133, 254.5)),
    ("ceiling", "顶棚扶手", (-110, 102, 247.4), (110, 106, 254.5)),
    ("ceiling", "线槽", (130, -107, 252.2), (310, -101, 254.5)),
    ("ceiling", "线槽", (-140, -107, 252.2), (40, -101, 254.5)),
    ("ceiling", "灯盘引线管", (94, -102, 252.0), (106, -79, 254.5)),
    ("ceiling", "灯盘引线管", (244, -102, 252.0), (256, -79, 254.5)),
    ("ceiling", "烟感", (-96, -6, 251.5), (-84, 6, 254.5)),
    ("ceiling", "烟感", (169, -6, 251.5), (181, 6, 254.5)),
    ("ceiling", "广播喇叭", (-93, 142, 253.7), (-77, 158, 254.5)),
    ("ceiling", "广播喇叭", (165, -126, 253.7), (181, -110, 254.5)),
    ("ceiling", "灯盘固定螺钉", (-48, -76, 250.8), (148, -72, 251.0)),
    ("ceiling", "灯盘固定螺钉", (202, 72, 250.8), (398, 76, 251.0)),
    ("ceiling", "压条", (130, 188, 254.0), (310, 192, 254.5)),
    ("ceiling", "门龛顶检修盖、烟感与喷头", (-66, 267, 272.8), (63, 299, 276)),
    ("cove", "拱腋送风口", (240, 299, 249), (390, 307, 254)),
    ("cove", "拱腋送风口", (-113, -307, 249), (113, -299, 254)),
    ("cove", "横轨吊件", (-78, 314, 255), (78, 320, 268)),
    ("port band", "左舷上沿线槽", (-184, -321, 231), (72, -317, 239)),
    ("port band", "左舷上沿线槽", (90, -321, 231), (390, -317, 239)),
    ("aft bulkhead", "灭火器", (-190.8, -140, 62), (-177.8, -124, 113)),
    ("aft bulkhead", "对讲与门控面板", (-190.8, -117, 130), (-189.8, -105, 148)),
    ("aft bulkhead", "应急手电", (-190.8, -135, 142), (-185.5, -129, 163)),
    ("aft bulkhead", "扶手", (-190.8, -111, 85), (-185.4, -107, 125)),
    ("aft bulkhead", "扶手", (-190.8, 107, 85), (-185.4, 111, 125)),
    ("aft bulkhead", "急救箱", (-190.8, 122.6, 130), (-181.2, 157.4, 154)),
    ("aft bulkhead", "应急呼吸器盒", (-190.8, 125.6, 77), (-180.1, 154.4, 107)),
    ("aft bulkhead", "门柱护板", (-187.5, 91.8, 6.5), (-187.1, 98.2, 116.5)),
    ("aft bulkhead", "门柱护板", (-187.5, -98.2, 6.5), (-187.1, -91.8, 116.5)),
    ("aft bulkhead", "分缝压条", (-190.8, -158, 198.8), (-190.4, -102, 201.2)),
    ("aft bulkhead", "分缝压条", (-190.8, 110, 198.8), (-190.4, 166, 201.2)),
    ("forward bulkhead", "扶手", (401, -108, 85), (406.5, -104, 125)),
    ("forward bulkhead", "扶手", (401, 104, 85), (406.5, 108, 125)),
    ("forward bulkhead", "对讲与门控面板", (405.5, -118, 130), (406.5, -106, 148)),
    ("forward bulkhead", "踢脚板", (406, -151, 5), (406.5, -101, 30)),
    ("forward bulkhead", "踢脚板", (406, 101, 5), (406.5, 151, 30)),
    ("forward bulkhead", "应急器材柜", (397.5, 113.6, 120), (406.5, 154.4, 172)),
    ("forward bulkhead", "挂衣钩", (400.6, 154, 175.5), (406.5, 198, 180.5)),
    ("forward bulkhead", "应急手电", (401.2, 163.4, 117.6), (406.5, 168.6, 138.4)),
    ("forward bulkhead", "分缝压条", (406, -199, 212.3), (406.5, -103, 214.7)),
    ("forward bulkhead", "分缝压条", (406, 102, 212.3), (406.5, 198, 214.7)),
    ("forward bulkhead", "分缝压条", (406, 102, 56.8), (406.5, 198, 59.2)),
    ("airlock door", "门扇观察窗", (-58, 326.2, 147), (58, 327, 173)),
    ("airlock door", "门扇拉手", (-16, 326.3, 100), (16, 327, 126)),
    ("airlock door", "门扇踢脚板", (-86, 326.6, 5), (86, 327, 32)),
    ("airlock door", "状态指示位与控制板", (96.5, 320.1, 108), (106.5, 321, 166)),
    ("airlock door", "门框压条、饰带与护角", (-112, 319.9, 2.4), (-90, 321, 200)),
    ("airlock door", "门框扶手", (-104, 315.6, 100), (-100, 321, 140)),
    ("airlock door", "门槛踏板", (-88, 311, 1.7), (88, 320.6, 2.2)),
    ("deck", "后舱门防滑踏区", (-146, -66, 1.7), (-104, 66, 2.2)),
    ("deck", "前舱门防滑踏区", (352, -66, 1.6), (394, 66, 2.1)),
    ("deck", "厨房前踏垫", (-125, -159, 1.7), (5, -133, 2.2)),
    ("deck", "铺位旁踏垫", (197, -160.5, 1.6), (327, -134.5, 2.1)),
    ("deck", "甲板紧固件", (-64, 70, 1.6), (174, 80, 1.9)),
    ("deck", "甲板紧固件", (-64, -130, 1.6), (174, -120, 1.9)),
    ("deck", "甲板紧固件", (186, 73, 1.6), (424, 81, 1.9)),
]
CAPTIONS = {"ceiling": "顶棚补了衬板分缝、格栅、检修盖、烟感、喷头、扶手、线槽和灯盘引线", "cove": "拱腋补了送风口和横轨吊件",
            "port band": "左舷家具上沿补了线槽", "aft bulkhead": "后舱壁补了灭火器、急救箱、呼吸器盒、手电、面板、扶手和护板",
            "forward bulkhead": "前舱壁补了器材柜、挂钩、手电、面板、扶手、踢脚板和压条",
            "airlock door": "气闸内门补了观察窗、拉手、踢脚板、门框件和扶手", "deck": "甲板补了紧固件、防滑踏区和踏垫"}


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
            for _ in range(40):
                hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, d, distance=length - done - 0.3)
                if not hit:
                    return True
                if (obj.get("ship_pose_leaf") in passable or obj.get("client_keep_out")
                        or (obj.active_material and obj.active_material.name.startswith("label_"))):
                    step = (p - origin).length + 0.05
                    done += step
                    origin = origin + d * step
                    continue
                return False
            return False

        marks, zones = [], []
        for zone, label, lo, hi in FEATURES:
            pts = np.array([[x, y, z] for x in np.linspace(lo[0], hi[0], 5) for y in np.linspace(lo[1], hi[1], 5)
                            for z in np.linspace(lo[2], hi[2], 3)])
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
            if max(x1 - x0, y1 - y0) < 22:
                continue
            marks.append(dict(label=label, zone=zone, cx=round(float(x0 + x1) / 2, 1), cy=round(float(y0 + y1) / 2, 1),
                              rx=round(float(x1 - x0) / 2 + 12, 1), ry=round(float(y1 - y0) / 2 + 12, 1),
                              seenShare=round(float(good.mean()), 2)))
            if zone not in zones:
                zones.append(zone)
        caption = "；".join(CAPTIONS[z] for z in zones) + "。" if zones else "本机位看不到改动处。"
        doc[name] = dict(caption=caption, marks=marks)
        print("MARKS", name, len(marks))
    Path(out).write_text(json.dumps(dict(size=[width, height], note="author annotation for the comparison sheets", frames=doc),
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("MARKS DONE")


main()
