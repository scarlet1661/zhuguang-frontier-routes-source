# 砾环 right wall N1-N3 shoulder block (Claude, v11 after the MAIN719 brief): convex cutters (site m), planes [nx, ny, nz, d], inside when n.x <= d.
# Removal only, inside the Foreground660 envelope. Seen from the 734 m approach camera (+x, +y = screen left):
#   top    : below the pad edge (x PX, z PZ) the rounded lip becomes one planar top face falling to the block's front edge (x XF, z ZT)
#   front  : the block's thick face, flat at x XF from the top edge down to the plinth top z ZFOOT; towards the ship (+y) it splays back
#            out into the continuous original wall (merge end)
#   notch  : at the far end (-y) a deep notch y [YN1, YN0] back to x XN separates the block from the far buttress; the block's front
#            edge overlaps the receding mother rock behind it, which lies in the buttress's real shadow
# Usage: python make_params11.py <out json>
import sys, json
import numpy as np
PX, PZ, XF, ZT = 245.0, -7.0, 279.0, -18.0
ZFOOT, TF = -62.0, 0.1
YM0, YM1, KM = -54.0, -44.0, 1.6           # merge splay: x >= XF + KM*(y - YM0) for y > YM0, reaching the natural wall near YM1
YN0, YN1, XN = -86.0, -93.0, 262.0
YL, XOUT, ZTOP = -36.0, 400.0, 20.0
s = (ZT - PZ) / (XF - PX)                  # top face slope (negative)
SY, FY, PY_ = 0.19, 0.16, 0.09              # break the box: top edge falls towards the far end, front face yawed, plinth top tilts the other way
# top face: z = PZ + s (x - PX) + SY (y - YM0)
top_plane = [s, SY, -1.0, -(PZ - s * PX - SY * YM0)]   # removed above
below_top = [-s, -SY, 1.0, PZ - s * PX - SY * YM0]
# front: x >= XF + FY (y - YC)  (YC = block middle): yawed so the far end stands slightly further back
YC = -70.0
front_plane = [-1.0, FY, 0.0, -(XF - FY * YC)]
# plinth top: z >= ZFOOT - TF (x - XF) - PY_ (y - YC)... rising towards the far end: z >= ZFOOT - TF (x - XF) + PY_ (YC - y) * -1
plinth = [-TF, -PY_, -1.0, -(ZFOOT + TF * XF + PY_ * YC)]
merge = [-1.0, KM, 0.0, -(XF - KM * YM0)]   # x >= XF + KM (y - YM0)
KT = 5.0; merge_top = [-1.0, KT, 0.0, -(PX - KT * YM0)]   # top face also runs out into the natural lip towards the ship: x >= PX + KT (y - YM0)
cut_top = dict(name='shoulder top', planes=[top_plane, [-1.0, 0, 0, -(PX - 20.0)], [1.0, 0, 0, XOUT], [0, 0, 1.0, ZTOP], [0, -1.0, 0, -YN1], [0, 1.0, 0, YL], merge_top],
               faceNames=['shoulder top face', 'pad edge', 'x out', 'z top', 'far end', 'ship end', 'top merge'])
cut_front = dict(name='shoulder front', planes=[front_plane, [1.0, 0, 0, XOUT], [0, 0, 1.0, ZTOP], plinth, [0, -1.0, 0, -YN1], [0, 1.0, 0, YL], merge],
                 faceNames=['shoulder front face', 'x out', 'z top', 'plinth top', 'far end', 'ship end', 'merge face'])
cut_notch = dict(name='far notch', planes=[[-1.0, 0, 0, -XN], [1.0, 0, 0, XOUT], below_top, plinth, [0, 1.0, 0, YN0], [0, -1.0, 0, -YN1]],
                 faceNames=['receding back wall', 'x out', 'notch under top plane', 'notch floor', 'block far end', 'buttress side'])
json.dump(dict(note='site m; removal only inside the Foreground660 envelope; shoulder block y [%.0f, %.0f]; top face from the pad edge (x %.0f, z %.0f) to the front edge (x %.0f, z %.0f); front face x %.0f down to the plinth top z %.1f; ship-side merge splay 1:%.1f from y %.0f; far notch y [%.0f, %.0f] back to x %.0f' % (YN0, YM0, PX, PZ, XF, ZT, XF, ZFOOT, KM, YM0, YN1, YN0, XN),
               numbers=dict(padEdge=[PX, PZ], frontEdge=[XF, ZT], frontX=XF, plinthTopZ=ZFOOT, plinthSlope=TF, mergeFromY=YM0, mergeSplay=KM, notchY=[YN1, YN0], notchBackX=XN, blockY=[YN0, YM0],
                            topFallPerMY=SY, frontYaw=FY, plinthTiltY=PY_, blockMidY=YC),
               cutters=[cut_top, cut_front, cut_notch]), open(sys.argv[1], 'w'), indent=1)
print('ok slope', s)
