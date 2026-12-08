# r2 (MAIN-192 text revision): only the footer / overview wording changed here - batch forecast vs first-unit reference, CPU-estimate positions,
# Codex-implemented failure state; the drawing code is the r1 code.
# ART-GP-TRADE-01 (Claude, MAIN-191): CPU layout sample of the EXISTING 贸易 tab at 青禾 - information hierarchy only. Renders the editable
# spec trade_states.json (current MAIN-191 code text vs proposed re-ordering / sizing / colouring of the same widgets) with the shipped HUD
# brushes (freight-art-v132), the shipped gameplay goods icons (ART-GP-002, 64 px source of GameplayIcons152) and HarmonyOS Sans SC.
# Slate metrics copied from WayfarerClientHUD.cpp: detail panel 440 wide, MaxDesiredHeight 650, 'panel' border padding 16, Line / IconLine
# padding (0,4), icon 24 + 8 gap, button content padding (12,8), action rows Padding(2), tab buttons (3,6) with icon 20 + label 15.
# Font px = Slate size x 4/3 (96 dpi), line height 1.172 em - the same conversion as the v132 HUD boards. No GPU, no window, no engine.
#   previews/<state>-current.png, <state>-proposed.png : same-size (1 px = 1 Slate unit at 1080p) viewport crops, max 650 high
#   boards/TRADE-01-<state>.png                       : current vs proposed full length at 1.5x, 650 fold, numbered notes, toast
#   boards/TRADE-01-overview.png                      : three proposed viewports, HUD zones, estimate vs realized (evidence ledger)
#   data/trade-layout.json                            : measured positions, plain texts, dynamic fields, colours, sizes
# Usage: python trade_layout.py <trade_states.json> <freight-art-v132 staging/hud> <ART-GP-002 icons/64> <HarmonyOS_Sans_SC dir> <out dir>
import sys, os, json, re
from PIL import Image, ImageDraw, ImageFont
SPEC, HUD, GICON, FONTDIR, OUT = sys.argv[1:6]
SP = json.load(open(SPEC, encoding="utf-8")); PANEL = SP["panel"]; PW, PAD, PMAX = PANEL["widthSlate"], PANEL["paddingSlate"], PANEL["maxHeightSlate"]; CW = PW - 2 * PAD
COL = {"text.primary": "#E8EFEC", "text.secondary": "#A9BCBA", "text.disabled": "#64777A", "text.onAccent": "#0B1A1E", "accent.teal": "#5ED3C5", "accent.amber": "#F0B45E",
       "state.warn": "#FF9A4D", "state.error": "#FF625A", "stroke": "#3F5D66", "stroke.soft": "#2A4048", "focus": "#9BE8DE"}     # sRGB of the v132 tokens
SHORT = {"s": "text.secondary", "a": "accent.amber", "w": "state.warn", "e": "state.error", "t": "accent.teal", "d": "text.disabled", "p": "text.primary"}
def rgb(k, a=255): h = COL[k]; return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), a)
FONTS = {w: os.path.join(FONTDIR, "HarmonyOS_Sans_SC_%s.ttf" % w.capitalize()) for w in ("regular", "medium", "bold")}
LH = 1.172
BR = {n: Image.open(os.path.join(HUD, "assets", "brushes", n + ".png")).convert("RGBA") for n in ("panel", "button_secondary", "button_primary", "button_disabled", "tab_selected", "toast", "accent_bar")}
IC = {n: Image.open(os.path.join(HUD, "assets", "icons", "48", n + ".png")).convert("RGBA") for n in ("route", "contract", "trade", "upgrade", "ledger", "warning", "error", "info")}
GOOD = {k: Image.open(os.path.join(GICON, "good_%s.png" % k)).convert("RGBA") for k, _ in SP["goods"]}
TABS = [("route", "航行"), ("contract", "委托"), ("trade", "贸易"), ("upgrade", "升级"), ("ledger", "账本")]
WORD = re.compile(r"[A-Za-z0-9.+\-−±%]")
def weight(size): return "bold" if size >= 26 else "medium" if size >= 18 else "regular"     # WayfarerClientHUD::Style
class Painter:
    def __init__(s, S, w, h=2600):
        s.S = S; s.im = Image.new("RGBA", (round(w * S), round(h * S)), (0, 0, 0, 0)); s.fonts = {}; s.marks = []; s.metrics = {}
    def F(s, size, w=None):
        w = w or weight(size); px = int(round(size * 4 / 3 * s.S))
        if (px, w) not in s.fonts: s.fonts[(px, w)] = ImageFont.truetype(FONTS[w], px)
        return s.fonts[(px, w)]
    def lh(s, size): return size * 4 / 3 * LH
    def nine(s, name, x, y, w, h, margin=.25):
        src = BR[name]; S = s.S; b = src.resize((max(1, round(src.width * S)), max(1, round(src.height * S))), Image.BILINEAR)
        W, H = max(1, round(w * S)), max(1, round(h * S)); mx, my = min(round(b.width * margin), W // 2), min(round(b.height * margin), H // 2)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); xs, ys = (0, mx, b.width - mx, b.width), (0, my, b.height - my, b.height); XD, YD = (0, mx, W - mx, W), (0, my, H - my, H)
        for i in range(3):
            for j in range(3):
                sw, sh, dw, dh = xs[i + 1] - xs[i], ys[j + 1] - ys[j], XD[i + 1] - XD[i], YD[j + 1] - YD[j]
                if sw > 0 and sh > 0 and dw > 0 and dh > 0: out.paste(b.crop((xs[i], ys[j], xs[i + 1], ys[j + 1])).resize((dw, dh), Image.BILINEAR), (XD[i], YD[j]))
        s.im.alpha_composite(out, (round(x * S), round(y * S)))
    def icon(s, img, x, y, size, color):
        ic = img.resize((max(1, round(size * s.S)),) * 2, Image.LANCZOS); t = Image.new("RGBA", ic.size, color[:3] + (0,)); t.putalpha(ic.getchannel("A").point(lambda v: v * color[3] // 255))
        s.im.alpha_composite(t, (round(x * s.S), round(y * s.S)))
    def glyphs(s, markup, base):
        out, col, stack, dyn, i = [], base, [], False, 0
        while i < len(markup):
            c = markup[i]
            if c == "{" and i + 2 < len(markup) and markup[i + 2] == "|": stack.append(col); col = SHORT[markup[i + 1]]; i += 3; continue
            if c == "}" and stack: col = stack.pop(); i += 1; continue
            if c in "⟨⟩": dyn = c == "⟨"; i += 1; continue
            out.append((c, col, dyn)); i += 1
        return out
    def wrap(s, gl, font, width):
        lines = [[]]
        for g in gl:
            if g[0] == "\n": lines.append([]); continue
            cur = lines[-1]
            if cur and font.getlength("".join(x[0] for x in cur) + g[0]) > width * s.S:
                k = len(cur)
                if WORD.match(g[0]):
                    while k > 0 and WORD.match(cur[k - 1][0]): k -= 1
                    if k == 0: k = len(cur)
                nxt = cur[k:]; del cur[k:]
                while nxt and nxt[0][0] == " ": nxt.pop(0)
                lines.append(nxt + ([] if g[0] == " " else [g]))
            else: cur.append(g)
        for i in range(1, len(lines)):                                       # no line starts with closing CJK punctuation
            while lines[i] and lines[i][0][0] in "。，、；：！？）」』" and len(lines[i - 1]) > 1: lines[i].insert(0, lines[i - 1].pop())
        return lines
    def text(s, x, y, width, markup, size, base="text.primary", w=None, draw=True):
        font = s.F(size, w); lines = s.wrap(s.glyphs(markup, base), font, width); lh = s.lh(size); asc, desc = font.getmetrics(); d = ImageDraw.Draw(s.im)
        if draw:
            for n, line in enumerate(lines):
                bx = x * s.S; by = (y + n * lh) * s.S + (lh * s.S - (asc + desc)) / 2 + asc; k = 0
                while k < len(line):
                    j = k
                    while j < len(line) and line[j][1:] == line[k][1:]: j += 1
                    run = "".join(g[0] for g in line[k:j]); d.text((bx, by), run, font=font, fill=rgb(line[k][1]), anchor="ls"); L = font.getlength(run)
                    if line[k][2]:
                        for xx in range(int(bx), int(bx + L), max(2, round(4 * s.S))): d.line([(xx, by + 3 * s.S), (min(xx + 2 * s.S, bx + L), by + 3 * s.S)], fill=rgb("focus", 200), width=max(1, round(s.S)))
                    bx += L; k = j
        return len(lines) * lh, len(lines)
    def mark(s, ann, y0, y1):
        if ann: s.marks.append((ann, y0, y1))
    # ---------------------------------------------------------------- widgets (Slate units, x / y = content-box origin)
    def button(s, x, y, w, text, state="normal"):
        h = 16 + s.lh(17); s.nine({"primary": "button_primary", "disabled": "button_disabled"}.get(state, "button_secondary"), x, y, w, h)
        s.text(x + 12, y + 8, w - 24, text, 17, {"primary": "text.onAccent", "disabled": "text.disabled"}.get(state, "text.primary")); return h
    def row(s, x, y, w, items, pad=2):
        n = len(items); sw = w / n; h = 0
        for i, (t, st) in enumerate(items): h = max(h, s.button(x + i * sw + pad, y + pad, sw - 2 * pad, t, st))
        return h + 2 * pad
    def tabs(s, x, y, w, sel="trade"):
        sw = w / 5; h = 6 + 20 + 3 + s.lh(15) + 6
        for i, (ic, label) in enumerate(TABS):
            bx = x + i * sw + 2; s.nine("tab_selected" if ic == sel else "button_secondary", bx, y + 2, sw - 4, h)
            s.icon(IC[ic], bx + (sw - 4 - 20) / 2, y + 2 + 6, 20, rgb("text.secondary")); f = s.F(15); tw = f.getlength(label) / s.S
            s.text(bx + (sw - 4 - tw) / 2, y + 2 + 6 + 20 + 3, sw, label, 15)
        return h + 4
    def iconline(s, x, y, w, img, tint, markup, size, base="text.primary"):
        s.icon(img, x, y + 4 + 1, 24, tint); th, n = s.text(x + 32, y + 4, w - 32, markup, size, base); return max(th, 25) + 8, n
    def items(s, x, y, w, items):
        for it in items:
            t, y0 = it["t"], y
            if t == "tabs": y += s.tabs(x, y, w)
            elif t == "line": h, n = s.text(x, y + 4, w, it["text"], it["size"], it.get("color", "text.primary")); y += h + 8
            elif t == "button": y += 4 + s.button(x, y + 4, w, it["text"], it.get("state", "normal")) + 4
            elif t == "qty":
                sw = w / 3; s.button(x, y, sw, "−"); s.text(x + sw, y, sw, it["text"], 17); y += s.button(x + 2 * sw, y, sw, "+")
            elif t == "good":
                dim = it.get("dim"); h, n = s.iconline(x, y, w, GOOD[it["key"]], rgb("text.disabled" if dim else "accent.amber"), it["text"], 16); y += h
                if it["key"] == "food": s.metrics.setdefault("food_lines", n)
                if it.get("buttons", True): y += s.row(x, y, w, [("预览买入", it["buy"]), ("预览卖出", it["sell"])])
                if it["key"] == "water": s.metrics.setdefault("good_h", round(y - y0))
            elif t == "buttons": y += s.row(x, y, w, it["items"])
            elif t == "alert":
                c = rgb("state.warn" if it["kind"] == "warning" else "state.error"); h, n = s.iconline(x, y, w, IC[it["kind"]], c, it["text"], it["size"], "state.warn" if it["kind"] == "warning" else "state.error"); y += h
            elif t == "group":                                           # left bar = the existing white accent_bar brush, tinted
                y1 = s.items(x + 8, y + 2, w - 8, it["items"]) + 2
                ImageDraw.Draw(s.im).rectangle((round(x * s.S), round((y + 6) * s.S), round((x + 3) * s.S) - 1, round((y1 - 6) * s.S)), fill=rgb(it["bar"])); y = y1
            if "确认交易" in it.get("text", ""): s.metrics["confirm_y"] = round(y - 4)
            if t == "line" and it.get("size") == 17 and ("成交后余额" in it["text"] or "本次报价" in it["text"] or it["text"].startswith("应付")): s.metrics.setdefault("quote_y", round(y0))
            s.mark(it.get("ann"), y0, y)
        return y
FOLD = PMAX - PAD                                                            # last visible content row: 650 box minus 16 bottom padding
def render_panel(items, S):
    p = Painter(S, PW); h = p.items(PAD, PAD, CW, items) + PAD; content = p.im.crop((0, 0, p.im.width, round(h * S)))
    out = Painter(S, PW, h); out.nine("panel", 0, 0, PW, h); out.im.alpha_composite(content); out.marks, out.metrics, out.content = p.marks, dict(p.metrics, height=round(h)), content; return out
def viewport(P, S):
    """what the 650-high SBox actually shows: panel box clipped at 650, content clipped at 634, scroll bar sketched when it overflows"""
    if P.metrics["height"] <= PMAX: return P.im
    v = Painter(S, PW, PMAX); v.nine("panel", 0, 0, PW, PMAX); v.im.alpha_composite(P.content.crop((0, 0, P.content.width, round(FOLD * S))))
    frac = FOLD / (P.metrics["height"] - PAD); d = ImageDraw.Draw(v.im)
    d.rectangle((round((PW - 7) * S), round(PAD * S), round((PW - 4) * S), round((PAD + (FOLD - PAD) * frac) * S)), fill=rgb("stroke", 230)); return v.im.crop((0, 0, v.im.width, round(PMAX * S)))
def plain(markup): return re.sub(r"\{[a-z]\||\}|⟨|⟩", "", markup)
def dyn(markup): return re.findall(r"⟨([^⟩]*)⟩", markup)
def scene(w, h):
    bg = Image.new("RGBA", (w, h), (0, 0, 0, 255)); d = ImageDraw.Draw(bg)
    for yy in range(h): t = yy / max(1, h - 1); d.line([(0, yy), (w, yy)], fill=(int(14 + 10 * t), int(22 + 14 * t), int(27 + 16 * t), 255))
    return bg
def toast(text, S):
    p = Painter(S, 600, 80); f = p.F(17); tw = f.getlength(text) / S; jw = p.F(13).getlength("J 详情") / S; w = 16 + 20 + 8 + tw + 8 + jw + 16; h = 10 + p.lh(17) + 10
    p.nine("toast", 0, 0, w, h); p.icon(IC["info"], 16, (h - 20) / 2, 20, rgb("text.secondary")); p.text(16 + 28, 10, tw + 4, text, 17); p.text(16 + 28 + tw + 8, 10 + (p.lh(17) - p.lh(13)) / 2, jw + 4, "J 详情", 13)
    return p.im.crop((0, 0, round(w * S), round(h * S)))
BF = lambda n, w="regular": ImageFont.truetype(FONTS[w], n)
def para(d, xy, text, font, width, fill, gap=6):
    x, y = xy; line = ""
    for ch in text:
        if ch == "\n" or font.getlength(line + ch) > width: d.text((x, y), line, font=font, fill=fill); y += font.size + gap; line = "" if ch == "\n" else ch
        else: line += ch
    if line: d.text((x, y), line, font=font, fill=fill); y += font.size + gap
    return y
def badge(d, cx, cy, label, colour):
    r = 13; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour); d.text((cx, cy), label, font=BF(15, "medium"), fill=(11, 26, 30), anchor="mm")
for sub in ("previews", "boards", "data"): os.makedirs(os.path.join(OUT, sub), exist_ok=True)
INK, SUB, BGB = (232, 239, 236), (169, 188, 186), (9, 15, 18)
LAYOUT = {"panel": PANEL, "fontPxPerSlateSize": "4/3 (96 dpi)", "lineHeightEm": LH, "colours": COL, "states": {}}
VIEW = {}
for key, st in SP["states"].items():
    LAYOUT["states"][key] = {"title": st["title"], "evidence": st["evidence"], "toast": st["toast"]}
    BS = 1.5; panels = {}
    for ver in ("current", "proposed"):
        P1 = render_panel(st[ver], 1.0); vis = viewport(P1, 1.0)
        pv = scene(vis.width, vis.height); pv.alpha_composite(vis); pv.convert("RGB").save(os.path.join(OUT, "previews", "%s-%s.png" % (key, ver)))
        Pb = render_panel(st[ver], BS); panels[ver] = Pb; VIEW[(key, ver)] = Pb
        LAYOUT["states"][key][ver] = {"metrics": Pb.metrics, "visibleContentBottom": FOLD, "visibleWithoutScroll": {m: v <= FOLD for m, v in Pb.metrics.items() if m in ("quote_y", "confirm_y")},
                                      "elements": [{"type": it["t"], "size": it.get("size"), "text": plain(it.get("text", "")) or None, "dynamicExamples": dyn(it.get("text", "")) or None, "note": it.get("ann")} for it in st[ver]]}
    # ---------------------------------------------------------------- board
    pw = round(PW * BS); ph = max(p.im.height for p in panels.values()); NX0 = 40 + 44; NX1 = NX0 + pw + 96; NOTEX = NX1 + pw + 60; W = NOTEX + 760; top = 210
    tst = toast(st["toast"], BS) if st["toast"] else None; H = top + ph + (tst.height + 90 if tst else 40) + 260
    B = Image.new("RGBA", (W, H), BGB + (255,)); d = ImageDraw.Draw(B)
    d.text((40, 26), "ART-GP-TRADE-01 r2 · 青禾贸易页排版样板 · " + st["title"], font=BF(30, "bold"), fill=INK)
    y = para(d, (40, 78), "依据：" + st["evidence"], BF(17), W - 80, SUB, 5)
    d.text((NX0, top - 44), "现状（MAIN-191 代码文本，按现有控件排出）", font=BF(20, "medium"), fill=INK); d.text((NX1, top - 44), "建议（只改顺序、字号、颜色、分行；按钮与流程不变）", font=BF(20, "medium"), fill=INK)
    for X, ver in ((NX0, "current"), (NX1, "proposed")):
        p = panels[ver]; B.alpha_composite(scene(p.im.width, p.im.height), (X, top)); B.alpha_composite(p.im, (X, top)); fy = top + round(FOLD * BS)
        if p.metrics["height"] > PMAX:
            sh = Image.new("RGBA", (p.im.width, p.im.height - round(FOLD * BS)), (0, 0, 0, 120)); B.alpha_composite(sh, (X, fy))
            for xx in range(X, X + pw, 14): d.line([(xx, fy), (xx + 7, fy)], fill=rgb("accent.teal"), width=2)
            lab = "可视内容底 y=634（面板 650）· 以下需滚动"; lf = BF(15, "medium"); lw = lf.getlength(lab)
            d.rectangle((X + pw - 12 - lw, fy + 4, X + pw - 2, fy + 28), fill=BGB); d.text((X + pw - 6, fy + 6), lab, font=lf, fill=rgb("accent.teal"), anchor="ra")
        p.marks.sort(key=lambda m: (m[1], m[0]))
        for ann, y0, y1 in p.marks: badge(d, X - 22 if ver == "current" else X + pw + 22, top + round((y0 + 14) * BS), ann, rgb("accent.amber") if ver == "current" else rgb("accent.teal"))
    if tst:
        ty = top + ph + 40; d.text((NX0, ty), "屏幕底部通知（现有，约 3 秒，两版相同）：", font=BF(16), fill=SUB); B.alpha_composite(tst, (NX0, ty + 30)); B.alpha_composite(tst, (NX1, ty + 30))
    ny = top - 44; d.text((NOTEX, ny), "标注", font=BF(20, "medium"), fill=INK); ny += 40
    for ver, colour in (("current", rgb("accent.amber")), ("proposed", rgb("accent.teal"))):
        for ann, y0, y1 in panels[ver].marks:
            badge(d, NOTEX + 13, ny + 12, ann, colour); ny = para(d, (NOTEX + 36, ny), st["notes"][ann].format(**{k: v for k, v in panels[ver].metrics.items()}), BF(17), 700, INK, 6) + 10
    fy = H - 220
    for t in ("虚线下划 = 运行时动态数字。图中数字都是 MAIN-191 合成证据的示例值（不是个人存档）；正式界面由 WFEconomy / WFView 查询实时生成，不烘焙进贴图。",
              "比例：Slate 1080p 单位 × 1.5；面板宽 440、最高 650、内边距 16，屏幕安全边距 32（详情面板位于状态卡下方）。字体 HarmonyOS Sans SC，字号按 96 dpi 换算，行高 1.172 em；笔刷与图标为已交付资源原文件。",
              "背景是示意色块，不是游戏画面；本稿为 CPU 排版样板，不是引擎截图，未做 GPU / 实际点击验证。图中 y 坐标是 PIL 排版估算，不是 Unreal 实测位置。",
              "首件参考只属于行情行；报价里的预计差价按所选整批数量逐件计算，只是预计。标【待 Codex 实现】的是新 UI 状态，不是排版就能生效。不新增按钮、面板、确认步骤或玩法；不承诺盈利。"):
        fy = para(d, (40, fy), "· " + t, BF(16), W - 80, SUB, 5) + 4
    B.convert("RGB").save(os.path.join(OUT, "boards", st["file"] + ".png"))
# ---------------------------------------------------------------- overview: three proposed viewports, HUD zones, estimate vs realized
BS = 1.5; vw = round(PW * BS); vh = round(PMAX * BS); W = 40 + 3 * (vw + 40) + 40; H = 210 + vh + 160 + 560
O = Image.new("RGBA", (W, H), BGB + (255,)); d = ImageDraw.Draw(O)
d.text((40, 26), "ART-GP-TRADE-01 r2 · 青禾贸易页三态（建议稿，650 可视区内的样子）", font=BF(30, "bold"), fill=INK)
para(d, (40, 78), "同一面板尺寸（440 × 650 Slate，× 1.5 显示）；常驻只留库存、持货、应付、余额 / 余舱和必要风险。数字为 MAIN-191 合成证据示例；位置为 CPU 估算。", BF(17), W - 80, SUB, 5)
for i, key in enumerate(("A", "B", "C")):
    x = 40 + i * (vw + 40); p = VIEW[(key, "proposed")]; v = viewport(p, BS)
    d.text((x, 150), SP["states"][key]["title"], font=BF(19, "medium"), fill=INK); O.alpha_composite(scene(v.width, v.height), (x, 190)); O.alpha_composite(v, (x, 190))
    if SP["states"][key]["toast"]: O.alpha_composite(toast(SP["states"][key]["toast"], BS), (x, 190 + vh + 20))
y0 = 190 + vh + 110; sx, sy, sc = 40, y0 + 40, 0.36
d.text((40, y0), "HUD 保护区（1920 × 1080，示意 × 0.36）", font=BF(20, "medium"), fill=INK)
d.rectangle((sx, sy, sx + 1920 * sc, sy + 1080 * sc), outline=SUB, width=2); TEAL3 = rgb("accent.teal")[:3]
for (x0, y_, w_, h_, lab, c, out) in ((32, 32, 360, 120, "状态卡（高随内容）", SUB, False), (32, 164, 440, 650, "详情面板（本稿对象）\n宽 440 · 最高 650\n在状态卡下方 12", TEAL3, False),
                                       (660, 1080 - 84 - 46, 600, 46, "通知 · 底部居中，距底 84", SUB, True), (700, 1080 - 32 - 40, 520, 40, "按键条 · 距底 32", SUB, True)):
    d.rectangle((sx + x0 * sc, sy + y_ * sc, sx + (x0 + w_) * sc, sy + (y_ + h_) * sc), outline=c, width=2)
    if out: d.text((sx + (x0 + w_) * sc + 8, sy + (y_ + h_ / 2) * sc), lab, font=BF(14), fill=c, anchor="lm")
    else: d.multiline_text((sx + x0 * sc + 6, sy + y_ * sc + 5), lab, font=BF(14), fill=c, spacing=4)
cx, cy = sx + 960 * sc, sy + 540 * sc; d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=SUB); d.text((cx + 10, cy), "中心准星 / 交互提示（就座时不显示）", font=BF(14), fill=SUB, anchor="lm")
para(d, (sx, sy + 1080 * sc + 12), "详情面板随 Tab 收起 / 展开（DetailsVisible），本稿不改此逻辑；就座时中心准星与交互提示不显示。", BF(15), 1920 * sc, SUB, 4)
lx = sx + 1920 * sc + 60; d.text((lx, y0), "预计差价 ≠ 已实现利润（MAIN-191 合成账本）", font=BF(20, "medium"), fill=INK); ly = y0 + 44
LE = SP["ledgerEvidence"]
for n, r in enumerate(LE["rounds"], 1):
    d.text((lx, ly), "第 %d 轮" % n, font=BF(17, "medium"), fill=rgb("accent.amber")); ly += 28; d.text((lx + 20, ly), r["buy"] + "   （报价时只是“应付”，不是利润）", font=BF(16), fill=INK); ly += 26
    for s_ in r["sell"]: d.text((lx + 20, ly), s_, font=BF(16), fill=INK); ly += 26
    d.text((lx + 20, ly), "已实现利润 %+d CR（售出后记入「账本」）" % r["realized"], font=BF(16, "medium"), fill=rgb("accent.teal") if r["realized"] >= 0 else rgb("state.warn")); ly += 40
ly = para(d, (lx, ly), "合计已实现 %+d CR。第二轮在启明港以较低价格卖出，亏损。报价里的预计差价按所选整批数量逐件计算，只是预计，不能写成利润；地表目的地不显示。来源：%s。" % (LE["total"], LE["source"]), BF(15), W - lx - 40, SUB, 4)
O = O.crop((0, 0, W, max(ly, sy + 1080 * sc + 60) + 40)); O.convert("RGB").save(os.path.join(OUT, "boards", "TRADE-01-overview.png"))
json.dump(LAYOUT, open(os.path.join(OUT, "data", "trade-layout.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TRADE01_OK", {k: {v: LAYOUT["states"][k][v]["metrics"] for v in ("current", "proposed")} for k in LAYOUT["states"]})
