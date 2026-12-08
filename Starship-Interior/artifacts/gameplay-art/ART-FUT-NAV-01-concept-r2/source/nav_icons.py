# ART-FUT-NAV-01 (Claude, concept batch): navigation-state glyphs in the existing HUD icon language (white rounded line icons,
# tinted at runtime like FreightArt132 hud/assets/icons/48 and GameplayIcons152) - ONLY for states the game already has (MAIN-166 /
# 170 / 171 and 总体策划 9.1A): manual control, C takeover, next guide point, quantum charge / cruise / exit / interrupted, local
# approach, surface descent, docked, boarding-ramp propulsion interlock, X brake estimate, no safe route.
# No arrows into the world, no coordinates, no text baked in; colour comes from the HUD tokens at runtime.
# Draws every glyph at 8x (512 px) with round caps / joins and downsamples to 64 px (sourcePixels of GameplayIcons152) and 48 px.
# Usage: python nav_icons.py <out dir>
import sys, os, math, json, hashlib
from PIL import Image, ImageDraw
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, "64"), exist_ok=True); os.makedirs(os.path.join(OUT, "48"), exist_ok=True)
S = 512; K = S / 64.0; W = 4.2 * K                                                       # stroke: 4.2 px at 64 (existing 48 px set ~3.2 px)
def P(x, y): return (x * K, y * K)
class G:
    def __init__(s): s.im = Image.new("L", (S, S), 0); s.d = ImageDraw.Draw(s.im)
    def dot(s, x, y, r=None):
        r = (W / 2) if r is None else r * K; cx, cy = P(x, y); s.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    def line(s, pts, w=None):
        w = W if w is None else w * K; q = [P(*p) for p in pts]; s.d.line(q, fill=255, width=int(round(w)), joint="curve")
        for p in (pts[0], pts[-1]): s.dot(*p, r=(w / K) / 2)
    def poly(s, pts, w=None): s.line(list(pts) + [pts[0]], w)
    def arc(s, cx, cy, r, a0, a1, w=None, n=48):
        pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]; s.line(pts, w)
    def dashes(s, pts, on=3.5, off=7.5, w=None):                                          # round caps add one stroke width: the visible gap is off - W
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
    def chevron(s, x, y, size=1.0, ang=0.0, w=None):                                     # ship mark: open chevron pointing at ang (deg, 0 = right)
        a = math.radians(ang); c, sn = math.cos(a), math.sin(a)
        def R(px, py): return (x + (px * c - py * sn) * size, y + (px * sn + py * c) * size)
        s.line([R(-7, -8), R(7, 0), R(-7, 8)], w); s.line([R(-7, -8), R(-3, 0), R(-7, 8)], w)
    def save(s, name):
        for px in (64, 48):
            im = Image.new("RGBA", (px, px), (255, 255, 255, 0)); a = s.im.resize((px, px), Image.LANCZOS); im.putalpha(a); im.save(os.path.join(OUT, str(px), name + ".png"))
ICONS = {}
def icon(key, meaning, state):
    def deco(fn): ICONS[key] = (fn, meaning, state); return fn
    return deco
@icon("nav_manual", "手动驾驶：W/S、A/D、↑/↓、Space/Ctrl 由玩家控制（9.1A）", "manual")
def _(g):
    g.line([(12, 22), (20, 22), (24, 28), (40, 28), (44, 22), (52, 22)]); g.line([(12, 22), (12, 34)]); g.line([(52, 22), (52, 34)]); g.line([(32, 28), (32, 52)]); g.line([(24, 52), (40, 52)])
@icon("nav_assist", "导航接管（C）：沿原航路自动执行，可随时手动交还", "assist")
def _(g):
    g.dashes([(8, 48), (20, 40), (34, 36), (44, 30)]); g.chevron(48, 24, 1.0, -35)
@icon("nav_waypoint", "下一引导点：读数显示距离与相对船头角度（MAIN-170），不是净空许可", "info")
def _(g):
    g.arc(32, 32, 17, 0, 360); g.dot(32, 32, 4.2)
    for a in (0, 90, 180, 270): g.line([(32 + 21 * math.cos(math.radians(a)), 32 + 21 * math.sin(math.radians(a))), (32 + 27 * math.cos(math.radians(a)), 32 + 27 * math.sin(math.radians(a)))])
@icon("nav_q_charge", "量子：对准并充能（约 8 秒，9.1A）", "quantum")
def _(g):
    g.arc(32, 32, 20, 0, 360, w=2.0); g.arc(32, 32, 20, -90, 180); g.chevron(31, 32, 0.9, 0)
@icon("nav_q_cruise", "量子巡航中", "quantum")
def _(g):
    g.chevron(24, 32, 1.2, 0); g.chevron(42, 32, 1.2, 0); g.line([(6, 20), (14, 20)], w=2.6); g.line([(4, 32), (11, 32)], w=2.6); g.line([(6, 44), (14, 44)], w=2.6)
@icon("nav_q_exit", "量子安全退出（约 4 秒），转入局部进近", "quantum")
def _(g):                                                                                 # r2: open ring with an exit gap, the ship mark leaving through it
    g.arc(22, 32, 15, 58, 302); g.chevron(46, 32, 1.05, 0)
@icon("nav_q_interrupted", "量子中断：保持深空安全位置，回到常规手动航行（9.1A）", "caution")
def _(g):                                                                                 # the cruise double chevron, broken by a slash
    g.chevron(18, 32, 1.1, 0); g.line([(30, 50), (40, 14)]); g.chevron(50, 32, 1.1, 0)
@icon("nav_approach", "局部进近：泊位高差 / 横偏读数（MAIN-171）；最终对位仍由原 C 流程完成", "info")
def _(g):                                                                                 # r2: a large berth frame (open toward the ship) dominates; small mark outside it
    g.line([(30, 10), (54, 10), (54, 54), (30, 54)]); g.line([(30, 10), (30, 18)]); g.line([(30, 54), (30, 46)]); g.chevron(14, 32, .8, 0)
@icon("nav_descent", "地表下降 / 着陆段", "info")
def _(g):
    g.chevron(32, 22, 1.1, 90); g.line([(10, 50), (54, 50)])
    for x in (16, 26, 38, 48): g.line([(x, 50), (x - 4, 56)], w=2.4)
@icon("nav_docked", "已停靠：驾驶读数收起（MAIN-170）", "ok")
def _(g):
    g.line([(14, 14), (14, 50), (50, 50), (50, 14)]); g.chevron(32, 30, 1.0, 90); g.line([(24, 44), (40, 44)], w=2.6)
@icon("nav_interlock_ramp", "舷梯未收拢：禁止推进（9.1A 门梯互锁）", "danger")
def _(g):
    g.line([(8, 52), (20, 52), (20, 42), (30, 42), (30, 32), (40, 32)])
    g.poly([(38, 26), (56, 26), (56, 42), (38, 42)]); g.arc(47, 26, 6, 180, 360)
@icon("nav_brake", "X 制动：直线减速距离估算（MAIN-171），不代替松开升降键", "caution")
def _(g):                                                                                 # r2: the stopping-distance scale dominates (ruler with ticks + end stop)
    g.chevron(16, 22, .8, 0); g.line([(8, 46), (50, 46)])
    for x in (8, 22, 36): g.line([(x, 46), (x, 38)], w=3.0)
    g.line([(54, 26), (54, 56)])
@icon("nav_no_route", "无安全航路：明确拒绝充能 / 穿越（9.1A），不退回直线", "danger")
def _(g):
    g.dashes([(8, 50), (20, 38), (30, 34)]); g.line([(38, 18), (54, 34)]); g.line([(54, 18), (38, 34)])
rows = []
for key, (fn, meaning, state) in ICONS.items():
    g = G(); fn(g); g.save(key)
    rows.append({"key": key, "meaning": meaning, "semantic": state, "files": {px: "icons/%d/%s.png" % (px, key) for px in (64, 48)},
                 "sha256": {px: hashlib.sha256(open(os.path.join(OUT, str(px), key + ".png"), "rb").read()).hexdigest() for px in (64, 48)}})
json.dump(rows, open(os.path.join(OUT, "icons.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("NAV_ICONS_OK", len(rows))
