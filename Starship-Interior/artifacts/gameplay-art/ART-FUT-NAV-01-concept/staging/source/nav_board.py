# ART-FUT-NAV-01 (Claude, concept batch): one review board + a machine-readable spec.
#   board  the 13 nav-state glyphs (64 px source, shown at 64 / 48 / 24 px) tinted with the EXISTING HUD tokens (FreightArt132
#          hud/tokens.json), what each means and which implemented state it belongs to; the physical guidance fixtures (berth guide
#          bars, pad edge lamps, blank number board, painted centre line) with their runtime light states - drawn as plain 2D
#          elevations, no world arrows, no coordinates, nothing baked
#   spec   fixture-states.json: tint token per glyph semantic, fixture list (existing piece it lives on, emissive slot, states with
#          relative brightness), and the fields engineering must freeze before anything is modelled or installed
# Usage: python nav_board.py <staging dir> <hud tokens.json> <font ttf>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
ST, TOK, FONT = sys.argv[1:4]; T = json.load(open(TOK, encoding="utf-8"))["colours"]
def hx(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def tk(k): return hx(T[k]["srgb"])                                                       # token keys are flat ("bg.panel", "text.primary" ...)
C = {"bg": tk("bg.panel"), "raised": tk("bg.raised"), "stroke": tk("stroke"), "text": tk("text.primary"), "text2": tk("text.secondary"), "dis": tk("text.disabled"),
     "teal": tk("accent.teal"), "amber": tk("accent.amber"), "ok": tk("state.ok"), "warn": tk("state.warn"), "err": tk("state.error"), "focus": tk("focus")}
SEM = {"manual": ("text.primary", C["text"]), "assist": ("accent.teal", C["teal"]), "info": ("text.secondary", C["text2"]), "quantum": ("focus", C["focus"]),
       "caution": ("accent.amber", C["amber"]), "danger": ("state.error", C["err"]), "ok": ("state.ok", C["ok"])}
icons = json.load(open(os.path.join(ST, "icons", "icons.json"), encoding="utf-8"))
F = lambda s: ImageFont.truetype(FONT, s)
W, H = 2400, 1250; im = Image.new("RGB", (W, H), C["bg"]); d = ImageDraw.Draw(im)
d.text((48, 36), "ART-FUT-NAV-01  近区导航识别 · 概念（只表现已实现的状态；颜色取现有 HUD 令牌；不烘焙箭头 / 坐标 / 文字）", font=F(34), fill=C["text"])
d.text((48, 86), "概念评审图，不是安装资源。图标为 64 px 源图（与 GameplayIcons152 同规格），运行时按语义着色；48 / 24 px 为缩放可读性预览。", font=F(22), fill=C["text2"])
def tinted(key, px, col):
    a = Image.open(os.path.join(ST, "icons", "64", key + ".png")).getchannel("A")
    if px != 64: a = a.resize((px, px), Image.LANCZOS)
    t = Image.new("RGB", (px, px), col); return t, a
x0, y0, cw, ch = 48, 150, 560, 150
for i, r in enumerate(icons):
    cx, cy = x0 + (i % 4) * cw, y0 + (i // 4) * ch; tok, col = SEM[r["semantic"]]
    d.rounded_rectangle((cx, cy, cx + cw - 24, cy + ch - 18), 8, fill=C["raised"], outline=C["stroke"])
    for px, ox in ((64, 14), (48, 92), (24, 154)):
        t, a = tinted(r["key"], px, col); im.paste(t, (cx + ox, cy + 14 + (64 - px) // 2), a)
    d.text((cx + 190, cy + 12), r["key"], font=F(22), fill=C["text"]); d.text((cx + 190, cy + 40), "色：" + tok, font=F(18), fill=col)
    words, line, yy = r["meaning"], "", cy + 66
    for chh in words:
        if d.textlength(line + chh, font=F(17)) > cw - 230: d.text((cx + 190, yy), line, font=F(17), fill=C["text2"]); line, yy = "", yy + 22
        line += chh
    d.text((cx + 190, yy), line, font=F(17), fill=C["text2"])
# ---------------------------------------------------------------- physical fixtures (2D elevations)
yb = y0 + 4 * ch + 20
d.text((48, yb), "实体引导灯具（挂在已交付件上，状态由运行时驱动；只用灯罩 / 灯条发光，不整片发光）", font=F(28), fill=C["text"])
STATES = [("off", "关闭 / 无任务", (40, 52, 56), 0.0), ("standby", "待命：本港目的地", (34, 120, 70), 0.35), ("approach", "进近段：顺序流动", (60, 210, 120), 1.0),
          ("docked", "已停靠：常亮", (60, 190, 110), 0.6), ("hold", "互锁 / 暂停：琥珀", C["amber"], 0.8), ("closed", "装饰泊位：关闭红", (200, 40, 32), 0.5)]
def berth(ox, oy, state):
    sc = 7.0; d.rectangle((ox, oy, ox + 60 * sc / 1.5, oy + 52 * sc / 1.5), outline=C["stroke"], width=2)            # berth mouth (06A: 60 x 52 m class)
    mx0, mx1 = ox + 8, ox + 60 * sc / 1.5 - 8; top = oy + 10
    col = next(s[2] for s in STATES if s[0] == state); lv = next(s[3] for s in STATES if s[0] == state)
    bar = tuple(int(c * (0.35 + 0.65 * lv)) for c in col)
    d.rectangle((ox + 70, top - 6, ox + 210, top + 18), fill=(16, 70, 40), outline=C["stroke"])                         # blank number board
    d.text((ox + 92, top - 4), "运行时编号", font=F(16), fill=C["text2"])
    for k in range(10):                                                                                         # guide bar segments (sequenced in 'approach')
        on = state != "off" and (state != "approach" or k % 3 != 1)
        d.rectangle((mx0 + k * 26, top + 34, mx0 + k * 26 + 20, top + 40), fill=bar if on else (30, 38, 42))
    d.line((ox + 140, oy + 120, ox + 140, oy + 230), fill=(200, 196, 170), width=3)                            # painted centre line (static, no arrow)
    d.text((ox + 6, oy + 238), next(s[1] for s in STATES if s[0] == state), font=F(18), fill=C["text2"])
for i, s in enumerate(STATES): berth(48 + i * 385, yb + 50, s[0])
yt = yb + 330
d.text((48, yt), "地表坪边灯（复用 SM_AGP005(B)_PadMarkings 的 LampAmber 槽）：standby 暗琥珀常亮 / approach 下降段亮 / docked 熄灭 / hold 闪烁琥珀。不加地面箭头。", font=F(20), fill=C["text2"])
d.text((48, yt + 34), "需要 Codex 冻结后才能制作：灯具挂点与可见范围、状态→语义映射、发光参数名与亮度预算（相对现有 LampAmber / Berth07Green）、顺序流动的节拍与是否允许、720p 进近可辨距离。", font=F(20), fill=C["amber"])
d.text((48, yt + 68), "不做：HUD 以外的方向箭头、门点 / 安全区坐标、泊位编号或状态文字的烘焙、整面发光、新的交互或停靠许可表现（读数不等于许可）。", font=F(20), fill=C["err"])
os.makedirs(os.path.join(ST, "boards"), exist_ok=True); im.save(os.path.join(ST, "boards", "NAV-01-concept.png"))
spec = {"batch": "ART-FUT-NAV-01 concept r1", "status": "concept for review - NOT for install",
        "glyphTint": {k: {"token": v[0], "srgb": "#%02X%02X%02X" % v[1]} for k, v in SEM.items()},
        "glyphs": [{"key": r["key"], "semantic": r["semantic"], "meaning": r["meaning"], "files": r["files"]} for r in icons],
        "fixtures": [
            {"id": "berth_guide_bars", "livesOn": "SM_AGP006_Haven_Berth07Marker guides_P / guides_N (decoration, MI_AGP006_Berth07Green)", "emissiveSlot": "MI_AGP006_Berth07Green",
             "states": {s[0]: {"meaning": s[1], "relativeBrightness": s[3]} for s in STATES if s[0] != "closed"}, "note": "approach = sequenced segments toward the mouth only if engineering allows animated emissive; otherwise steady"},
            {"id": "closed_berth_lamps", "livesOn": "SM_AGP006_Haven_BerthGroupA/B/C lamp lenses (MI_AGP006_LampClosedRed)", "states": {"closed": {"relativeBrightness": 0.5}}, "note": "decorative berths stay closed; no state change"},
            {"id": "berth_number_board", "livesOn": "SM_AGP006_Haven_Berth07Marker SOCKET_Berth07Board_PosY / NegY (ART-GP-006A-haven-r4)", "content": "runtime text only (number / state)", "orientation": "FBX socket node (+X = facing)"},
            {"id": "pad_edge_lamps", "livesOn": "SM_AGP005_PadMarkings / SM_AGP005B_PadMarkings (MI_AGP005(B)_LampAmber)", "states": {"standby": 0.3, "approach": 1.0, "docked": 0.0, "hold": "blink"}},
            {"id": "centre_line", "livesOn": "static paint (existing PadMarkings / future berth floor)", "note": "static alignment line, no arrow, no state"}],
        "engineeringFieldsNeeded": ["fixture sockets / visible range per site", "state -> fixture mapping (which implemented navigation states drive which lamp)", "emissive parameter name and brightness budget relative to LampAmber / Berth07Green",
                                    "whether sequenced (animated) emissive is allowed and its period", "720p approach readability distance target", "HUD slot size for the glyphs (logical px) and which states show an icon at all"],
        "notDone": ["no 3D model, no install", "no arrows / gate points / safe-zone coordinates baked anywhere", "no new interaction, clearance or docking permission visual"]}
json.dump(spec, open(os.path.join(ST, "fixture-states.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("NAV_BOARD_OK")
