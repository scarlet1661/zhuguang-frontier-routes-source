# ART-FUT-SHIP-SKIFTS-01 (Claude, concept): proportion models of the port / transfer boats (ArtRequests ship table, ART-FUT-SHIP-SKIFTS:
# "阶段2可选陈设、阶段7接驳候选，等实际任务；可共享家族语言，按任务先做外观；与阶段4敌方截击艇分开编号和用途"). Lofts and extrusions only,
# drawn in the PARKED DISPLAY state (opaque cab glazing, doors shut, skids down) - not installable meshes: no collision, sockets, LOD, UV.
# Sizes are proportion assumptions inside the 艇级 8-14 m bracket of 总体策划 6.1. World frame = Blender metres: x starboard, y nose, z up.
#   蜂鸟 HB (hummingbird) - port transfer shuttle: a short cargo cabin with a cab, four lift ducts carried ABOVE the roof on outriggers
#                           (top view: four rings at the corners; front view: a wide flat bar over a box - not the GP-007 trident / H)
#   啄木鸟 WP (woodpecker) - port repair boat: a compact wedge, ONE stowed tool "beak" along the nose and one work-lamp crest; tool bays
#                           are zones on the role board, not extra arms
import math
from ship_roles_models import keyed, circ, dome, Parts, loft, ext_x, ext_z, rect, octa, mirror_x, soup, bounds
def duct(cx, cy, z0, z1, r, t=.16):
    """a lift duct: thin cylindrical ring (outer wall) plus a hub disc - drawn as two closed extrusions"""
    return ext_z(circ(cx, cy, r, 24), z0, z1) + ext_z(circ(cx, cy, r * .28, 12), z0 - .05, z1 + .05)
def skids(xs, y0, y1, z0=0.0, h=.14, w=.16, struts=()):
    t = []
    for x in xs:
        t += ext_z([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2, y1), (x - w / 2, y1)], z0, z0 + h)
        for ys, ztop in struts: t += ext_z([(x - .07, ys - .07), (x + .07, ys - .07), (x + .07, ys + .07), (x - .07, ys + .07)], z0 + h, ztop)
    return t
def hummingbird():
    P = Parts()
    P.add("cab", "crew", keyed([(5.6, 1.1, .8, 1.75), (4.7, 2.5, 1.9, 1.8), (3.3, 3.1, 2.5, 1.85)]))
    P.add("cabin", "cargo", keyed([(3.3, 3.1, 2.5, 1.85), (2.7, 3.4, 2.7, 1.9), (-3.4, 3.4, 2.7, 1.9), (-4.3, 2.9, 2.3, 1.9)]))
    P.add("tail", "hull", keyed([(-4.3, 2.9, 2.3, 1.9), (-5.4, 1.5, 1.3, 2.0)]))
    P.add("visor", "canopy", loft(3.6, [(-1.3, 2.75), (1.3, 2.75), (1.0, 3.05), (-1.0, 3.05)], 5.0, [(-.7, 2.25), (.7, 2.25), (.5, 2.45), (-.5, 2.45)]))
    for side in (1, -1):
        for yc, nm in ((2.2, "f"), (-2.9, "a")):
            x = 2.75 * side
            P.add("duct_%s_%d" % (nm, side), "lift", duct(x, yc, 3.0, 3.42, .98))
            P.add("outrigger_%s_%d" % (nm, side), "hull", ext_z([(min(.9 * side, x), yc - .14), (max(.9 * side, x), yc - .14), (max(.9 * side, x), yc + .14), (min(.9 * side, x), yc + .14)], 3.05, 3.25))
    P.add("roof_spine", "hull", ext_z([(-.5, -3.2), (.5, -3.2), (.5, 2.6), (-.5, 2.6)], 3.2, 3.3))
    P.add("beacon", "beacon", ext_z([(-.12, -.6), (.12, -.6), (.12, -.3), (-.12, -.3)], 3.3, 3.48))
    P.add("skids", "skid", skids((-1.35, 1.35), -3.6, 3.2, 0.0, struts=((-2.6, .62), (2.3, .62))))
    P.add("aft_vents", "nozzle", keyed([(-5.62, .9, .7, 2.0), (-5.4, 1.0, .8, 2.0)]))
    return P
def woodpecker():
    P = Parts()
    P.add("body", "hull", keyed([(2.9, 1.3, 1.1, 1.45), (2.2, 2.5, 1.9, 1.45), (-2.4, 2.9, 2.3, 1.5), (-3.7, 2.5, 2.1, 1.5), (-4.3, 1.7, 1.5, 1.5)]))
    P.add("visor", "canopy", loft(1.2, [(-1.1, 2.45), (1.1, 2.45), (.85, 2.68), (-.85, 2.68)], 2.6, [(-.8, 2.15), (.8, 2.15), (.55, 2.3), (-.55, 2.3)]))
    P.add("beak", "tool", loft(2.7, rect(-.16, .16, 1.22, 1.52), 5.0, rect(-.12, .12, 1.25, 1.49)) + ext_z([(-.26, 5.0), (.26, 5.0), (.26, 5.45), (-.26, 5.45)], 1.12, 1.62))
    P.add("crest", "lamp", ext_x([(-2.3, 2.7), (-.7, 2.7), (-1.2, 3.55), (-2.0, 3.55)], -.1, .1) + ext_z([(-.32, -1.95), (.32, -1.95), (.32, -1.25), (-.32, -1.25)], 3.5, 3.72))
    for side in (1, -1): P.add("drive_%d" % side, "propulsion", keyed([(-4.75, .7, .7, 1.2), (-4.1, .8, .8, 1.2)], cx=.75 * side))
    P.add("skids", "skid", skids((-1.1, 1.1), -3.2, 2.0, 0.0, struts=((-2.4, .42), (1.4, .42))))
    return P
def human(x=0.0, y=0.0):
    """1.8 m standing figure for scale (body + head), not a character"""
    return keyed([(y - .14, .44, 1.5, .78), (y + .14, .44, 1.5, .78)], cx=x) + dome(x, y, 1.52, [(0, .13), (.12, .14), (.24, .1), (.28, .02)])
