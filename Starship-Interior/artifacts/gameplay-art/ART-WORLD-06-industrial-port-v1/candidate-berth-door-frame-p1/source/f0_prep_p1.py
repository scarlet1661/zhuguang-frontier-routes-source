import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, r"c:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1\candidate-berth-door-frame-p0\source")
import f_common as C

PR = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)
r = C.rows()
row = r['004']
V, T, _, _ = C.readfbx(C.SRC['004'])
np.savez(os.path.join(OUT, '004_raw.npz'), V=V, F=T)

YI   = PR['yInner']           # 9888.0
YO   = PR['yOuter']           # 9908.0
YH   = PR['yHeadBevelStart']  # 9899.0 (1.0 cm strictly in front of 006 lintel y=9898.0)
YHB  = PR['yHeadBack']        # 9879.5 (flush with 005 ceiling y=9879.5)
ZHBT = PR['zHeadBackTop']     # 149.0  (matches 005 ceiling top z=149.0)
D0   = PR['innerStep']        # 6.0
BW   = PR['band']             # 30.0
ZTOP = PR['zTop']             # 166.0
YB   = PR['yBack']            # 9885.0

XW, ZC, ZF = 200.0, 135.5, -173.5
XO = XW + D0 + (YO - YI)      # 226.0

box = lambda x0, x1, y0, y1, z0, z1: [[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]

# Main frame block (identical to p0) + upper lintel liner extending back to 005 (y=9879.5)
block     = box(-(XO + BW), XO + BW, YB, YO, ZF, ZTOP)
headLiner = box(-218.0, 218.0, YHB, YB + 2.0, ZC, ZHBT)

# Cutters:
# 1. passage: clear opening |x| < 200, z < 135.5 across full doorway depth
passage = box(-XW, XW, YHB - 60.0, YO + 40.0, -400.0, ZC)

# 2. jamb_funnel: exact p0 left/right 45 deg jamb bevels from z=-400 up to z=135.5
ext = 40.0
jamb_fun = []
for y, grow in ((YI, 0.0), (YO + ext, YO + ext - YI)):
    hx = XW + D0 + grow
    jamb_fun += [[sx * hx, y, z] for sx in (-1, 1) for z in (-400.0, ZC)]

# 3. head_bevel: 45 deg top lintel reveal starting at y=YH (9899.0, z=135.5) -> (9908.0, z=144.5),
#    with left/right sides lying EXACTLY on the jamb 45 deg bevel planes (hx = XW + D0 + (y - YI))
#    so the top bevel miters seamlessly into both jamb bevels!
head_fun = []
for y in (YH, YO + ext):
    hx = XW + D0 + (y - YI)
    zt = ZC + (y - YH)
    head_fun += [[sx * hx, y, z] for sx in (-1, 1) for z in (-400.0, zt)]

toraw = lambda P: C.to_raw(np.array(P, float), row).tolist()
solids = dict(
    params=PR,
    ue=dict(block=block, headLiner=headLiner, passage=passage, jambFunnel=jamb_fun, headBevel=head_fun),
    raw=dict(block=toraw(block), headLiner=toraw(headLiner), passage=toraw(passage), jambFunnel=toraw(jamb_fun), headBevel=toraw(head_fun))
)
json.dump(solids, open(os.path.join(OUT, 'solids.json'), 'w'), indent=1)
print(f"PREP_P1_OK: jamb |x| {XO}..{XO+BW}, head bevel y={YH}..{YO} z={ZC}..{ZC+(YO-YH)}, liner y={YHB}..{YH} z={ZC}")