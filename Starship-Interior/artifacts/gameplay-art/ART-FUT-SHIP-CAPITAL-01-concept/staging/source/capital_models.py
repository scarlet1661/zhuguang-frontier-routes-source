# ART-FUT-SHIP-CAPITAL-01 (Claude, concept): proportion models of two CAPITAL / GIANT narrative ships (ArtRequests ship table,
# ART-FUT-SHIP-CAPITAL: "远期叙事，只登记；叙事距离所需剪影/局部访问段；另有任务才制作；世界观身份与访问范围先定；不承诺全舰可走、舰队战或
# 玩家拥有"). 总体策划 6.1: 600 m and up, colony ship / mobile habitat; proposal §9: "环形或城市化外形"; 总体策划 6.2: not every giant is a ring.
# Exterior only, lofts and boxes, to compare silhouettes at narrative distance and mark CANDIDATE zones - not installable meshes: no collision,
# sockets, LOD, UV, no walkable interior. Every size is a proportion assumption. Frame = metres, x starboard, y nose, z up.
#   殖民船 CS   - the ring silhouette: bow shield, long spine, one habitat ring with four spokes, colony module stacks, radiators, drive
#   远征母船 EM - the city silhouette: deep keel hull carrying a skyline of habitat / work towers, a bow main dock, two side berth arms,
#                 ventral radiator fins, drive
import math
from ship_roles_models import keyed, Parts, ext_x, ext_z, octa, loft, soup, bounds
def box(x0, x1, y0, y1, z0, z1): return ext_z([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)
def ring(yc, ri, ro, hw, n=72):
    """habitat ring around the y axis: rectangular (radial x axial) section swept through 360 deg"""
    t = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        P = lambda r, y, a: (r * math.cos(a), y, r * math.sin(a))
        sec = [(ri, yc - hw), (ro, yc - hw), (ro, yc + hw), (ri, yc + hw)]
        for (r0, y0), (r1, y1) in zip(sec, sec[1:] + sec[:1]):
            A, B, C, D = P(r0, y0, a0), P(r1, y1, a0), P(r1, y1, a1), P(r0, y0, a1); t += [(A, B, C), (A, C, D)]
    return t
def colony():
    P = Parts()
    P.add("spine", "hull", box(-12, 12, -470, 600, -12, 12))
    P.add("shield", "shield", loft(596, octa(180, 180), 616, octa(140, 140)) + loft(616, octa(140, 140), 624, octa(60, 60)))
    P.add("hub", "hull", keyed([(214, 70, 70, 0), (286, 70, 70, 0)]))
    P.add("ring", "habitat", ring(250, 200, 232, 34))
    P.add("spokes", "hull", box(35, 200, 243, 257, -7, 7) + box(-200, -35, 243, 257, -7, 7) + box(-7, 7, 243, 257, 35, 200) + box(-7, 7, 243, 257, -200, -35))
    P.add("dock", "dock", keyed([(286, 30, 30, 0), (304, 22, 22, 0)]))
    mods = []
    for k in range(10):
        y0 = -330 + k * 42
        mods += box(14, 46, y0, y0 + 38, -16, 16) + box(-46, -14, y0, y0 + 38, -16, 16) + box(-16, 16, y0, y0 + 38, 14, 46) + box(-16, 16, y0, y0 + 38, -46, -14)
    P.add("modules", "cargo", mods)
    P.add("radiators", "radiator", box(20, 170, -440, -350, -1.5, 1.5) + box(-170, -20, -440, -350, -1.5, 1.5))
    P.add("drive", "propulsion", keyed([(-470, 60, 60, 0), (-490, 120, 120, 0), (-560, 120, 120, 0), (-575, 100, 100, 0)]))
    for cx in (-30, 30):
        for cz in (-30, 30): P.add("noz_%d_%d" % (cx, cz), "nozzle", keyed([(-600, 26, 26, cz), (-575, 32, 32, cz)], cx=cx))
    P.add("beacons", "beacon", box(-2, 2, 604, 610, 90, 104) + box(-2, 2, -540, -534, 60, 72))
    return P
SKYLINE = [40, 70, 100, 55, 130, 85, 60, 110, 75, 45]          # tower heights (m) - a fixed rhythm, tallest core tower added separately
def mothership():
    P = Parts()
    P.add("hull", "hull", keyed([(-400, 130, 90, 0), (-300, 160, 110, 0), (300, 160, 110, 0), (380, 130, 90, 0), (430, 90, 60, -5)]))
    city = []
    for j, (x0, x1) in enumerate(((-70, -26), (-22, 22), (26, 70))):
        for k in range(10):
            y0 = -280 + k * 56; h = SKYLINE[(k + 3 * j) % len(SKYLINE)]
            city += box(x0, x1, y0, y0 + 48, 55, 55 + h)
    city += box(-18, 18, -10, 40, 55, 235)
    P.add("city", "habitat", city)
    P.add("dock", "dock", box(-45, 45, 380, 446, -25, 35))
    berth = []
    for yc in (-120, 120): berth += box(80, 175, yc - 10, yc + 10, -20, -5) + box(160, 178, yc - 45, yc + 45, -30, 5)
    P.add("berths", "berth", berth, both=True)
    fin = [(-380, -55), (-150, -55), (-170, -150), (-360, -150)]
    P.add("radiators", "radiator", ext_x(fin, 38, 42) + ext_x(fin, -42, -38))
    P.add("drive", "propulsion", keyed([(-400, 130, 90, 0), (-440, 150, 100, 0), (-470, 140, 90, 0)]))
    for cx in (-40, 0, 40):
        for cz in (-22, 22): P.add("noz_%d_%d" % (cx, cz), "nozzle", keyed([(-492, 22, 22, cz), (-470, 28, 28, cz)], cx=cx))
    P.add("beacons", "beacon", box(-2, 2, 400, 404, 30, 90) + box(-2, 2, -10, -6, 235, 255))
    return P
