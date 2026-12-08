import sys, math, json, numpy as np
P3 = np.array([[0, 23.87, -1.65], [0, 19.87, -1.65], [0, 15.87, -1.65], [0, 11.87, -1.65], [3.5, 12.0, -1.65], [5.2, 12.0, 0.25]])
P2 = np.array([[110, 280], [171.7, 301.7], [245, 327.3], [325, 355], [225, 387.3], [161.7, 341]])
def basis(yaw, pitch, roll):
    F = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]); R = np.array([-math.sin(yaw), math.cos(yaw), 0.0]); U = np.cross(F, R)
    R2 = R * math.cos(roll) + U * math.sin(roll); U2 = U * math.cos(roll) - R * math.sin(roll); return F, R2, U2
def proj(par, P, hfov=52.0):
    e = par[3:6]; F, R, U = basis(*par[:3]); d = P - e; f = 640 / math.tan(math.radians(hfov / 2))
    x, y, z = d @ F, d @ R, d @ U; return np.c_[640 + f * y / x, 360 - f * z / x]
def solve(par, free, hfov=52.0):
    par = np.array(par, float)
    for it in range(200):
        r = (proj(par, P3, hfov) - P2).ravel(); J = np.zeros((len(r), len(free)))
        for j, k in enumerate(free):
            q = par.copy(); q[k] += 1e-5; J[:, j] = ((proj(q, P3, hfov) - P2).ravel() - r) / 1e-5
        dx = np.linalg.lstsq(J, -r, rcond=None)[0]; par[free] += dx
        if np.abs(dx).max() < 1e-9: break
    return par, np.sqrt(((proj(par, P3, hfov) - P2) ** 2).sum(1))
best = None
for ey in (-18.24, 18.24):
    for y0 in range(-180, 180, 30):
        for p0 in (-20, -35, -50):
            par, res = solve([math.radians(y0), math.radians(p0), 0, 22.56, ey, 11.92], [0, 1, 2])
            if best is None or res.mean() < best[1].mean(): best = (par, res, ey)
par, res, ey = best; print('fixed eye y', ey, 'yaw pitch roll deg', np.degrees(par[:3]).round(2), 'res px', res.round(1))
par6, res6 = solve(par, [0, 1, 2, 3, 4, 5]); print('6dof', np.degrees(par6[:3]).round(2), 'eye', par6[3:].round(2), 'res', res6.round(1))
json.dump({'fixedEye': {'par': par.tolist(), 'res': res.tolist()}, 'free': {'par': par6.tolist(), 'res': res6.tolist()}}, open(sys.argv[1] + r'\pose.json', 'w'), indent=1)
