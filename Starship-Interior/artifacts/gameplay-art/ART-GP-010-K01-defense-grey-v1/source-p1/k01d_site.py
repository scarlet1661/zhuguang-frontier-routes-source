# ART-GP-010-P0 (Claude): the two candidate sites on the current-import K-01 and their conformal adapter plinths. CPU, numpy, read only.
# Site axes are GP007's T1 / T2 (gp007-spec.json k01Turret yM, x = 0) converted to UE cm. The mounting plane of a site is horizontal:
#   plinth bottom vertex z = max(current-import roof under every plinth triangle touching it) + 1 cm clearance  (1 cm ray grid, conservative)
#   mounting plane Zm     = max(bottom z) + 4 cm minimum plate, rounded up to 0.5 cm
# then the plinth + race are checked exactly against every current-import triangle (SAT overlap + exact distance); a vertex of any triangle
# that comes closer than 0.9 cm is raised by 0.5 cm and the check repeats. Nothing of the ship is moved or cut.
# Frames: site B frame = Blender build frame at the mounting plane centre (cm, +X fwd, +Y port, +Z up); UE = origin + (x, -y, z).
import math, json
import numpy as np
import k01_ref as K, k01d_design as D, k01d_geom as G

SITES = ('T1', 'T2')


def site_axes(ship):
    out = {}
    for name, c in ship.gp007['candidates'].items():
        key = name.split()[0]
        out[key] = {'gp007Name': name, 'refAxisM': [0.0, c['yM']], 'ueAxisCm': [round(100.0 * c['yM'], 4), 0.0], 'gp007BaseTopZM': c['baseTopZM'],
                    'gp007BaseUnevenM': c['baseUnevenM'], 'gp007PivotZM': c['pivotZM'], 'gp007MaxMaskDeg': c['maxMaskDeg']}
    assert set(out) == set(SITES), out.keys()
    return out


def ue_to_site(P_, origin):
    return (np.asarray(P_, float) - origin) * np.array([1.0, -1.0, 1.0])


def site_to_ue(P_, origin):
    return np.asarray(P_, float) * np.array([1.0, -1.0, 1.0]) + origin


def roof_grid(ship, X, Y, R, step=1.0):
    us = np.round(np.arange(X - R - 2, X + R + 2 + 1e-9, step), 4); vs = np.round(np.arange(Y - R - 2, Y + R + 2 + 1e-9, step), 4)
    sel = (ship.cur[:, :, 0].max(1) >= us[0]) & (ship.cur[:, :, 0].min(1) <= us[-1]) & (ship.cur[:, :, 1].max(1) >= vs[0]) & (ship.cur[:, :, 1].min(1) <= vs[-1])
    H = K.raymap(ship.cur[sel], 0, 1, 2, us, vs, True)
    return us, vs, H


def tri_max(us, vs, H, P2):
    """max of the height grid over a 2D triangle (grid points inside, with a 1-cell dilation so thin slivers and edges are covered)"""
    x0, x1 = P2[:, 0].min() - 1.0, P2[:, 0].max() + 1.0; y0, y1 = P2[:, 1].min() - 1.0, P2[:, 1].max() + 1.0
    i0, i1 = np.searchsorted(us, x0), np.searchsorted(us, x1, 'right'); j0, j1 = np.searchsorted(vs, y0), np.searchsorted(vs, y1, 'right')
    U, V = np.meshgrid(us[i0:i1], vs[j0:j1]); (ax, ay), (bx, by), (cx, cy) = P2
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    l1 = ((by - cy) * (U - cx) + (cx - bx) * (V - cy)) / den; l2 = ((cy - ay) * (U - cx) + (ax - cx) * (V - cy)) / den; l3 = 1 - l1 - l2
    tol = 1.5 / max(1e-9, math.sqrt(abs(den)))                            # ~1.5 cell dilation in barycentric units
    m = (l1 >= -tol) & (l2 >= -tol) & (l3 >= -tol)
    h = H[j0:j1, i0:i1][m]
    return float(np.nanmax(h)) if np.isfinite(h).any() else -np.inf


def base_tris(bottom_site):
    shs = D.parts(bottom_site)['base']
    return np.vstack([s.V[D.tris_of(s.F)] for s in shs]), shs


def build_site(ship, key, axes):
    X, Y = axes[key]['ueAxisCm']; R = D.P['plinthR']
    us, vs, H = roof_grid(ship, X, Y, R)
    xy, T, per = D.plinth_grid()
    ue_xy = np.stack([X + xy[:, 0], Y - xy[:, 1]], 1)                    # site B y (port) -> UE y
    tmax = np.array([tri_max(us, vs, H, ue_xy[t]) for t in T])
    vmax = np.full(len(xy), -np.inf)
    for t, h in zip(T, tmax):
        vmax[t] = np.maximum(vmax[t], h)
    bottom_abs = vmax + D.P['plinthClear']
    Zm = math.ceil((bottom_abs.max() + D.P['plinthMinT']) * 2.0) / 2.0
    origin = np.array([X, Y, Zm])
    raised = 0
    for it in range(12):                                                  # exact verification of every plinth triangle against the ship
        pl = D.plinth_shell(bottom_abs - Zm); PI = D.tris_of(pl.F); PT = site_to_ue(pl.V, origin)[PI]
        bad = [k for k in range(len(PT)) if (lambda r: r['min'] is not None and r['min'] < 0.9)(G.soup(PT[k:k + 1], ship.cur, 1.0))]
        if not bad:
            break
        idx = np.unique(PI[bad]); idx = idx[idx < len(xy)]
        bottom_abs[idx] += 0.5; raised += len(idx)
        Zm = math.ceil((bottom_abs.max() + D.P['plinthMinT']) * 2.0) / 2.0; origin = np.array([X, Y, Zm])
    bottom_site = bottom_abs - Zm
    BT, shs = base_tris(bottom_site); BU = site_to_ue(BT.reshape(-1, 3), origin).reshape(-1, 3, 3)
    r = G.soup(BU, ship.cur, 30.0)
    # gap between the plinth bottom surface and the roof on the 1 cm grid inside the footprint
    U, V = np.meshgrid(us, vs); rr = np.hypot(U - X, V - Y); inside = rr <= R - 0.5
    bot = K.raymap(BU[:len(D.tris_of(D.plinth_shell(bottom_site).F))], 0, 1, 2, us, vs, False)
    gap = (bot - H)[inside & np.isfinite(bot) & np.isfinite(H)]
    sup = {}
    near = K.tri_box(ship.cur, {'x': (X - R - 1, X + R + 1), 'y': (Y - R - 1, Y + R + 1), 'z': (bottom_abs.min() - 3.0, Zm)}, 0.0)
    for k in ship.cur_ids[near]:
        sup[ship.name(k)] = sup.get(ship.name(k), 0) + 1
    under = (np.hypot(ship.cur[:, :, 0].mean(1) - X, ship.cur[:, :, 1].mean(1) - Y) < R) & (ship.cur[:, :, 2].max(1) < bottom_abs.min() - 3.0)
    below = sorted({(round(float(ship.cur[i][:, 2].max()), 2), ship.name(ship.cur_ids[i]), ship.category(ship.cur_ids[i])) for i in np.nonzero(under)[0]}, reverse=True)[:8]
    return {
        'key': key, 'axes': axes[key], 'originUeCm': [round(float(v), 4) for v in origin], 'mountingPlaneZCm': Zm,
        'roofUnderFootprintCm': {'max': round(float(np.nanmax(H[inside])), 3), 'min': round(float(np.nanmin(H[inside])), 3), 'gridCm': 1.0},
        'plinth': {'radiusCm': R, 'bottomVertexZSiteCm': [round(float(v), 4) for v in bottom_site], 'heightRangeCm': [round(float(-bottom_site.max()), 3), round(float(-bottom_site.min()), 3)],
                   'raisedVertexSteps': raised, 'gapToRoofCm': {'min': round(float(gap.min()), 3), 'max': round(float(gap.max()), 3), 'mean': round(float(gap.mean()), 3)},
                   'exactMinDistanceToShipCm': None if r['min'] is None else round(r['min'], 4), 'overlaps': r['overlaps'],
                   'closestShipObject': None if r['pair'] is None else ship.name(ship.cur_ids[r['pair'][1]]), 'touchingObjects': sup},
        'belowRoofHighestCm': [{'z': z, 'object': n, 'category': c} for z, n, c in below],
        'transform': {'siteToUe': 'UE = originUeCm + (x, -y, z) of the Blender build frame (cm)', 'ueToReference': 'reference m = (Y, X, Z) / 100 of UE',
                      'originReferenceM': [round(float(Y) / 100, 6), round(float(X) / 100, 6), round(float(Zm) / 100, 6)]},
    }, bottom_site, (us, vs, H)
