# ZG-K01-FIRSTHAUL-YARD-05 (Claude): W02 Meadow StorageYard + its link_truss, visual dress only (rework of YARD-04).
# Coordinate source. Everything below is written in site metres (the frame of w02m_pieces.storage_yard);
# the emitter converts to the FreightHangar frame used by localProduction: UE(x, y, z) = site(y, x, z) * 100.
# Run:  python -B -X utf8 yard_build.py      -> writes ../yard.inl (two flat tables + one loop)
# Nothing here reads or writes the main project. yard_check.py re-parses the emitted file against the P1 data.
import math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
EMB = 0.02                                   # skins start 2 cm inside the P1 face they sit on (no hairline behind them)
P = []                                       # primitives

# ---- P1 facts (w02m_pieces.storage_yard; yard_check.py asserts them against collision_meadow.json) ----
DX0, DX1, DY0, DY1, DZ0, DZ1 = 175.0, 235.0, 87.0, 123.0, -27.2, -24.8          # deck
POSTS = [(175.0, 87.0), (175.0, 123.0), (235.0, 87.0), (235.0, 123.0)]         # 1.4 m square turned 45 deg, z -26.4 .. 12.4
RAIL_Z0, RAIL_Z1 = 11.4, 12.6                                                  # rails y 87 / 123, x 174.4 .. 235.6, 1.0 wide
SX = [181.0 + 12 * i for i in range(5)]; SY = [97.0, 113.0]; HX, HY = 5.6, 6.5  # container half sizes
ZB = [-24.82 + 7.18 * l for l in range(3)]                                     # container z = ZB + 0.05 .. ZB + 7.15
TOP = ZB[2] + 7.15; FLOOR = DZ1
JOINT = [ZB[1] + 0.01, ZB[2] + 0.01]                                           # tier joints
PIVOT = np.array([235.0, 123.0, 13.6]); TIP = np.array([195.0, 165.0, 24.0])   # crane boom 2.2 m square
BOOM_U = np.array([0.6328747171554722, 0.4460259911381422, 0.6328747171554722])  # its section axis (K.frame)
TA, TB = np.array([175.0, 87.0, -10.0]), np.array([173.6, 21.0, -10.0])        # link_truss 5 m diamond, chords 0.6
HUB = (165.0, 15.0, 11.5)                                                      # hub band radius over z -26 .. 6


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def slab(mat, a, b, group, name, open=None):
    """axis-aligned box a..b; open = the face left out because it lies inside a P1 solid ('-x' '+x' '-y' '+y' '-z' '+z')"""
    P.append(dict(kind='slab', mat=mat, a=np.minimum(a, b).astype(float), b=np.maximum(a, b).astype(float), open=open, group=group, name=name))


def skin(mat, face, at, r0, r1, proud, group, name):
    """skin on a P1 face: face '+y' at y = at covers r0 = (x0, x1), r1 = (z0, z1); '+x'/'-x': (y, z); '+z': (x, y)"""
    ax = 'xyz'.index(face[1]); s = 1 if face[0] == '+' else -1; o = [i for i in range(3) if i != ax]
    a, b = np.zeros(3), np.zeros(3)
    a[o[0]], b[o[0]] = r0; a[o[1]], b[o[1]] = r1
    a[ax], b[ax] = at - s * EMB, at + s * proud
    slab(mat, a, b, group, name, open=('-' if s > 0 else '+') + face[1])


def obox(mat, c, axis, side, hs, hu, hl, group, name):
    axis = nrm(axis); side = nrm(np.asarray(side, float) - np.dot(side, axis) * axis)
    P.append(dict(kind='strut', mat=mat, c=np.asarray(c, float), axis=axis, side=side, h=(hs, hu, hl), group=group, name=name))


def strut(mat, a, b, w, group, name, ref=None):
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a
    if ref is None:
        ref = (0, 0, 1) if abs(nrm(d)[2]) < 0.9 else (1, 0, 0)
    obox(mat, (a + b) / 2, d, ref, w / 2, w / 2, np.linalg.norm(d) / 2, group, name)


# ================================================================ deck: edge plates, stiffeners, kerb
for s, y in ((1, DY1), (-1, DY0)):
    f = '+y' if s > 0 else '-y'
    skin('Primer', f, y, (176.0, 234.0), (-26.95, -25.05), 0.10, 'deck', 'edge plate ' + f)
    for x in range(181, 230, 6):
        skin('HardSteel', f, y, (x - 0.25, x + 0.25), (-27.15, -24.85), 0.22, 'deck', 'stiffener')
    slab('Porcelain', np.array([176.7, y - 0.5 * s, -24.85]), np.array([233.3, y + 0.16 * s, -24.4]), 'deck', 'kerb ' + f)
for s, x in ((1, DX1), (-1, DX0)):
    f = '+x' if s > 0 else '-x'
    skin('Primer', f, x, (88.7, 121.3), (-26.95, -25.05), 0.10, 'deck', 'edge plate ' + f)
    for y in range(93, 118, 6):
        skin('HardSteel', f, x, (y - 0.25, y + 0.25), (-27.15, -24.85), 0.22, 'deck', 'stiffener')
    slab('Porcelain', np.array([x - 0.5 * s, 88.7, -24.85]), np.array([x + 0.16 * s, 121.3, -24.4]), 'deck', 'kerb ' + f)

# ================================================================ posts: sleeve, shoe, rail seat
for px, py in POSTS:
    c = np.array([px, py, 0.0])
    slab('Primer', c + (-1.05, -1.05, FLOOR - 0.03), c + (1.05, 1.05, RAIL_Z0), 'posts', 'sleeve %d %d' % (px, py))
    slab('HardSteel', c + (-1.7, -1.7, FLOOR - 0.03), c + (1.7, 1.7, -23.2), 'posts', 'shoe')
    if (px, py) != (235.0, 123.0):
        slab('Porcelain', c + (-1.45, -1.45, 10.45), c + (1.45, 1.45, 11.36), 'posts', 'rail seat')

# ================================================================ rails -> runway girders, portal ties and knees
for y in (DY0, DY1):
    slab('Primer', np.array([174.32, y - 0.58, 11.32]), np.array([235.68, y + 0.58, 12.68]), 'girders', 'rail sleeve y%d' % y)
    strut('Edge', (183, y, 8.2), (227, y, 8.2), 0.6, 'girders', 'bottom chord')
    for x in (183, 194, 205, 216, 227):
        strut('Edge', (x, y, 8.2), (x, y, 11.4), 0.4, 'girders', 'hanger', ref=(1, 0, 0))
    for x0, x1 in ((183, 194), (194, 205), (227, 216), (216, 205)):
        strut('Edge', (x0, y, 8.2), (x1, y, 11.4), 0.4, 'girders', 'diagonal', ref=(0, 1, 0))
    strut('Edge', (175.8, y, 1.6), (183, y, 8.2), 0.6, 'girders', 'knee', ref=(0, 1, 0))
    strut('Edge', (234.2, y, 1.6), (227, y, 8.2), 0.6, 'girders', 'knee', ref=(0, 1, 0))
for x in (DX0, DX1):
    slab('Primer', np.array([x - 0.58, 88.0, 11.32]), np.array([x + 0.58, 122.0, 12.68]), 'portals', 'tie x%d' % x)
    strut('Edge', (x, 87.8, 3.4), (x, 95.5, 11.4), 0.6, 'portals', 'knee', ref=(1, 0, 0))
    strut('Edge', (x, 122.2, 3.4), (x, 114.5, 11.4), 0.6, 'portals', 'knee', ref=(1, 0, 0))

# ================================================================ container rack: frame with real depth, lots, doors
# YARD-05. The slots hold no warm paint, so the warm lots are the P1 containers themselves: a BARE cell gets no back
# panel, the amber / rust P1 face shows, and only its door hardware is laid on it (never a hole).
# LOT[row j][tier l][stack i]. Lots sit together as they were landed: a warm lot low on the hub side, a pale lot beside
# it, a dark steel lot under the crane, one warm box on top of it. Stacks 0 and 4 stay dressed (their end faces match).
PR, PO, ED, HS, BARE = 'Primer', 'Porcelain', 'Edge', 'HardSteel', None
LOT = {1: [[ED, BARE, BARE, HS, ED], [PR, BARE, PO, HS, HS], [PR, PR, PO, BARE, HS]],
       0: [[ED, HS, BARE, BARE, ED], [PR, BARE, BARE, PR, PO], [PR, HS, HS, PR, PO]]}
P1COL = lambda i, j, l: ('amber', 'green', 'rust')[(i + j + l) % 3]
GUIDE, BEAM = 1.0, 0.7                                                 # the frame stands this far off the container faces
for j, f in ((1, '+y'), (0, '-y')):
    yf = SY[j] + (HY if j else -HY); g = 'rack' + f
    for x in (187, 199, 211, 223):
        skin(ED, f, yf, (x - 0.55, x + 0.55), (FLOOR, TOP + 0.02), GUIDE, g, 'cell guide')
    skin(ED, f, yf, (175.06, 176.0), (FLOOR, TOP + 0.02), GUIDE, g, 'corner guide')
    skin(ED, f, yf, (234.0, 234.94), (FLOOR, TOP + 0.02), GUIDE, g, 'corner guide')
    for z in JOINT:
        skin(ED, f, yf, (175.33, 234.67), (z - 0.28, z + 0.28), BEAM, g, 'tier beam')
    skin(ED, f, yf, (175.33, 234.67), (TOP - 0.54, TOP + 0.02), BEAM, g, 'top beam')
    for i, sx in enumerate(SX):
        for l in range(3):
            m = LOT[j][l][i]
            if m is BARE:
                assert P1COL(i, j, l) != 'green' and 0 < i < 4
                for x in (sx - 3.7, sx - 1.3, sx + 1.3, sx + 3.7):
                    skin('Seal', f, yf, (x - 0.2, x + 0.2), (ZB[l] + 0.55, ZB[l] + 6.5), 0.24, g, 'lock bar')
                skin('Seal', f, yf, (sx - 0.2, sx + 0.2), (ZB[l] + 0.55, ZB[l] + 6.5), 0.10, g, 'door seam %d.%d' % (i, l))
                skin(PO, f, yf, (sx - 1.75, sx + 1.75), (ZB[l] + 3.25, ZB[l] + 3.9), 0.30, g, 'latch box')
                continue
            skin(m, f, yf, (sx - HX, sx + HX), (ZB[l] + 0.05, ZB[l] + 7.15), 0.10, g, 'door panel %d.%d' % (i, l))   # whole box face in its lot colour
            if j:                                                     # approach side only: door seam, lock bars and the latch box
                skin('Seal', f, yf, (sx - 0.2, sx + 0.2), (ZB[l] + 0.55, ZB[l] + 6.5), 0.16, g, 'door seam %d.%d' % (i, l))
                for x in (sx - 1.3, sx + 1.3):
                    skin('Seal', f, yf, (x - 0.2, x + 0.2), (ZB[l] + 0.55, ZB[l] + 6.5), 0.24, g, 'lock bar')
                skin(ED if m in (PO, HS) else PO, f, yf, (sx - 1.75, sx + 1.75), (ZB[l] + 3.25, ZB[l] + 3.9), 0.30, g, 'latch box')
for i, f in ((0, '-x'), (4, '+x')):
    xf = SX[i] + (HX if i else -HX); g = 'ends' + f
    for j, sy in enumerate(SY):
        skin('HardSteel', f, xf, (sy - 6.57, sy + 6.57), (FLOOR, TOP + 0.02), 0.07, g, 'back sheet')
        skin(ED, f, xf, (sy - 6.84, sy - 5.9), (FLOOR, TOP + 0.02), 0.34, g, 'corner guide')
        skin(ED, f, xf, (sy + 5.9, sy + 6.84), (FLOOR, TOP + 0.02), 0.34, g, 'corner guide')
        for z in JOINT:
            skin(ED, f, xf, (sy - 6.57, sy + 6.57), (z - 0.28, z + 0.28), 0.28, g, 'tier beam')
        skin(ED, f, xf, (sy - 6.57, sy + 6.57), (TOP - 0.54, TOP + 0.02), 0.28, g, 'top beam')
        for l in range(3):
            skin(LOT[j][l][i], f, xf, (sy - 5.3, sy + 5.3), (ZB[l] + 0.8, ZB[l] + 6.4), 0.16, g, 'side panel %d.%d' % (j, l))
            for y in (sy - 2.65, sy + 2.65):
                skin('Seal', f, xf, (y - 0.225, y + 0.225), (ZB[l] + 0.8, ZB[l] + 6.4), 0.24, g, 'side rib')
for j, f in ((0, '+y'), (1, '-y')):                                   # aisle faces: one plain sheet each, seen through the 3 m aisle
    skin('HardSteel', f, SY[j] + (HY if f == '+y' else -HY), (175.33, 234.67), (FLOOR, TOP + 0.02), 0.07, 'aisle', 'aisle sheet')
for i, sx in enumerate(SX):
    for j, sy in enumerate(SY):
        if LOT[j][2][i] is not BARE:                                   # a bare top box keeps its own paint on the roof too
            skin('HardSteel', '+z', TOP, (sx - HX, sx + HX), (sy - HY, sy + HY), 0.09, 'roofs', 'roof sheet')

# ================================================================ crane: pedestal, slewing ring, house, mast, stays, boom casing
AX = nrm(TIP - PIVOT); BL = float(np.linalg.norm(TIP - PIVOT)); HD = nrm((AX[0], AX[1], 0)); SD = np.array([HD[1], -HD[0], 0.0])
NUP = nrm(np.array([0, 0, 1.0]) - AX[2] * AX)                         # boom top direction
pv = np.array([235.0, 123.0, 0.0]); D45 = (1, 1, 0)
slab('HardSteel', pv + (-1.45, -1.45, 9.4), pv + (1.45, 1.45, 11.75), 'crane', 'pedestal')
obox('HardSteel', pv + (0, 0, 10.575), (0, 0, 1), D45, 1.45, 1.45, 1.175, 'crane', 'pedestal turned')
slab('Porcelain', pv + (-1.7, -1.7, 11.75), pv + (1.7, 1.7, 12.32), 'crane', 'slewing ring')
obox('Porcelain', pv + (0, 0, 12.035), (0, 0, 1), D45, 1.7, 1.7, 0.285, 'crane', 'slewing ring turned')
obox('Primer', pv + HD * 0.6 + (0, 0, 15.63), HD, SD, 1.5, 1.27, 2.0, 'crane', 'machinery house')
obox('HardSteel', pv + HD * 0.6 + (0, 0, 17.09), HD, SD, 1.65, 0.2, 2.15, 'crane', 'house roof')
HEAD = pv + (0, 0, 24.3)
strut('Edge', pv + (0, 0, 16.9), pv + (0, 0, 24.2), 0.8, 'crane', 'mast')
slab('HardSteel', pv + (-0.75, -0.75, 23.9), pv + (0.75, 0.75, 24.7), 'crane', 'mast head')
for s in (30.0, 50.0):
    strut('Edge', HEAD, PIVOT + AX * s + NUP * 1.15, 0.4, 'crane', 'pendant stay')
strut('Edge', HEAD, (235.0, 116.5, 12.6), 0.4, 'crane', 'back stay')
strut('Edge', HEAD, (228.5, 123.0, 12.6), 0.4, 'crane', 'back stay')
S0, S1 = 3.4, 19.0                                                     # YARD-05: only the root is cased; the outer 40 m keeps the P1 amber
obox('Edge', PIVOT + AX * (S0 + S1) / 2, AX, BOOM_U, 1.18, 1.18, (S1 - S0) / 2, 'crane', 'boom root casing')
for s in (S0, (S0 + S1) / 2, S1):
    obox('HardSteel', PIVOT + AX * s, AX, BOOM_U, 1.34, 1.34, 0.35, 'crane', 'boom frame')
for s in (30.0, 50.0):                                                 # where the pendant stays land
    obox('HardSteel', PIVOT + AX * s, AX, BOOM_U, 1.34, 1.34, 0.45, 'crane', 'stay collar')
obox('Porcelain', pv + HD * 1.7 + (0, 0, 17.85), SD, HD, 0.6, 0.6, 1.1, 'crane', 'winch drum')
strut('Edge', (195.0, 165.0, 23.6), (195.0, 165.0, 13.9), 0.4, 'crane', 'hoist line')
slab('HardSteel', np.array([194.15, 164.15, 13.0]), np.array([195.85, 165.85, 14.3]), 'crane', 'hook sheave block')
obox('HardSteel', PIVOT + AX * 58.3, AX, BOOM_U, 1.3, 1.3, 0.8, 'crane', 'boom head block')

# ================================================================ link truss: chord casings, yard bearing, hub root
d = TB - TA; tax = nrm(d)
o = np.array([tax[1], -tax[0] - tax[2], tax[1]]); tu = nrm(o); tv = np.cross(tax, tu)   # K.frame for a y-dominant axis
CS = [tu * 2.5 + tv * 2.5, -tu * 2.5 + tv * 2.5, -tu * 2.5 - tv * 2.5, tu * 2.5 - tv * 2.5]   # bottom, +x, top, -x
for k in CS:
    obox('Edge', (TA + TB) / 2 + k, tax, tu, 0.38, 0.38, float(np.linalg.norm(d)) / 2, 'truss', 'chord casing')
strut('Edge', (171.0, 87.0, -10.0), (179.0, 87.0, -10.0), 0.9, 'truss', 'bearing header')
strut('Edge', TA + CS[1], (185.0, 87.0, -24.9), 0.6, 'truss', 'bearing strut', ref=(0, 1, 0))
strut('Edge', TA + CS[3], (174.2, 87.0, -23.4), 0.6, 'truss', 'bearing strut', ref=(0, 1, 0))
slab('HardSteel', np.array([174.3, 20.5, -11.3]), np.array([177.6, 21.9, -8.7]), 'truss', 'hub shoe')
t = (32.0 - TA[1]) / d[1]
for k, z in ((CS[2], -1.6), (CS[0], -18.4)):
    strut('Edge', TA + d * t + k, (171.9, 24.0, z), 0.6, 'truss', 'root kicker', ref=(1, 0, 0))

# ================================================================ emit
BARECELLS = ' '.join('%sy:%d.%d' % ('+' if j else '-', i, l) for j in (1, 0) for l in range(3) for i in range(5) if LOT[j][l][i] is BARE)
ORDER = ['Seal', 'HardSteel', 'Primer', 'Porcelain', 'Edge']
OPEN = {None: 0, '-y': 1, '+y': 2, '-x': 3, '+x': 4, '-z': 5, '+z': 6}     # site face -> UE face code (-X +X -Y +Y -Z +Z)


def ue(p):
    return np.array([p[1], p[0], p[2]]) * 100.0


def emit():
    L = ['// ZG-K01-FIRSTHAUL-YARD-05: W02 Meadow StorageYard and its link truss, visual dress.',
         '// Replaces the YARD-04 storageYard; embed one or the other, never both.',
         '// Generated by source/yard_build.py from the P1 site coordinates; edit there, not here.',
         '// FreightHangar centimetres, UE(x,y,z)=site(y,x,z)*100. Existing slots only, no lamp,',
         '// glass or crop slot. Metal::mount keeps the batch without collision or shadow.',
         '// Warm lots are P1 containers left bare (no panel, hardware only): ' + BARECELLS + '.',
         'static void storageYard(Metal& M){',
         '    // Slot, face left open against the P1 solid (0 none, 1..6 = -X +X -Y +Y -Z +Z), min, max.',
         '    struct Slab{uint8 Slot,Open;int32 Low[3],High[3];};',
         '    static const Slab Slabs[]={']
    last = None
    for p in P:
        if p['kind'] != 'slab':
            continue
        if p['group'] != last:
            last = p['group']; L.append('        // ' + last)
        a, b = ue(p['a']), ue(p['b']); lo, hi = np.minimum(a, b), np.maximum(a, b)
        L.append('        {%s,%d,{%d,%d,%d},{%d,%d,%d}}, // %s' % ((p['mat'], OPEN[p['open']]) + tuple(int(round(v)) for v in lo) + tuple(int(round(v)) for v in hi) + (p['name'],)))
    L += ['    };',
          '    // Slot, centre, unit run, unit side, half side / half depth / half run. All closed.',
          '    struct Strut{uint8 Slot;float Centre[3],Run[3],Side[3],Half[3];};',
          '    static const Strut Struts[]={']
    last = None
    for p in P:
        if p['kind'] != 'strut':
            continue
        if p['group'] != last:
            last = p['group']; L.append('        // ' + last)
        c = ue(p['c']); ax = ue(p['axis']) / 100.0; sd = ue(p['side']) / 100.0
        L.append('        {%s,{%.2ff,%.2ff,%.2ff},{%.6ff,%.6ff,%.6ff},{%.6ff,%.6ff,%.6ff},{%.1ff,%.1ff,%.2ff}}, // %s' % (
            (p['mat'],) + tuple(c) + tuple(ax) + tuple(sd) + tuple(h * 100 for h in p['h']) + (p['name'],)))
    L += ['    };',
          '    auto shell=[&](int Slot,V3 C,V3 U,V3 V,V3 W,int Open){',
          '        const V3 Half[3]={U,V,W};',
          '        for(int a=0;a<3;a++)for(int s:{-1,1}){',
          '            if(Open==a*2+(s>0?2:1))continue;',
          '            const V3 N=Half[a]*s,P=Half[(a+1)%3],Q=Half[(a+2)%3];',
          '            M.Sections[Slot].quad(C+N-P-Q,C+N+P-Q,C+N+P+Q,C+N-P+Q,N);',
          '        }',
          '    };',
          '    for(const auto& Row:Slabs){',
          '        const V3 A(Row.Low[0],Row.Low[1],Row.Low[2]),B(Row.High[0],Row.High[1],Row.High[2]),H=(B-A)*.5;',
          '        shell(Row.Slot,(A+B)*.5,V3(H.X,0,0),V3(0,H.Y,0),V3(0,0,H.Z),Row.Open);',
          '    }',
          '    for(const auto& Row:Struts){',
          '        const V3 Run(Row.Run[0],Row.Run[1],Row.Run[2]),Side(Row.Side[0],Row.Side[1],Row.Side[2]);',
          '        shell(Row.Slot,V3(Row.Centre[0],Row.Centre[1],Row.Centre[2]),Side*Row.Half[0],(Run^Side)*Row.Half[1],Run*Row.Half[2],0);',
          '    }',
          '}', '']
    with open(os.path.join(OUT, 'yard.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L))
    return len([p for p in P if p['kind'] == 'slab']), len([p for p in P if p['kind'] == 'strut'])


if __name__ == '__main__':
    print('slabs %d struts %d -> yard.inl' % emit())
