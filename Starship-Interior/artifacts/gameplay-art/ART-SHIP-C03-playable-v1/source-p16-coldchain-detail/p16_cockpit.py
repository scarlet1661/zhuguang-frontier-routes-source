# ART-SHIP-C03 candidate-p16-coldchain-detail (Claude, MAIN509 backup): driving-station structural PROPOSAL - numbers + two low-cost sketches, no mesh.
# Measured on the installed P8 SM_C03_Interior (seat, console, three screens + supports, liner, windshield reveal) and the fixed pilot camera.
# The proposal stays inside the existing seat / console boxes (the screen rear spines go behind the screen planes into measured free depth), keeps the
# 33 protected screen faces, the camera, the windscreen frame and the port-side ingress, and lists what the mesh phase would change. Usage: python p16_cockpit.py <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p16_common as C
WORK = sys.argv[1]; OUT = os.path.join(WORK, 'cockpit'); os.makedirs(OUT, exist_ok=True)
S = C.load('SM_C03_Interior'); UE = lambda a: np.asarray(a, float) * [1, -1, 1]
TRI = {}                                                                             # piece -> triangles (UE)
for f, (a, b) in enumerate(zip(S['starts'], S['ends'])):
    P = UE(S['V'][S['corner'][np.arange(a, b + 1)]]); TRI.setdefault(S['piece'][f], []).extend([P[0], P[i], P[i + 1]] for i in range(1, len(P) - 1))
TRI = {k: np.array(v) for k, v in TRI.items()}
CAM = C.CT['backup']['camera']; E = np.array(CAM['positionCm'], float); TH = math.radians(CAM['horizontalFov']) / 2; TV = math.atan(math.tan(TH) * 9 / 16)
low = lambda x: E[2] - math.tan(TV) * (x - E[0])                                      # lower view edge straight ahead (contract: 220 - 0.4395 (X - 842))
assert abs(math.tan(TV) - 0.4395) < 1e-3
def box(p): t = TRI[p].reshape(-1, 3); return t.min(0), t.max(0)
B = {p: [v.round(2).tolist() for v in box(p)] for p in ('pilot_seat_base', 'pilot_seat_back', 'instrument_console', 'instrument_0_plane', 'instrument_1_plane', 'instrument_2_plane', 'instrument_0_plane_support', 'instrument_1_plane_support', 'instrument_2_plane_support')}
def slice_(tris, ax, val):
    segs = []
    for t in tris:
        d = t[:, ax] - val; pts = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]; da, db = d[i], d[(i + 1) % 3]
            if da == 0: pts.append(a)
            if da * db < 0: pts.append(a + (b - a) * da / (da - db))
        if len(pts) >= 2: segs.append((pts[0], pts[1]))
    return segs
LIN = np.concatenate([TRI['inner_liner'], TRI['windshield_reveal']])
def liner_half_width(x, z):
    """distance from the centre line to the liner along +Y and -Y at (x, z): ray vs triangles"""
    out = []
    for sgn in (1, -1):
        o = np.array([x, 0.0, z]); d = np.array([0, sgn, 0.0]); best = 1e9
        for t in LIN:
            e1, e2 = t[1] - t[0], t[2] - t[0]; p = np.cross(d, e2); det = e1 @ p
            if abs(det) < 1e-12: continue
            s = o - t[0]; u = (s @ p) / det; q = np.cross(s, e1); v = (d @ q) / det; tt = (e2 @ q) / det
            if u >= 0 and v >= 0 and u + v <= 1 and tt > 0: best = min(best, tt)
        out.append(round(best, 1) if best < 1e8 else None)                       # None: no liner face across at this X / Z (the liner ends at X 925)
    return out
def free_behind(p, n, maxd=60):
    o = np.array(p, float); d = -np.array(n, float); best = maxd
    for t in LIN:
        e1, e2 = t[1] - t[0], t[2] - t[0]; pp = np.cross(d, e2); det = e1 @ pp
        if abs(det) < 1e-12: continue
        s = o - t[0]; u = (s @ pp) / det; q = np.cross(s, e1); v = (d @ q) / det; tt = (e2 @ q) / det
        if u >= 0 and v >= 0 and u + v <= 1 and 0 < tt < best: best = tt
    return round(float(best), 1)
scr = {s['key']: s for s in C.BL['protectedInterfaces']['instruments']['screens'] if s['key'].startswith('instrument')}
behind = {k: {'centre': s['position'], 'freeDepthBehindCm': [free_behind(np.array(s['position']) + np.array(s['up']) * dz - np.array(s['normal']) * 1.0, s['normal']) for dz in (-15, 0, 15)]} for k, s in scr.items()}
widths = {'%d' % x: {'%d' % z: liner_half_width(x, z) for z in (110, 140, 160)} for x in (800, 830, 860, 906, 918, 930)}
# ---------------------------------------------------------------- the proposal (UE cm), every element inside an existing box
P = {
 'consoleShell': {'replaces': 'instrument_console (box X 906..930, Y +-130, Z 100..162)', 'sectionXZ': [[912, 100], [912, 112], [906, 112], [906, 146], [916, 162], [930, 162], [930, 100]],
                  'plan': 'ends stepped back 4 cm at Y +-126 above Z 112 with a 2 cm metal edge; one service seam at Y +-60 on the fascia; top deck kept flat for the support feet',
                  'gains': '6 cm toe space at the floor, a sloped upper fascia (shading break at the knee line) and a lit top edge; no control shapes'},
 'screenRearSupports': {'replaces': 'instrument_*_plane_support posts (8 x 4 cm, Z 162..181.5 / 186)', 'shape': 'one 6 x 3 cm spine per screen from the console deck to 2 cm below the screen centre, a 30 x 4 cm cross-yoke behind the screen, all behind the screen plane (screen faces untouched)',
                        'rule': 'nothing in front of the screen plane; nothing above the lower view edge in front of a screen; spine footprint inside the console deck'},
 'seat': {'replaces': 'pilot_seat_base (X 800..860, Y +-30, Z 100..145) + pilot_seat_back (X 792..800, Z 100..215)', 'shape': 'pedestal X 818..852, Y +-16, Z 100..124 on a 2 cm floor plate; cushion pan Z 124..145 with a 3 cm side bolster; back Z 124..204 with a narrower headrest Y +-18 to Z 215',
          'keeps': 'seat pan reference (830, 0, 145), side ingress from port (standing point (830, -72, 100), 42.5 cm to the seat), eye (842, 0, 220)'},
 'junctions': {'measured': 'the liner is 250-256 cm from the centre line at the console (X 906-918, Z 110-160) and 268-278 cm at the seat: console ends (Y +-130) and seat (Y +-30) do not meet the liner; there is no shared seam to detail',
               'consoleEnds': 'closed end caps with a 2 cm metal edge (inside the console box) instead of open box ends',
               'seatToDeck': '2 cm floor plate under the pedestal with four recessed anchor pockets (the seat-to-structure junction that is actually visible)',
               'liner': 'unchanged in this contract (inner_liner is protected); a kick strip along the flight-deck liner would be a separate liner change'},
}
P['screenRearSupports']['freeDepth'] = 'measured behind each screen (from 1 cm behind the plane to liner / windscreen frame): see freeDepthBehindScreens; 37.5-60 cm, a 6 cm spine and 4 cm yoke fit'
def in_box(pts, p):
    lo, hi = np.array(B[p][0]) - 1e-6, np.array(B[p][1]) + 1e-6; return all(lo[0] <= x <= hi[0] and lo[2] <= z <= hi[2] for x, z in pts)
cons_ok = in_box(P['consoleShell']['sectionXZ'], 'instrument_console')
view_cons = max(z - low(x) for x, z in P['consoleShell']['sectionXZ'])                 # < 0: the console shell is below the seated view (not in frame straight ahead)
REP = {'camera': CAM, 'lowerViewEdgeAt': {str(x): round(low(x), 1) for x in (906, 916, 928, 930)}, 'boxes': B, 'linerHalfWidthPlusMinusY': widths, 'freeDepthBehindScreens': behind,
       'consoleShellInsideOldBox': cons_ok, 'consoleShellHighestAboveLowerViewEdgeCm': round(view_cons, 1), 'proposal': P,
       'meshPhaseEstimate': {'pieces': ['instrument_console', 'instrument_*_plane_support (3)', 'pilot_seat_base', 'pilot_seat_back'], 'protectedUnchanged': '33 faces of instrument_0/1/2_plane + supports remain the shared MI_mat_0003 slot; the supports are re-split so the screen planes stay byte-equal',
                             'trianglesAdded': '600-900 (console 150, three supports 3 x 60, seat 250, end caps / floor plate 80)', 'checks': ['console / seat inside their old boxes; spines only behind the screen planes', 'no face in front of a screen plane', 'nothing new above the lower view edge in front of the screens', 'ingress standing point clearance 42.5 cm kept', 'screen corners still fully in the fixed view (P3 r1 margin 0.29 cm at the main screen lower edge)']},
       'noMesh': True}
# ---------------------------------------------------------------- sketch 1: section Y = 0 ; sketch 2: plan at Z = 140
try: FT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18); FS = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
except Exception: FT = FS = ImageFont.load_default()
def canvas(xr, yr, title):
    W_, H_ = 1280, 720; im = Image.new('RGB', (W_, H_), (250, 250, 247)); d = ImageDraw.Draw(im); sc = min((W_ - 120) / (xr[1] - xr[0]), (H_ - 140) / (yr[1] - yr[0]))
    tf = lambda x, y: (60 + (x - xr[0]) * sc, H_ - 70 - (y - yr[0]) * sc); d.text((24, 16), title, fill=(20, 20, 20), font=FT); return im, d, tf, sc
def seg(d, tf, a, b, col, w=2): d.line([tf(*a), tf(*b)], fill=col, width=w)
def poly(d, tf, pts, col, w=3, dash=False):
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        if not dash: seg(d, tf, a, b, col, w); continue
        n = max(1, int(math.dist(a, b) / 3))
        for k in range(0, n, 2): seg(d, tf, np.add(a, np.subtract(b, a) * k / n), np.add(a, np.subtract(b, a) * min(k + 1, n) / n), col, w)
GREY, BLUE, RED, GRN, ORG = (150, 150, 150), (40, 90, 200), (200, 40, 40), (30, 140, 70), (220, 120, 20)
im, d, tf, sc = canvas((760, 1000), (90, 260), '驾驶台结构方案 · 侧剖 Y = 0（灰：现有；蓝：受保护屏面/支架；橙虚线：建议外形；红：固定相机下视界）')
for p, t in TRI.items():
    col = BLUE if p.startswith('instrument_') and 'console' not in p else GREY
    for a, b in slice_(t, 1, 0.0): seg(d, tf, (a[0], a[2]), (b[0], b[2]), col, 3 if col == BLUE else 2)
seg(d, tf, (E[0], E[2]), (1000, low(1000)), RED, 2); seg(d, tf, (E[0], E[2]), (1000, E[2] + math.tan(TV) * (1000 - E[0])), RED, 1); d.ellipse([tf(*E[[0, 2]])[0] - 5, tf(*E[[0, 2]])[1] - 5, tf(*E[[0, 2]])[0] + 5, tf(*E[[0, 2]])[1] + 5], outline=RED, width=2)
poly(d, tf, P['consoleShell']['sectionXZ'], ORG, 3, dash=True)
poly(d, tf, [(818, 100), (852, 100), (852, 124), (818, 124)], ORG, 3, dash=True); poly(d, tf, [(800, 124), (860, 124), (860, 145), (800, 145)], ORG, 3, dash=True); poly(d, tf, [(792, 124), (800, 124), (800, 215), (792, 215)], ORG, 3, dash=True)
poly(d, tf, [(930, 166), (936, 166), (936, 196), (930, 196)], ORG, 3, dash=True)
for txt, (x, z) in (('相机 (842, 0, 220)', (800, 230)), ('下视界 Z = 220 - 0.4395 (X - 842)', (870, 175)), ('控制台壳：前下 6 cm 脚尖空间，上部斜面', (880, 120)), ('座椅：底座+坐垫+靠背/头枕，均在原框内', (765, 160)), ('屏后支撑脊：屏面之后', (935, 205))):
    d.text(tf(x, z), txt, fill=(30, 30, 30), font=FS)
d.text((24, 690), '屏后可用深度（屏面后 1 cm 起，至内衬/风挡框）：' + '；'.join('%s %s cm' % (k, v['freeDepthBehindCm']) for k, v in behind.items()), fill=(30, 30, 30), font=FS)
im.save(os.path.join(OUT, 'C03P16_cockpit_section.png'))
im, d, tf0, sc = canvas((760, 1000), (-290, 290), '驾驶台结构方案 · 平面 Z = 140（上 = 左舷；灰：内衬与现有件；蓝：屏面 Z 200；橙虚线：建议；绿：进出站位）')
tf = lambda x, y: tf0(x, -y)                                                         # seen from above facing forward (+X right): port (-Y) up, starboard down
for p, t in TRI.items():
    col = BLUE if p.startswith('instrument_') and 'console' not in p else GREY
    for a, b in slice_(t, 2, 140.0): seg(d, tf, (a[0], a[1]), (b[0], b[1]), col, 2)
    if p.startswith('instrument_') and p.endswith('plane'):
        for a, b in slice_(t, 2, 200.0): seg(d, tf, (a[0], a[1]), (b[0], b[1]), BLUE, 4)
poly(d, tf, [(906, -126), (930, -126), (930, 126), (906, 126)], ORG, 3, dash=True); poly(d, tf, [(800, -30), (860, -30), (860, 30), (800, 30)], ORG, 2, dash=True)
sp = np.array([830, -72.0]); d.ellipse([*tf(sp[0] - 20, sp[1] - 20), *tf(sp[0] + 20, sp[1] + 20)], outline=GRN, width=3); d.text(tf(770, -105), '进出站位 (830, -72)，到座椅 42.5 cm', fill=GRN, font=FS)
for x in ('906',):
    w_ = widths[x]['140']; d.text(tf(935, -200), '控制台端部到内衬：%.0f cm（X 906，Z 140）' % (w_[0] - 130), fill=(30, 30, 30), font=FS)
d.text(tf(770, 260), '内衬半宽（Z 140）：' + '，'.join('X%s ±%s' % (x, widths[x]['140'][0]) for x in ('830', '906')) + ' cm；座椅/控制台与内衬不相接', fill=(30, 30, 30), font=FS)
im.save(os.path.join(OUT, 'C03P16_cockpit_plan.png'))
json.dump(REP, open(os.path.join(OUT, 'cockpit-proposal.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P16_COCKPIT', json.dumps({'consoleInside': cons_ok, 'aboveView': round(view_cons, 1), 'behind': behind, 'widths': widths}, ensure_ascii=False))
