# TL26 hung suit, cloth revision (Claude): what the package needs besides its own renders.
#   - the B6 frames ("prev") of the engineering camera, the locker oblique and the suit taken out, with their report entries
#   - tone curve refitted on the B6 client capture, this model composited on that capture, capture | composite pair
#   - data/client-light.json and data/suit-figures.json (pixels of the rest pad before / after, what the fit says)
# Usage: python s9_prep.py <B6 work dir> <work dir> <v dir> <B6 client capture png>
import sys, os, json, shutil, subprocess
sys.dont_write_bytecode = True
import numpy as np
R6, W, V, CAP = sys.argv[1:5]; j = os.path.join; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); rr = j(W, 'views', 'raw'); jl = lambda p: json.load(open(p, encoding='utf-8')); py = [sys.executable, '-B']
import b2_kit as K
import w1_view as VW
rep = jl(j(R6, 'views', 'raw', 'render-report-cand.json')); P = []; TAKE = ('B5_locker_cam_mat_cand.png', 'B5_locker_cam_grey_cand.png', 'B5_01_locker_oblique_grey_cand.png', 'B5_13_suit_front_grey_cand.png', 'B5_13_suit_side_grey_cand.png', 'B5_13_suit_back_grey_cand.png', 'B5_04_bay_grey_cand.png')
for r in rep['renders']:
    if r['file'] in TAKE:
        f = r['file'].replace('_cand.png', '_prev.png'); shutil.copy2(j(R6, 'views', 'raw', r['file']), j(rr, f)); P.append({**r, 'file': f, 'tag': 'prev', 'note': r.get('note', '') + '; frame rendered for candidate-b6-port-side-hung-suit (B6)'})
assert len(P) == len(TAKE), len(P)
json.dump({**{k: v for k, v in rep.items() if k != 'renders'}, 'renders': P}, open(j(rr, 'render-report-prev.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
plan = j(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(CAP)))), 'after', 'inspection-plan.json'); sim6 = j(V, 'P', 'views', 'raw', 'B5_locker_cam_mat_P.png'); sim = j(V, 'S', 'views', 'raw', 'B5_locker_cam_mat_S.png'); cur = j(V, 'curve_b6.json')
def run(*a): o = subprocess.run(py + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace'); print(o.stdout.strip()[-400:], o.stderr.strip()[-400:])
run(j(H, 'v4_comp.py'), 'fit', CAP, sim6, j(R6, 'data', 'pieces.npz'), plan, cur, j(V, 'fit_diag_b6.png'))
run(j(H, 'v4_comp.py'), 'comp', CAP, sim6, sim, j(R6, 'data', 'pieces.npz'), j(W, 'data', 'pieces.npz'), plan, cur, j(W, 'views', 'C_r2-entry-locker_on_capture.png'))
run(j(H, 'g5_pair.py'), j(W, 'views', 'C_pair_capture_composite.png'), '听澜 TL-26 · 服装柜原机位 r2-entry-locker · 720p 原大 · 左为 B6 客户端实拍，右为本版在该实拍上的合成（预览，非实拍）', CAP, '改前 · B6 · 客户端实拍', j(W, 'views', 'C_r2-entry-locker_on_capture.png'), '改后 · 本版 · 以实拍为底合成：未改动的像素是实拍本身')
sh = {s['name']: s for s in jl(plan)['shots']}['r2-entry-locker']; xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; cam = VW.Cam(sh['eye'], sh['target'], sh['hfov'], 1280, 720); FIG = {}
for tag, d in (('B6', R6), ('thisRevision', W)):
    S = K.Pieces(j(d, 'data', 'pieces.npz')); T, O = S.tris(~np.isin(S.part, ['SM_TL26_Glass']), xf); ib = VW.raster(cam, T, O)[0]; pc = lambda names: int(np.isin(ib, np.flatnonzero(np.isin(S.piece, names))).sum()); pp = lambda px: int(np.isin(ib, np.flatnonzero(np.array([p.startswith(px) for p in S.piece]))).sum())
    FIG[tag] = {'restPadPixels': pc(['suit_locker_yoke_rest']), 'restMetalPixels': pc(['suit_locker_yoke']), 'hangerStemAndHeadPixels': pp(('suit_locker_yoke_stem',)), 'suitPixels': pp(('suit_soft',)), 'suitTriangles': int(sum(S.n[i] - 2 for i in np.flatnonzero(np.array([p.startswith('suit_soft') for p in S.piece]))))}
c = jl(cur); rig = jl(j(V, 'rig.json')); fit = jl(j(V, 'lightfit.json'))
json.dump({'schema': 'tl26-suit-figures/1', 'camera': 'r2-entry-locker, 1280 x 720, nearest surface per pixel centre (geometry)', **FIG, 'engineeringCountForB6': '668 px of the rest group inside x 550..703, y 333..447 (Evidence/TL26Batch06PortSuit/验收简报.md); that group includes the stem above the collar'},
          open(j(W, 'data', 'suit-figures.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-client-light/1', 'capture': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch06PortSuit/shipping/after/720/r2-entry-locker.png (B6 in the client)', 'fitted': {'kind': 'point light in the helm, shining through the open helm door (fitted on the R2 capture for candidate-b6-port-side-hung-suit)', 'positionUECm': rig['lights'][0][:3], 'bestCandidates': fit['best'][:3]},
           'simulation': {'rig': rig, 'note': 'direct light only, metals drawn without the metal lobe, linear output'}, 'toneCurve': {'fit': c['fit'], 'note': 'one curve for all channels from the simulated frame of B6 to the B6 capture, interior pixels only'},
           'composite': 'capture pixels everywhere; where the nearest surface changed: the simulation through the curve; where only the shading changed: capture times the ratio',
           'limits': ['a fit, not the engineering light list', 'no bounce light in the simulation', 'folds are judged from one light direction only']}, open(j(W, 'data', 'client-light.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('prep done', json.dumps(FIG), c['fit'])
