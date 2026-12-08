# ART-GP-007 (Claude, concept): HUD glyphs in the NAV-01 icon language (white rounded line icons tinted at runtime, drawn at 8x and
# downsampled to 64 / 48 px; the G helper is copied from ART-FUT-NAV-01 nav_icons.py). Two sets, both distinguished by SHAPE first:
#   target markers   - affiliation by outline (dashed square = unknown, square = identified not hostile, diamond = hostile) and
#                      the hostile sub-states by one added mark (spikes = weapons out, gap + leaving chevron = retreating, X = disabled);
#   component damage - five component glyphs (propulsion / sensor / power / cooling / weapon, 总体策划 7.2) x four device states
#                      (normal / degraded = underline / failed = slash / isolated = brackets). No numbers, no text, no ranges baked in.
# Stage 4 combat is not implemented: these keys are proposals, there are no runtime keys yet. Usage: python gp007_icons.py <out dir>
# r2 (MAIN-186): the hostile family (hostile / hostile_armed / retreating / disabled) is drawn at HK = 0.9 so the armed spikes keep a
# 2 px fully transparent border at 48 and 64 px; the whole family shrinks together so the diamond does not change size when the runtime
# state switches. The other 22 glyphs are untouched. A 24 px copy of every glyph is written for diagnostics only (not a delivery size).
import sys, os, math, json, hashlib
from PIL import Image, ImageDraw
OUT = sys.argv[1]
for px in (64, 48, 24): os.makedirs(os.path.join(OUT, str(px)), exist_ok=True)
HK = 0.9
S = 512; K = S / 64.0; W = 4.2 * K
class G:
    def __init__(s, k=1.0, c=(32, 32)): s.im = Image.new("L", (S, S), 0); s.d = ImageDraw.Draw(s.im); s.k, s.c = k, c
    def P(s, x, y): return ((s.c[0] + (x - 32) * s.k) * K, (s.c[1] + (y - 32) * s.k) * K)
    def dot(s, x, y, r=None):
        r = (W / 2) if r is None else r * K; cx, cy = s.P(x, y); s.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    def line(s, pts, w=None):
        w = W if w is None else w * K; q = [s.P(*p) for p in pts]; s.d.line(q, fill=255, width=int(round(w)), joint="curve")
        for p in (q[0], q[-1]): r = w / 2; s.d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=255)
    def poly(s, pts, w=None): s.line(list(pts) + [pts[0]], w)
    def arc(s, cx, cy, r, a0, a1, w=None, n=48):
        s.line([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w)
    def dashes(s, pts, on=3.5, off=7.5, w=None):
        segs = []; acc = 0.0; draw = True; cur = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b); t = 0.0
            while t < L:
                step = min((on if draw else off) - acc, L - t); t += step; acc += step
                p = (a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)
                if draw: cur.append(p)
                if acc >= (on if draw else off) - 1e-9:
                    if draw and len(cur) > 1: segs.append(cur)
                    draw = not draw; acc = 0.0; cur = [p]
        if draw and len(cur) > 1: segs.append(cur)
        for sg in segs: s.line(sg, w)
    def chevron(s, x, y, size=1.0, ang=0.0, w=None):
        a = math.radians(ang); c, sn = math.cos(a), math.sin(a)
        def R(px, py): return (x + (px * c - py * sn) * size, y + (px * sn + py * c) * size)
        s.line([R(-7, -8), R(7, 0), R(-7, 8)], w); s.line([R(-7, -8), R(-3, 0), R(-7, 8)], w)
    def save(s, name):
        for px in (64, 48, 24):
            im = Image.new("RGBA", (px, px), (255, 255, 255, 0)); im.putalpha(s.im.resize((px, px), Image.LANCZOS)); im.save(os.path.join(OUT, str(px), name + ".png"))
ROWS = []
GUARD_PX, GUARD_MAX = 2, 8                         # r2 border guard: outer 2 px of the 64 / 48 files set to alpha 0; refuse if more than resampling residue would go
def guard(key):
    out = {}
    for px in (64, 48):
        p = os.path.join(OUT, str(px), key + ".png"); im = Image.open(p); im.load(); a = im.getchannel("A"); inner = a.crop((GUARD_PX, GUARD_PX, px - GUARD_PX, px - GUARD_PX))
        ring = Image.new("L", (px, px), 0); ring.paste(a); ring.paste(Image.new("L", inner.size, 0), (GUARD_PX, GUARD_PX)); removed = ring.getextrema()[1]
        assert removed <= GUARD_MAX, (key, px, removed)                                       # real strokes in the border would be a geometry error, not residue
        na = Image.new("L", (px, px), 0); na.paste(inner, (GUARD_PX, GUARD_PX)); im.putalpha(na); im.save(p); out[px] = removed
    return out
def emit(key, meaning, semantic, draw, k=1.0, c=(32, 32), border_guard=False):
    g = G(k, c); draw(g); g.save(key); removed = guard(key) if border_guard else None
    ROWS.append({"key": key, "meaning": meaning, "semantic": semantic, "files": {px: "icons/%d/%s.png" % (px, key) for px in (64, 48)},
                 "sha256": {px: hashlib.sha256(open(os.path.join(OUT, str(px), key + ".png"), "rb").read()).hexdigest() for px in (64, 48)},
                 "r2": {"scale": k, "borderGuardRemovedMaxAlpha": removed} if border_guard else None})
# ---------------------------------------------------------------- target markers (drawn around the contact on the HUD; never flashing)
SQ = [(12, 12), (52, 12), (52, 52), (12, 52)]; DM = [(32, 10), (54, 32), (32, 54), (10, 32)]   # one diamond for the whole hostile family
emit("tgt_unknown", "未识别目标：只知道有接触，身份与意图未判明", "info", lambda g: g.dashes(SQ + [SQ[0]], on=5.0, off=6.5))
emit("tgt_neutral", "已识别·无敌意：巡逻 / 民用 / 中立，按身份文字显示（运行时）", "info", lambda g: g.poly(SQ))
emit("tgt_hostile", "敌意：已判明拦截意图，武器未展开", "caution", lambda g: g.poly(DM), k=HK, border_guard=True)
def _armed(g):
    g.poly(DM)
    for (x0, y0), (x1, y1) in (((32, 10), (32, 3)), ((54, 32), (61, 32)), ((32, 54), (32, 61)), ((10, 32), (3, 32))): g.line([(x0, y0), (x1, y1)])
emit("tgt_hostile_armed", "敌意·武器展开：炮舱打开 / 正在瞄准（由运行时状态决定，图标不闪烁）", "danger", _armed, k=HK, border_guard=True)
def _retreat(g):                                       # the diamond opened at the right vertex, a chevron leaving through the gap (same idea as nav_q_exit)
    g.line([(43, 21), (32, 10), (10, 32), (32, 54), (43, 43)]); g.chevron(52, 32, .9, 0)
emit("tgt_retreating", "撤退：目标脱离接触（不代表已无威胁，交战可再起）", "caution", _retreat, k=HK, border_guard=True)
emit("tgt_disabled", "失能：目标无推进 / 无武器，漂移；是否可靠近由运行时规则决定", "ok", lambda g: (g.poly(DM), g.line([(22, 22), (42, 42)]), g.line([(42, 22), (22, 42)])), k=HK, border_guard=True)
# ---------------------------------------------------------------- component damage: glyph x device state
def g_prop(g):                                         # long engine nacelle + small bell + thrust flame, side-on (tried first: a short box with a big flare
    g.poly([(4, 23), (28, 23), (28, 41), (4, 41)]); g.line([(28, 27), (38, 19), (38, 45), (28, 37)])                     #  read as a loudspeaker, a downward
    g.line([(45, 21), (59, 32), (45, 43)]); g.line([(45, 32), (52, 32)], w=3.0)                                           #  bell as a lamp / pen nib / plumb bob)
def g_sens(g):                                         # dish opening to the upper right, feed horn, stand (first draw - wave arcs - read as Wi-Fi / comms)
    g.arc(28, 30, 19, 45, 225); g.line([(15, 17), (41, 43)], w=2.6); g.line([(28, 30), (43, 15)]); g.dot(44, 14, 3.6)
    g.line([(28, 49), (28, 57)]); g.line([(18, 58), (38, 58)])
def g_power(g): g.line([(38, 4), (19, 35), (34, 35), (25, 60)])
def g_cool(g):
    g.line([(6, 54), (58, 54)])
    for x in (10, 21, 32, 43, 54): g.line([(x, 54), (x, 14)])
def g_weap(g): g.line([(6, 46), (46, 46)]); g.arc(26, 46, 15, 180, 360); g.line([(33, 35), (58, 21)])
COMP = [("propulsion", "推进", g_prop, "机动与脱离"), ("sensor", "传感器", g_sens, "识别与锁定"), ("power", "供电", g_power, "设备工作"),
        ("cooling", "冷却", g_cool, "持续负荷"), ("weapon", "武器", g_weap, "压制或防护")]
STATES = [("normal", "正常", None, "ok"), ("degraded", "降级", "underline", "caution"), ("failed", "失效", "slash", "danger"), ("isolated", "已隔离", "brackets", "info")]
for ck, cn, fn, role in COMP:
    for sk, sn, mod, sem in STATES:
        def draw(g, fn=fn, mod=mod):
            fn(g); h = G.__new__(G); h.im, h.d, h.k, h.c = g.im, g.d, 1.0, (32, 32)          # modifiers drawn in the full 64 frame
            if mod == "underline": h.line([(16, 57), (48, 57)])
            if mod == "slash": h.line([(9, 57), (55, 7)])
            if mod == "brackets": h.line([(13, 5), (5, 5), (5, 59), (13, 59)]); h.line([(51, 5), (59, 5), (59, 59), (51, 59)])
        emit("dmg_%s_%s" % (ck, sk), "%s（%s）：%s" % (cn, role, sn), sem, draw, k=.66, c=(32, 29))
json.dump(ROWS, open(os.path.join(OUT, "icons.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GP007_ICONS_OK", len(ROWS))
