# MAIN681 observation window geometry (Claude): S-frame triangles for the window in the near flat body wall of the shared service module LOD0
# (body faces 2 / 3: plane S y = -81, x 98..142, z 31.5..48.5, outward +y = site +x towards the berth). Opening = MAIN682 option, site Y 84.4..91.6,
# Z 11.9..14.1  ->  S x 106.4..113.6, z 44.05..46.25. Parts: the wall with the hole (4 panels), a 35 cm outer reveal, an inset frame ring 20 cm wide at
# the reveal bottom, a 10 cm inner reveal to the glass plane, a 2 m deep room box, a duty console whose screen hood rises above the sill line and a
# lowered blind in the top of the opening. Every quad is given with its outward normal; role names decide the slot later.
import numpy as np
WY = -81.0; X0, X1, Z0, Z1 = 106.4, 113.6, 44.05, 46.25; D1, FR, D2 = 0.35, 0.20, 0.10; RB = -83.5
def quad(p, n, role): return (np.array(p, float), np.array(n, float), role)
def build():
    Q = []
    for (xa, xb, za, zb) in ((98, 142, 31.5, Z0), (98, 142, Z1, 48.5), (98, X0, Z0, Z1), (X1, 142, Z0, Z1)):   # wall with the hole
        Q.append(quad([(xa, WY, za), (xb, WY, za), (xb, WY, zb), (xa, WY, zb)], (0, 1, 0), 'wall'))
    ya, yb = WY, WY - D1                                                                                          # outer reveal (wall thickness)
    Q.append(quad([(X0, ya, Z0), (X1, ya, Z0), (X1, yb, Z0), (X0, yb, Z0)], (0, 0, 1), 'reveal'))              # sill
    Q.append(quad([(X0, ya, Z1), (X0, yb, Z1), (X1, yb, Z1), (X1, ya, Z1)], (0, 0, -1), 'reveal'))             # head
    Q.append(quad([(X0, ya, Z0), (X0, yb, Z0), (X0, yb, Z1), (X0, ya, Z1)], (1, 0, 0), 'reveal'))              # left jamb
    Q.append(quad([(X1, ya, Z0), (X1, ya, Z1), (X1, yb, Z1), (X1, yb, Z0)], (-1, 0, 0), 'reveal'))             # right jamb
    fx0, fx1, fz0, fz1 = X0 + FR, X1 - FR, Z0 + FR, Z1 - FR                                                       # inset frame ring at y = WY - D1
    for (xa, xb, za, zb) in ((X0, X1, Z0, fz0), (X0, X1, fz1, Z1), (X0, fx0, fz0, fz1), (fx1, X1, fz0, fz1)):
        Q.append(quad([(xa, yb, za), (xb, yb, za), (xb, yb, zb), (xa, yb, zb)], (0, 1, 0), 'frame'))
    yc = yb - D2                                                                                                  # inner reveal to the glass plane
    Q.append(quad([(fx0, yb, fz0), (fx1, yb, fz0), (fx1, yc, fz0), (fx0, yc, fz0)], (0, 0, 1), 'frame'))
    Q.append(quad([(fx0, yb, fz1), (fx0, yc, fz1), (fx1, yc, fz1), (fx1, yb, fz1)], (0, 0, -1), 'frame'))
    Q.append(quad([(fx0, yb, fz0), (fx0, yc, fz0), (fx0, yc, fz1), (fx0, yb, fz1)], (1, 0, 0), 'frame'))
    Q.append(quad([(fx1, yb, fz0), (fx1, yb, fz1), (fx1, yc, fz1), (fx1, yc, fz0)], (-1, 0, 0), 'frame'))
    Q.append(quad([(fx0, yc, fz0), (fx1, yc, fz0), (fx1, yc, fz1), (fx0, yc, fz1)], (0, 1, 0), 'glass'))         # glass plane (left out of the single-grey frame)
    rx0, rx1, rz0, rz1 = 105.4, 114.6, 42.9, 47.3                                                                 # room box behind the glass (inward-facing)
    Q.append(quad([(rx0, RB, rz0), (rx1, RB, rz0), (rx1, RB, rz1), (rx0, RB, rz1)], (0, 1, 0), 'room'))
    Q.append(quad([(rx0, yc, rz0), (rx0, RB, rz0), (rx1, RB, rz0), (rx1, yc, rz0)], (0, 0, 1), 'room'))
    Q.append(quad([(rx0, yc, rz1), (rx1, yc, rz1), (rx1, RB, rz1), (rx0, RB, rz1)], (0, 0, -1), 'room'))
    Q.append(quad([(rx0, yc, rz0), (rx0, yc, rz1), (rx0, RB, rz1), (rx0, RB, rz0)], (1, 0, 0), 'room'))
    Q.append(quad([(rx1, yc, rz0), (rx1, RB, rz0), (rx1, RB, rz1), (rx1, yc, rz1)], (-1, 0, 0), 'room'))
    cx0, cx1, cy0, cy1, cz0, cz1, sz1 = 108.0, 112.0, -82.0, -82.8, rz0, 44.55, 45.25                             # duty console + sloped screen hood
    Q.append(quad([(cx0, cy0, cz0), (cx1, cy0, cz0), (cx1, cy0, cz1), (cx0, cy0, cz1)], (0, 1, 0), 'console'))
    Q.append(quad([(cx0, cy0, cz1), (cx1, cy0, cz1), (cx1, cy1, sz1), (cx0, cy1, sz1)], (0, 0.71, 0.71), 'screen'))
    Q.append(quad([(cx0, cy0, cz0), (cx0, cy0, cz1), (cx0, cy1, sz1), (cx0, cy1, cz0)], (-1, 0, 0), 'console'))
    Q.append(quad([(cx1, cy0, cz0), (cx1, cy1, cz0), (cx1, cy1, sz1), (cx1, cy0, cz1)], (1, 0, 0), 'console'))
    Q.append(quad([(cx0, cy1, cz0), (cx0, cy1, sz1), (cx1, cy1, sz1), (cx1, cy1, cz0)], (0, -1, 0), 'console'))
    by = yc - 0.12                                                                                                # lowered blind in the top of the opening
    Q.append(quad([(fx0 + 0.05, by, 45.45), (fx1 - 0.05, by, 45.45), (fx1 - 0.05, by, fz1 - 0.02), (fx0 + 0.05, by, fz1 - 0.02)], (0, 1, 0), 'blind'))
    return Q
def triangles(Q):
    T = []
    for p, n, role in Q:
        for t in ((0, 1, 2), (0, 2, 3)):
            tri = p[list(t)]
            if np.cross(tri[1] - tri[0], tri[2] - tri[0]) @ n < 0: tri = tri[[0, 2, 1]]
            T.append((tri, n / np.linalg.norm(n), role))
    return T
