# Industrial port trade counter slot (Claude): raw counter mesh -> npz, and the two convex slot cutters (raw FBX cm; x = depth, player side
# -47 = UE -Y; y = length, 0 = under station_trade; z up, top 104.4 / lip 105).
#   section (x, z) of the cut surface at the slot centre: lip remnant top z ZL from the front face to x XF, 45 deg inner fold to the floor
#   z ZF at x XF + (ZL - ZF), floor to x XR, 45 deg rear fold up to the top; both sides flare out 45 deg from the floor half-width HW.
# Usage: python d0_prep.py <params.json> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import c1_cam as C
PR = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
V, T, _, _ = C.readfbx(C.CTR); np.savez(os.path.join(OUT, 'counter_raw.npz'), V=V, F=T)
ZF, ZL, XF, XR, HW, TOP = PR['zFloor'], PR['zLip'], PR['xLipInner'], PR['xFloorRear'], PR['halfWidthFloor'], 110.0
hw = lambda z: HW + (z - ZF)                    # 45 deg side flare
XFF = XF + (ZL - ZF)                            # floor front edge after the 45 deg inner fold
XRT = XR + (TOP - ZF)                           # rear fold at the cutter top (45 deg)
def ring(x, z): return [[x, -hw(z), z], [x, hw(z), z]]
c1 = ring(-60, ZL) + ring(XF, ZL) + ring(-60, TOP) + ring(XF, TOP)                                           # front opening above the lip remnant
c2 = ring(XF, ZL) + ring(XFF, ZF) + ring(XR, ZF) + ring(XRT, TOP) + ring(XF, TOP)                         # tray body
json.dump(dict(params=PR, cutters=[dict(name='front_opening', points=c1), dict(name='tray', points=c2)]), open(os.path.join(OUT, 'cutters.json'), 'w'), indent=1)
print('floor x %.1f..%.1f z %.1f, lip %.1f, half width floor %.1f / top(104.4) %.1f' % (XFF, XR, ZF, ZL, HW, hw(104.4)))
