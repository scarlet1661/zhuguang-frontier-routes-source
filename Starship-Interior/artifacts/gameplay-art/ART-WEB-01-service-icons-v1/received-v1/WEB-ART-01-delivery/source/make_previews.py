#!/usr/bin/env python3
"""WEB-ART-01 预览板（在 export.js 之后运行）

依赖：Python 3.10+、Pillow；板上中文标签使用环境已有的 Noto Sans CJK（不打包字体，
找不到时退回 Pillow 默认字体，只影响板上说明，不影响图标）。
运行（成果根目录）：python3 source/make_previews.py
输出：preview/contact-sheet.png  preview/states.png
图标像素一律 1:1 贴入（仅“16px 放大”区为最近邻放大，已在板上注明）。
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
B = json.loads((ROOT / "bindings.json").read_text(encoding="utf-8"))
ICONS = [(i["id"], i["label"], i.get("priority", "")) for i in B["icons"]]
SIZES = [16, 24, 32, 48, 64]
PAL = {"Text": "#E9EFED", "Secondary": "#A7B6B8", "Disabled": "#56686C", "Amber": "#FFB547",
       "Rule": "#2A393E", "Panel": "#131C1F", "PanelEnd": "#0C1315", "Selected": "#252622"}
FONT_PATHS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
              "/System/Library/Fonts/PingFang.ttc", "C:/Windows/Fonts/msyh.ttc"]
NOTE = "CPU 预览 · 非游戏实拍：云端按 1:1 像素合成，着色色值取自 task.json"


def font(px):
    for p in FONT_PATHS:
        if Path(p).exists():
            return ImageFont.truetype(p, px)
    return ImageFont.load_default()


def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def glyph(icon_id, size):
    return Image.open(ROOT / "textures" / str(size) / f"{icon_id}.png").convert("RGBA")


def tinted(icon_id, size, tint):
    g = glyph(icon_id, size)
    layer = Image.new("RGBA", g.size, rgb(tint) + (0,))
    layer.putalpha(g.getchannel("A"))
    return layer


def paste(canvas, icon_id, size, tint, xy):
    canvas.alpha_composite(tinted(icon_id, size, tint), dest=xy)


def contact_sheet():
    f13, f15, f18 = font(13), font(15), font(18)
    colx = [250, 300, 360, 430, 520]
    row_h, top = 76, 96
    rows_h = row_h * len(ICONS)
    strip_top = top + rows_h + 40
    W, H = 760, strip_top + 300
    im = Image.new("RGBA", (W, H), rgb(PAL["Panel"]) + (255,))
    d = ImageDraw.Draw(im)
    d.text((20, 16), "WEB-ART-01 靠港功能图标 · 对照板（1:1 像素）", font=f18, fill=rgb(PAL["Text"]))
    d.text((20, 44), NOTE, font=f13, fill=rgb(PAL["Secondary"]))
    for x, s in zip(colx, SIZES):
        d.text((x, 70), f"{s}px", font=f13, fill=rgb(PAL["Secondary"]))
    for r, (iid, label, pri) in enumerate(ICONS):
        y = top + r * row_h
        d.line([(20, y - 6), (W - 20, y - 6)], fill=rgb(PAL["Rule"]))
        tag = "（备用）" if pri == "backup" else ""
        d.text((20, y + 6), label + tag, font=f15, fill=rgb(PAL["Text"]))
        d.text((20, y + 30), iid, font=f13, fill=rgb(PAL["Secondary"]))
        for x, s in zip(colx, SIZES):
            paste(im, iid, s, PAL["Secondary"], (x, y + (64 - s) // 2))
        # 16px 最近邻 3× 放大，便于看清像素
        z = tinted(iid, 16, PAL["Secondary"]).resize((48, 48), Image.NEAREST)
        d.rectangle([614, y + 7, 614 + 49, y + 7 + 49], outline=rgb(PAL["Rule"]))
        im.alpha_composite(z, dest=(615, y + 8))
    d.text((604, 70), "16px 放大3×", font=f13, fill=rgb(PAL["Secondary"]))
    # 无文字图标行：分可分性自检
    y = strip_top
    d.line([(20, y - 14), (W - 20, y - 14)], fill=rgb(PAL["Rule"]))
    d.text((20, y - 6), "无文字行（先遮住名称比较轮廓）", font=f13, fill=rgb(PAL["Secondary"]))
    for k, (s, bg, tint) in enumerate([(16, PAL["Panel"], PAL["Secondary"]), (24, PAL["Panel"], PAL["Secondary"]),
                                       (16, PAL["Selected"], PAL["Text"]), (24, PAL["PanelEnd"], PAL["Disabled"]),
                                       (32, PAL["Panel"], PAL["Secondary"])]):
        yy = y + 22 + k * 52
        d.rectangle([20, yy - 6, 20 + len(ICONS) * (s + 18) + 12, yy + s + 6], fill=rgb(bg))
        for n, (iid, _, _) in enumerate(ICONS):
            paste(im, iid, s, tint, (26 + n * (s + 18), yy))
    return im


def states():
    # 模拟现有左栏行：24 逻辑单位槽 + 19px 文字（1080）与 16px + 13px（约 720），状态仍由行底色/琥珀边表达
    f13, f18 = font(13), font(18)
    modes = [("正常", PAL["Secondary"], PAL["Panel"], False),
             ("选中", PAL["Text"], PAL["Selected"], True),
             ("禁用", PAL["Disabled"], PAL["Panel"], False)]
    col_w, row_h, top = 300, 44, 100
    W = 40 + col_w * 3 + 210
    H = top + row_h * len(ICONS) + 40
    im = Image.new("RGBA", (W, H), rgb(PAL["PanelEnd"]) + (255,))
    d = ImageDraw.Draw(im)
    d.text((20, 14), "WEB-ART-01 状态预览：图标只换色，状态由原有行底色与琥珀边负责", font=f18, fill=rgb(PAL["Text"]))
    d.text((20, 42), NOTE + "；行内文字为现有入口名，未改动", font=f13, fill=rgb(PAL["Secondary"]))
    for c, (name, tint, bg, sel) in enumerate(modes):
        d.text((20 + c * col_w, 72), f"{name}  {tint}", font=f13, fill=rgb(PAL["Secondary"]))
    d.text((20 + 3 * col_w, 72), "约720：16px+13px", font=f13, fill=rgb(PAL["Secondary"]))
    for r, (iid, label, _) in enumerate(ICONS):
        y = top + r * row_h
        for c, (name, tint, bg, sel) in enumerate(modes):
            x = 20 + c * col_w
            d.rectangle([x, y, x + col_w - 30, y + 36], fill=rgb(bg))
            if sel:
                d.rectangle([x, y, x + 2, y + 36], fill=rgb(PAL["Amber"]))
            paste(im, iid, 24, tint, (x + 12, y + 6))
            d.text((x + 46, y + 6), label, font=font(19), fill=rgb(tint))
        x = 20 + 3 * col_w
        d.rectangle([x, y + 4, x + 180, y + 30], fill=rgb(PAL["Panel"]))
        paste(im, iid, 16, PAL["Secondary"], (x + 8, y + 9))
        d.text((x + 32, y + 8), label, font=f13, fill=rgb(PAL["Secondary"]))
    return im


if __name__ == "__main__":
    (ROOT / "preview").mkdir(exist_ok=True)
    contact_sheet().convert("RGB").save(ROOT / "preview" / "contact-sheet.png")
    states().convert("RGB").save(ROOT / "preview" / "states.png")
    print("preview/contact-sheet.png preview/states.png")
