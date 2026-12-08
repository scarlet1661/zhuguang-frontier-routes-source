# ART-FUT-SHIP-PARTNER-01 (Claude, concept): proportion models of two HEAVY CONTRACT PARTNERS (ArtRequests ship table, ART-FUT-SHIP-PARTNER:
# "阶段7以后，远期储备；合同对象外观、泊位/补给挂点、必要远近LOD，不先造全内饰；护航/补给任务范围确定；不可拥有时不做驾驶舱/购买按钮").
# Exterior only, lofts and boxes, to compare silhouettes and mark CANDIDATE interface zones - not installable meshes: no collision, sockets,
# LOD, UV. Sizes are proportion assumptions inside the 重型 150-400 m bracket of 总体策划 6.1. Frame = metres, x starboard, y nose, z up.
#   大宗货轮 BF - escort / transfer contract partner: a long truss spine carrying container module blocks, bridge block forward, drive block aft
#   矿业母船 MM - resupply contract client: a deep ore hull with a forward processing "jaw", side craft bays and tall radiator vanes
from ship_roles_models import keyed, circ, Parts, loft, ext_x, ext_z, rect, octa, soup, bounds
def box(x0, x1, y0, y1, z0, z1): return ext_z([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def freighter():
    P = Parts()
    P.add("spine", "hull", box(-4, 4, -128, 130, 16, 24))
    mods = []
    for k in range(12):
        y0 = -120 + k * 20.5
        for x0, x1 in ((-23, -5), (5, 23)): mods += box(x0, x1, y0, y0 + 18.5, 9, 31)
        mods += box(-4.5, 4.5, y0, y0 + 18.5, 24.5, 33)
    P.add("modules", "cargo", mods)
    P.add("bridge", "bridge", keyed([(130, 18, 22, 22), (146, 16, 18, 24), (152, 6, 6, 26)]))
    P.add("bridge_glass", "canopy", loft(144, [(-6, 30), (6, 30), (5, 32.5), (-5, 32.5)], 150.5, [(-3, 26.5), (3, 26.5), (2.5, 28), (-2.5, 28)]))
    P.add("drive_block", "propulsion", keyed([(-150, 30, 26, 20), (-128, 34, 30, 20)]))
    for cx, cz in ((-9, 13), (9, 13), (-9, 27), (9, 27)): P.add("noz_%d_%d" % (cx, cz), "nozzle", keyed([(-156, 8, 8, cz), (-150, 10, 10, cz)], cx=cx))
    collar = []
    for yc in (-22, 38): collar += ext_x([(yc - 3, 12), (yc + 3, 12), (yc + 3, 28), (yc - 3, 28)], -27.5, 27.5)
    P.add("transfer_collars", "transfer", collar)
    P.add("mooring", "mooring", box(-2, 2, 152, 160, 22, 26) + box(-2, 2, -164, -156, 18, 22))
    P.add("beacons", "beacon", box(-1, 1, 151, 153, 36, 39) + box(-1, 1, -150, -148, 33, 36))
    return P
def mothership():
    P = Parts()
    P.add("hull", "hull", keyed([(-95, 44, 40, 28), (-60, 60, 52, 30), (60, 60, 52, 30), (80, 50, 44, 28)]))
    P.add("jaw", "processing", keyed([(80, 50, 44, 28), (100, 44, 30, 22), (112, 30, 14, 16)]) + box(-26, -16, 86, 118, 4, 14) + box(16, 26, 86, 118, 4, 14))
    P.add("bridge", "bridge", keyed([(-20, 18, 12, 60), (10, 18, 12, 60), (16, 12, 8, 59)]))
    P.add("bridge_glass", "canopy", loft(9, [(-8, 62), (8, 62), (6, 64.5), (-6, 64.5)], 15.5, [(-5, 59), (5, 59), (4, 61), (-4, 61)]))
    bays = []
    for side in (1, -1): bays += box(min(30 * side, 36 * side), max(30 * side, 36 * side), -30, 30, 14, 34)
    P.add("craft_bays", "bays", bays)
    vanes = []
    for yc in (-70, -46, -22):
        for side in (1, -1): vanes += box(min(4 * side, 6 * side), max(4 * side, 6 * side), yc - 7, yc + 7, 54, 90)
    P.add("radiators", "radiator", vanes)
    P.add("resupply_port", "transfer", box(-8, 8, -84, -72, 52, 60) + ext_x([(-80, 22), (-70, 22), (-70, 36), (-80, 36)], 25.5, 28.5))
    P.add("drives", "propulsion", keyed([(-112, 30, 28, 28), (-95, 44, 40, 28)]))
    for cx in (-9, 9): P.add("noz_%d" % cx, "nozzle", keyed([(-118, 10, 10, 28), (-112, 12, 12, 28)], cx=cx))
    P.add("mooring", "mooring", box(-2, 2, -126, -118, 26, 30) + box(-2, 2, 112, 120, 15, 19))
    P.add("beacons", "beacon", box(-1, 1, 14, 16, 66, 69) + box(-1, 1, -100, -98, 44, 47))
    return P
