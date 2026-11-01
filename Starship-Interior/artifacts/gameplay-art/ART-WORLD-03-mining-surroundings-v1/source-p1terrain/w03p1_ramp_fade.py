# ART-WORLD-03 P1 terrain trial (Claude): local candidate for the dump-ramp top (read-only; writes only to --out). The P0 height
# function applies the ramp clamp (road at rh, cut / fill slopes beside it) for -5 m < s < L + 5 m and switches it off outright at
# the top end, which leaves a vertical step beside the road (up to ~7.6 m). The candidate keeps the P0 function unchanged for
# s <= L + 5 m and fades the clamp out over F metres beyond it (smoothstep); nothing else changes (ramp start, pit, pad, zones).
# For F in 10 / 20 / 30 / 40 m: step across the cut, steepest slope in the changed area, changed area and largest change, flat-zone
# and analytic-line reference points touched; the shortest F that keeps the changed slopes below the ramp's 55 deg cut slope gets a
# 1 m local raster (P0 / candidate) for review. Not formal geometry.
# Usage: python w03p1_ramp_fade.py --prep PREP --p0 STAGING_P0 --root 游戏 --out DIR
import sys, os, json, math, argparse
import numpy as np
ap = argparse.ArgumentParser()
for a in ('prep', 'p0', 'root', 'out'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); PREP, P0 = os.path.realpath(A.prep), os.path.realpath(A.p0); OUT = os.path.realpath(A.out)
for d in (PREP, P0, os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), OUT])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('--out must be outside %s' % d)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K
BE = json.load(open(os.path.join(PREP, 'data', 'bench-edges.json'), encoding='utf-8'))
R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); L = float(np.linalg.norm(b - a)); u = (b - a) / L; nv = np.array([-u[1], u[0]])


class Fade(K.Ground):
    """P0 Ground with the ramp clamp faded out over F m beyond s = L + 5 m (unchanged elsewhere)"""
    F = 20.0

    def ramp_clamp(self, P, H):
        s = (P - a) @ u; l = np.abs((P - a) @ nv); rh = R['h0'] + (R['h1'] - R['h0']) * np.clip((s - R['flat']) / (L - R['flat']), 0, 1)
        ex = np.maximum(l - R['hw'], 0); Hc = np.where(l <= R['hw'], rh, np.clip(H, rh - ex * R['fill'], rh + ex * R['cut']))
        w = np.where(s <= -5, 0.0, np.where(s < L + 5, 1.0, 1.0 - K.smooth(L + 5, L + 5 + self.F, s)))
        return H + w * (Hc - H)


G0, GF = K.Ground(A.root), Fade(A.root)
ss, ll = np.arange(L - 30.0, L + 5.0 + 70.0, 1.0), np.arange(-95.0, 95.01, 1.0); S_, L_ = np.meshgrid(ss, ll)
PW = a + S_.ravel()[:, None] * u + L_.ravel()[:, None] * nv; z0 = G0.height(PW).reshape(S_.shape)


def slope_deg(Z):
    gy, gx = np.gradient(Z, 1.0); return np.degrees(np.arctan(np.hypot(gx, gy)))


cut = np.argmin(np.abs(ss - (L + 5.0))); s0 = slope_deg(z0); rows = []
flat_pts = PW[G0.zone_distance(PW) <= K.FLAT_IN]
ref = {nm: np.array(ln['pointsB'], float) for nm, ln in BE['analyticLines'].items()}
for F in (10.0, 20.0, 30.0, 40.0):
    GF.F = F; zf = GF.height(PW).reshape(S_.shape); dz = zf - z0; ch = np.abs(dz) > 0.05; sf = slope_deg(zf)
    stepP0 = float(np.abs(z0[:, cut + 1] - z0[:, cut - 1]).max()); stepF = float(np.abs(zf[:, cut + 1] - zf[:, cut - 1]).max())
    touched = {}
    for nm, P in ref.items():
        d = np.abs(GF.height(P[:, :2]) - G0.height(P[:, :2]))
        if (d > 1e-3).any():
            touched[nm] = {'points': int((d > 1e-3).sum()), 'of': len(P), 'maxChangeM': round(float(d.max()), 3)}
    flatd = float(np.abs(GF.height(flat_pts) - G0.height(flat_pts)).max()) if len(flat_pts) else 0.0
    rows.append({'fadeM': F, 'stepAcrossCutM': {'P0': round(stepP0, 2), 'candidate': round(stepF, 2)},
                 'steepestSlopeInChangedAreaDeg': {'P0': round(float(s0[ch].max()), 1) if ch.any() else None, 'candidate': round(float(sf[ch].max()), 1) if ch.any() else None},
                 'changedAreaM2': int(ch.sum()), 'largestChangeM': round(float(np.abs(dz).max()), 2), 'flatZoneMaxChangeM': flatd, 'analyticReferencePointsTouched': touched})
    print('F', F, json.dumps(rows[-1], ensure_ascii=False)[:400], flush=True)
# choice: the shortest fade (least change) whose steepest changed slope stays below the ramp's own cut slope (55 deg); the dump
# tier faces (37.6 deg) cannot be the bound: the faded area already holds tier faces and the 55 deg cut it blends out of
tier = math.degrees(math.atan(R['cut'])); ok = [r for r in rows if r['steepestSlopeInChangedAreaDeg']['candidate'] is not None and r['steepestSlopeInChangedAreaDeg']['candidate'] <= tier]
pick = (ok[0] if ok else rows[-1])['fadeM']; GF.F = pick; zf = GF.height(PW).reshape(S_.shape)
np.savez_compressed(os.path.join(OUT, 'ramp-fade-raster.npz'), s_m=ss, l_m=ll, xB=PW[:, 0].reshape(S_.shape), yB=PW[:, 1].reshape(S_.shape), z_p0=z0, z_candidate=zf,
                    note=np.array('1 m raster in ramp coordinates (s along a->b, l to the left); B frame metres; candidate fade %.0f m' % pick))
json.dump({'note': 'local candidate only (not formal geometry, not in the trial LODs): fade the dump-ramp clamp out beyond s = L + 5 m',
           'ramp': {'a': list(a), 'b': list(b), 'lengthM': round(L, 2), 'cutAtS': round(L + 5, 2)}, 'candidates': rows, 'rampCutSlopeDeg': round(tier, 1),
           'chosenFadeM': pick, 'rule': 'shortest fade (least change) whose steepest changed slope <= the ramp cut slope (55 deg)',
           'unchanged': 'P0 height function for s <= L + 5 m (ramp, road edges, cut / fill lines), the ramp start, pit, pad and every preserved zone',
           'ifAdopted': 'the analytic reference points listed as touched move with it: a new prep issue of bench-edges.json, with the formal geometry release'},
          open(os.path.join(OUT, 'ramp-fade-candidate.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_RAMP_FADE chosen', pick, flush=True)
