"""Draws the cut sections from section/meshes.npz (written by ceil_sight.py): light trough at X 300, downlight at Y -140.

python ceil_section_draw.py <package dir>          (system Python with numpy and Pillow; no Blender)

Every line is where the cutting plane meets a triangle of the named object, at true scale (60 px per cm).
Writes renders/section/section-trough.png and section-downlight.png, before on the left and after on the right.
"""
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = 60
PAD = 70
FONT = "C:/Windows/Fonts/msyh.ttc"
OLD, GONE = (150, 150, 150), (214, 90, 60)
NEW = {"body": (40, 110, 200), "reflector bead": (20, 150, 110), "diffuser": (225, 160, 0), "can": (40, 110, 200), "trim ring": (170, 60, 170), "glare baffle": (20, 150, 110), "lens": (225, 160, 0), "flange fixings": (90, 90, 90)}
LAMP = (240, 120, 0)


def cut(v, t, k, at):
    """Segments where the plane coordinate k == at meets the triangles; returned in the two other coordinates."""
    out = []
    d = v[:, k] - at
    for tri in t:
        pts = []
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if (d[a] < 0) != (d[b] < 0):
                f = d[a] / (d[a] - d[b])
                pts.append(v[a] + (v[b] - v[a]) * f)
        if len(pts) == 2:
            out.append((pts[0], pts[1]))
    return out


def colour(name, state):
    if name.startswith("H20 |"):
        part = name.split(" | ")[2].split(",")[0]
        return NEW.get(part, (40, 110, 200)), 3
    if name.startswith("H24 | Light trough") or "downlight fitting" in name:
        return GONE, 3
    if "HabitatMesh" in name:
        return LAMP, 4
    return OLD, 2


def main():
    package = Path(sys.argv[1]).resolve()
    info = json.loads((package / "section/meshes.json").read_text(encoding="utf8"))
    data = np.load(package / "section/meshes.npz")
    opt = {g: json.loads((package / f"changes-h20-{g}.json").read_text(encoding="utf8"))["optics"] for g in ("troughs", "downlight")}
    big, small = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 19)
    (package / "renders/section").mkdir(parents=True, exist_ok=True)
    notes = {
        "trough": ("灯槽截面，X 300 处横切（前段右舷一条；四条同截面，入口灯同截面只是座面高 1.20）。横轴 Y，纵轴 Z，厘米", [
            "改前（红）：H24 遮光框贴在顶板下，扩散板下表面 Z 248.95，离框口只退 0.25",
            "改后：蓝 = 灯槽体（座在原厂边框底面 Z 250.20，薄唇 0.12 厚、0.5 高，口沿 Z 247.60）",
            "绿 = 斜面压条（压住扩散板侧缘）   黄 = 扩散板 Z 249.45–249.70   橙 = 原生灯面 Z 249.80（没动）",
            "口沿到扩散板退 1.85，到原生灯面退 2.20；灯面净开口 Y 59.25–64.75 全部保留",
        ]),
        "downlight": ("下照灯截面，Y -140 处切开（轴线 X 100）。横轴 X，纵轴 Z，厘米", [
            "改前（红）：一片平环加三颗螺钉，贴在衬板下 Z 253.24–254.50",
            "改后：蓝 = 灯筒（法兰直径 14.0，贴衬板 Z 254.50）  紫 = 薄压圈 0.18 厚  绿 = 四级阶梯消眩圈  黄 = 透镜 Z 254.06–254.16",
            "最低点 Z 252.32，比旁边线槽底（252.20）高 0.12；客户端灯位 Z 240 在它下方 12.32，没动",
        ]),
    }
    for key, spec in info["slices"].items():
        k = "xyz".index(spec["axis"])
        hor = 1 if spec["axis"] == "x" else 0
        u0, u1, z0, z1 = spec["window"]
        w, h = int((u1 - u0) * S), int((z1 - z0) * S)
        title, lines = notes[key]
        sheet = Image.new("RGB", (2 * w + 3 * PAD, h + 3 * PAD + 34 * len(lines) + 40), "white")
        draw = ImageDraw.Draw(sheet)
        draw.text((PAD, 14), title, fill="black", font=big)
        for col, state in enumerate(("before", "after")):
            ox, oy = PAD + col * (w + PAD), PAD + 40
            px = lambda u, z: (ox + (u - u0) * S, oy + (z1 - z) * S)
            draw.rectangle([ox, oy, ox + w, oy + h], outline=(200, 200, 200))
            for g in np.arange(np.ceil(u0), u1 + 1e-6, 1.0):
                draw.line([px(g, z0), px(g, z1)], fill=(238, 238, 238))
                if int(g) % 2 == 0:
                    draw.text((px(g, z0)[0] - 12, oy + h + 4), f"{g:g}", fill=(120, 120, 120), font=small)
            for g in np.arange(np.ceil(z0), z1 + 1e-6, 1.0):
                draw.line([px(u0, g), px(u1, g)], fill=(238, 238, 238))
                draw.text((ox - 44, px(u0, g)[1] - 12), f"{g:g}", fill=(120, 120, 120), font=small)
            draw.text((ox + 8, oy + 6), "改前" if state == "before" else "改后", fill="black", font=big)
            for row in info["meshes"]:
                if row["slice"] != key or row["state"] != state:
                    continue
                c, wide = colour(row["object"], state)
                for a, b in cut(data[row["key"] + "_v"], data[row["key"] + "_t"], k, spec["at"]):
                    if max(a[hor], b[hor]) < u0 or min(a[hor], b[hor]) > u1 or max(a[2], b[2]) < z0 or min(a[2], b[2]) > z1:
                        continue
                    p, q = px(np.clip(a[hor], u0, u1), np.clip(a[2], z0, z1)), px(np.clip(b[hor], u0, u1), np.clip(b[2], z0, z1))
                    draw.line([p, q], fill=c, width=wide)
            if key == "trough" and state == "after":
                o = opt["troughs"]["forward tray, starboard"]
                lip, face = o["lowestZ"], o["lampFace"]["z"]
                x = px(69.4, 0)[0]
                draw.line([(x, px(0, lip)[1]), (x, px(0, face)[1])], fill="black", width=2)
                for z in (lip, face):
                    draw.line([(x - 8, px(0, z)[1]), (x + 8, px(0, z)[1])], fill="black", width=2)
                draw.text((x + 10, px(0, (lip + face) / 2)[1] - 12), f"退距 {face - lip:.2f}", fill="black", font=small)
                draw.text((px(54.2, 0)[0], px(0, lip)[1] + 6), f"口沿 Z {lip:.2f}", fill="black", font=small)
            if key == "downlight" and state == "after":
                o = opt["downlight"]
                draw.text((px(92.0, 0)[0], px(0, o["lowestZ"])[1] + 6), f"最低 Z {o['lowestZ']:.2f}", fill="black", font=small)
        y = PAD + 40 + h + 44
        for line in lines:
            draw.text((PAD, y), line, fill="black", font=small)
            y += 34
        sheet.save(package / f"renders/section/section-{key}.png", optimize=True)
        print("SECTION", key, sheet.size)


if __name__ == "__main__":
    main()
