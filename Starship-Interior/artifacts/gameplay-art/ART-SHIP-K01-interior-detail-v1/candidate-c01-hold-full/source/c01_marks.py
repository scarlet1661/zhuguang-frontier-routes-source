"""Where the C01 changes fall in each frame: renders/marks.json for the comparison sheets.

blender K01-HOLD-C01.blend --background --python c01_marks.py -- <cameras.json> <changes.json> <out.json> <width> <height>
A feature is the box of one new part (changes.json). It is marked in a frame when rays from the eye reach at least a
quarter of its sample points before anything else and its outline falls inside the picture. In "empty" frames the
cargo stand-ins and the crate-borne parts are not there: rays pass through them and crate-borne parts are not marked.
Labels and the client keep-out boxes are passed through. Labels are for the author's comparison sheets only; nothing
is written on the parts.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

STAND, CARGO = "C01 stand-in |", "C01 | crate-borne securing |"
LABELS = [  # first match on the object name wins
    ("downlight housing", "筒灯座"), ("light tray cover joint strip", "灯盘盖板压条"), ("light tray cover fasteners", "灯盘盖板紧固件"),
    ("fastener row", "衬板紧固件"), ("rub rail", "防撞条"), ("vertical lashing track", "肋位系固轨"), ("lashing track", "系固轨"),
    ("tie-down ring on the rib", "系固环"), ("bay tie-down ring", "系固环"), ("return-air grille", "回风格栅"),
    ("data plate holder", "铭牌位（留空）"), ("frame rib", "肋位"), ("riser clip", "立管管卡"), ("cove pipes", "管路接长与穿舱法兰"),
    ("beam", "顶棚肋梁"), ("pad-eye", "吊点"), ("smoke detector", "烟感位"), ("diffuser", "送风口"), ("stringer", "纵桁"),
    ("service cover", "检修盖"), ("raceway", "线槽"), ("closing plate", "舱壁上沿封板"), ("rail end cap", "系固轨端盖"),
    ("scuff strip", "台座防磨条"), ("front tie-down eye", "系固眼"), ("rear tie-down ring", "轨上系固环"), ("entry wear plate", "入位磨损板"),
    ("end stop", "止挡与锁销"), ("cable protector", "终端过线护板"), ("anchor bolts", "地脚螺栓"), ("floor support frame", "机组落地支架"),
    ("refrigerant lines", "制冷管与穿板件"), ("pull handle", "检修门拉手"), ("hinges", "检修门铰链"), ("architrave", "门框压条"),
    ("grab handle", "扶手"), ("fixing strip", "门楣压条"), ("joint cover strip", "分缝压条"), ("kick plate", "踢脚板"),
    ("post guard", "门柱护板"), ("extinguisher", "灭火器"), ("control plate", "对讲与门控面板"), ("strap rack", "绑带挂架"),
    ("placard", "告示框（留空）"), ("first aid", "急救箱"), ("breather", "应急呼吸器盒"), ("net roll", "货网卷"),
    ("rolled cargo net", "货网卷"), ("locker", "系固器材柜"), ("pallet side lock", "托盘侧锁（随货）"), ("edge protector", "护角（随货）"),
    ("ratchet lashing", "棘轮绑带（随货）"),
]
CAPTIONS = {
    "port wall": "左舷侧壁补了肋位、衬板紧固件、防撞条、系固轨和系固环、回风格栅、立管管卡", "starboard wall": "右舷侧壁补了同一套",
    "ceiling": "顶棚补了肋梁、吊点、纵桁、送风口、烟感位、检修盖、筒灯座、灯盘盖板压条和灯盘之间的线槽", "aft bulkhead": "后舱壁补了上沿封板、踢脚板、压条和应急、系固器材",
    "deck and slots": "台座和货位补了系固眼、轨上系固环、止挡锁销、入位磨损板、轨端盖和防磨条", "cargo terminal": "货舱终端补了地脚螺栓和过线护板",
    "cold-chain unit": "冷链机组补了落地支架、制冷管、检修门拉手和铰链", "aft door": "维修区门补了门框压条、扶手、门柱护板",
    "forward door": "生活区门补了门框压条、扶手、门柱护板", "forward bulkhead": "前舱壁补了器材柜、面板、灭火器、绑带挂架、踢脚板和压条",
    "crate-borne securing": "随货的系固件：每排货箱一条棘轮绑带加两个护角，每个托盘四个侧锁",
}


def label_of(name):
    for key, text in LABELS:
        if key in name:
            return text
    raise ValueError(("No label for", name))


def main():
    table, changes, out, width, height = sys.argv[sys.argv.index("--") + 1:]
    width, height = int(width), int(height)
    views = json.loads(Path(table).read_text(encoding="utf-8"))["frames"]
    rows = json.loads(Path(changes).read_text(encoding="utf-8"))["changes"]
    features = [(r["zone"], label_of(r["object"]), r["boundsMin"], r["boundsMax"], r["object"]) for r in rows]
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    doc = {}
    for name, view in views.items():
        eye, aim = np.array(view["eye"], dtype="f8"), np.array(view["aim"], dtype="f8")
        f = (aim - eye) / np.linalg.norm(aim - eye)
        r = np.cross([0, 0, 1.0], f)                    # ship frame is left-handed: right = up x forward
        r /= np.linalg.norm(r)
        u = np.cross(f, r)
        k = math.tan(math.radians(view["fov"]) / 2)
        empty = view.get("load", "empty") == "empty"

        def reaches(point, own):
            origin = Vector((eye[0], -eye[1], eye[2]))
            target = Vector((point[0], -point[1], point[2]))
            d = target - origin
            length = d.length
            d.normalize()
            done = 0.0
            for _ in range(60):
                hit, p, _, _, obj, _ = scene.ray_cast(graph, origin, d, distance=length - done - 0.3)
                if not hit or obj.name == own:
                    return True
                if (obj.get("client_keep_out") or (empty and obj.name.startswith((STAND, CARGO)))
                        or (obj.active_material and obj.active_material.name.startswith("label_"))):
                    step = (p - origin).length + 0.05
                    done += step
                    origin = origin + d * step
                    continue
                return False
            return False

        marks, zones = [], []
        for zone, label, lo, hi, own in features:
            if empty and own.startswith(CARGO):
                continue
            pts = np.array([[x, y, z] for x in np.linspace(lo[0], hi[0], 5) for y in np.linspace(lo[1], hi[1], 5)
                            for z in np.linspace(lo[2], hi[2], 3)])
            rel = pts - eye
            depth = rel @ f
            if depth.min() < 5:
                continue
            px = width / 2 * (1 + (rel @ r) / depth / k)
            py = height / 2 - (rel @ u) / depth / k * width / 2
            inside = (px > 0) & (px < width) & (py > 0) & (py < height)
            if inside.sum() < len(pts) * 0.25:
                continue
            seen = np.array([bool(i) and reaches(p, own) for p, i in zip(pts, inside)])
            good = seen & inside
            if good.sum() < max(8, len(pts) * 0.25):
                continue
            x0, x1, y0, y1 = px[good].min(), px[good].max(), py[good].min(), py[good].max()
            if max(x1 - x0, y1 - y0) < 22:
                continue
            marks.append(dict(label=label, zone=zone, cx=round(float(x0 + x1) / 2, 1), cy=round(float(y0 + y1) / 2, 1),
                              rx=round(float(x1 - x0) / 2 + 12, 1), ry=round(float(y1 - y0) / 2 + 12, 1),
                              seenShare=round(float(good.mean()), 2), part=own))
            if zone not in zones:
                zones.append(zone)
        zones.sort(key=lambda z: z != "crate-borne securing")        # the securing leads in the frames that show cargo
        caption = "；".join(CAPTIONS[z] for z in zones) + "。" if zones else "本机位看不到改动处。"
        doc[name] = dict(load=view.get("load", "empty"), caption=caption, zones=zones, marks=marks)
        print("MARKS", name, len(marks), flush=True)
    Path(out).write_text(json.dumps(dict(size=[width, height], note="author annotation for the comparison sheets", frames=doc),
                                    ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("MARKS DONE")


main()
