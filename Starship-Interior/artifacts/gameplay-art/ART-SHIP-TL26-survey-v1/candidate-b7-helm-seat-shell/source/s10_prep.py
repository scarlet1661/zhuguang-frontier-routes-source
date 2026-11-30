# TL26 helm swivel seat, version A (Claude): what the package needs besides its own renders.
#   - this model composited on the client capture r2-helm-walk-in (light fitted to that capture, smooth tone curve, revealed window / ground / reveal pixels filled from the capture), and capture | composite
#   - the choice images the user picked A from; data/client-light.json; data/walkin-figures.json (seat pixels at the walk-in camera, old | new)
# Usage: python s10_prep.py <work dir> <h dir> <capture png> <inspection-plan.json> <capture-scene pieces.npz (b3-g2)> <B6-R1 pieces.npz>
import sys, os, json, shutil, subprocess, collections
sys.dont_write_bytecode = True
import numpy as np
W, HD, CAP, PLAN, NR, N6 = sys.argv[1:7]; j = os.path.join; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); jl = lambda p: json.load(open(p, encoding='utf-8'))
import b2_kit as K
import w1_view as V
env = dict(os.environ, TL26_SHOT='r2-helm-walk-in', TL26_FILL='none,Hull_Crew/*,Interior_Crew/liner')
def run(*a): o = subprocess.run([sys.executable, '-B'] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace', env=env); print(o.stdout.strip()[-400:], o.stderr.strip()[-400:])
run(j(HERE, 'v4_comp.py'), 'comp', CAP, j(HD, 'R', 'views', 'raw', 'B5_walkin_mat_R.png'), j(HD, 'F', 'views', 'raw', 'B5_walkin_mat_F.png'), NR, j(W, 'data', 'pieces.npz'), PLAN, j(HD, 'curve_pow.json'), j(W, 'views', 'C_r2-helm-walk-in_on_capture.png'))
run(j(HERE, 'g5_pair.py'), j(W, 'views', 'C_pair_capture_composite.png'), '听澜 TL-26 · 驾驶舱通道机位 r2-helm-walk-in · 720p 原大 · 左为客户端实拍（旧椅、旧驾驶台），右为本版合成在该实拍上（预览，非实拍）', CAP, '改前 · 客户端实拍', j(W, 'views', 'C_r2-helm-walk-in_on_capture.png'), '改后 · 薄壳椅 + 现行驾驶台 · 以实拍为底合成')
for src, dst in (('H_A_r2-helm-walk-in.png', 'CHOICE_A_r2-helm-walk-in.png'), ('H_B_r2-helm-walk-in.png', 'CHOICE_B_r2-helm-walk-in.png'), ('H_A_close_rear_oblique.png', 'CHOICE_A_close_rear_oblique.png'), ('H_B_close_rear_oblique.png', 'CHOICE_B_close_rear_oblique.png'), ('H_AB_overview.png', 'CHOICE_AB_overview.png')): shutil.copy2(j(HD, src), j(W, 'views', dst))
sh = {s['name']: s for s in jl(PLAN)['shots']}['r2-helm-walk-in']; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], 1280, 720); F = {}; SIL = None
for tag, npz in (('oldSeat', N6), ('thisSeat', j(W, 'data', 'pieces.npz'))):
    S = K.Pieces(npz); T, O = S.tris(~np.isin(S.part, ['SM_TL26_Glass']), xf); ib = V.raster(cam, T, O)[0]; seat = np.isin(ib, np.flatnonzero(S.part == 'SM_TL26_HelmSeat')); F[tag] = {'seatPixels': int(seat.sum()), 'byPiece': dict(collections.Counter(str(S.piece[i]) for i in ib[seat]).most_common(10))}
    if SIL is None: SIL = seat
    else: thr = SIL & ~seat; F[tag]['oldSilhouetteNowShowingWhatIsBehind'] = int(thr.sum())
json.dump({'schema': 'tl26-walkin-figures/1', 'camera': 'r2-helm-walk-in, 1280 x 720, nearest surface per pixel centre (geometry), both in the B6-R1 ship (current console)', **F}, open(j(W, 'data', 'walkin-figures.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
fit = jl(j(HD, 'lightfit_helm2.json')); cur = jl(j(HD, 'curve_pow.json')); rig = jl(j(HD, 'rig.json'))
json.dump({'schema': 'tl26-client-light/1', 'capture': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch04Scope/shipping/before/720/r2-helm-walk-in.png (the scene of candidate-b3-g2-glovebox-a: old console, old seat)', 'method': 'one light fitted on a coarse pixel grid: first hit, Lambert, shadow ray; score = correlation with the linearised capture (v1_lightfit.py, TL26_SHOT=r2-helm-walk-in)',
           'fitted': {'kind': 'point light high in the helm', 'positionUECm': rig['lights'][0][:3], 'bestCandidates': fit['best'][:5], 'samples': fit['samples']}, 'simulation': {'rig': rig, 'hidden': 'SM_TL26_Glass (the canopy glass does not show in the capture)'},
           'toneCurve': {'kind': 'smooth power law y = k x^g fitted to the bin medians (TL26_CURVE=power)', 'power': cur.get('power'), 'fit': cur.get('fit')},
           'composite': 'capture pixels everywhere; where the nearest surface changed: the simulation through the curve; where only the shading changed: capture times the ratio; revealed ground, reveal and lining pixels (and a 3 px rim) copied from the nearest unchanged capture pixel of the same surface straight above (TL26_FILL)',
           'limits': ['a fit, not the engineering light list', 'no bounce light in the simulation', 'the console in the composite is the current one (batch 04 group 2) drawn by the simulation; the capture still shows the old console']}, open(j(W, 'data', 'client-light.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('prep done', json.dumps(F)[:600])
