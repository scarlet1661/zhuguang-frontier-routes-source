# MAIN716 berth-door frame (Claude): frame block + cutters for the industrial-port private 004 (SM_W05_Spine_Walls), in 004 raw FBX cm.
# Station cm (UE): passage |x| < 200 below z 135.5 (clear 400 / 300.5); hall wall 006 face y 9900 (opening |x| 218, lintel z 136, y 9882-9898);
# sign 021 y 9902-9910, z 168-212.  Section (same on both jambs and the head, mitred by one funnel):
#   inner edge  : step face (+y) at y = YI from the passage line out to D0 (x 200 -> 200 + D0; head z 135.5 -> 135.5 + D0)
#   fold-in wall: 45 deg reveal from y YI to YO
#   outer edge  : frame face (+y) at y = YO, band BW wide on the jambs; the head stops at ZTOP (below the sign)
# Usage: python f0_prep.py <params.json> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import f_common as C
PR = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
r = C.rows(); row = r['004']; V, T, _, _ = C.readfbx(C.SRC['004']); np.savez(os.path.join(OUT, '004_raw.npz'), V=V, F=T)
YI, YO, D0, BW, ZTOP, YB = PR['yInner'], PR['yOuter'], PR['innerStep'], PR['band'], PR['zTop'], PR['yBack']
XW, ZC, ZF = 200.0, 135.5, -173.5
XO = XW + D0 + (YO - YI)                              # frame face inner edge (end of the 45 deg reveal)
box = lambda x0, x1, y0, y1, z0, z1: [[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
block = box(-(XO + BW), XO + BW, YB, YO, ZF, ZTOP)
passage = box(-XW, XW, YI - 60, YI + 1, -400, ZC)
ext = 40.0                                             # funnel continues 45 deg in front of the frame face
fun = []
for y, grow in ((YI, 0.0), (YO + ext, YO + ext - YI)):
    hx = XW + D0 + grow; zt = ZC + D0 + grow
    fun += [[sx * hx, y, z] for sx in (-1, 1) for z in (-400, zt)]
toraw = lambda P: C.to_raw(np.array(P, float), row).tolist()
json.dump(dict(params=PR, ue=dict(block=block, passage=passage, funnel=fun), raw=dict(block=toraw(block), passage=toraw(passage), funnel=toraw(fun))), open(os.path.join(OUT, 'solids.json'), 'w'), indent=1)
print('frame face inner edge |x| %.1f, outer |x| %.1f, head reveal top z %.1f, block top z %.1f' % (XO, XO + BW, ZC + D0 + (YO - YI), ZTOP))
