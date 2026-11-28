# TL26 vestibule, port side version A (Claude): what the package needs besides its own renders.
#   - the revision 2 frames of the engineering camera ("prev"), with their report entries
#   - the composite of this model on the client capture, the capture | composite pair, the ramp-top frame through the same curve
#   - the choice images the user picked A from, and the facts of the fitted light as data/client-light.json
# Usage: python s8_prep.py <wR2> <work dir> <v dir> <client capture png>
import sys, os, json, shutil, subprocess
R2, W, V, CAP = sys.argv[1:5]; j = os.path.join; H = os.path.dirname(os.path.abspath(__file__)); rr = j(W, 'views', 'raw'); jl = lambda p: json.load(open(p, encoding='utf-8')); py = [sys.executable, '-B']
rep = jl(j(R2, 'views', 'raw', 'render-report-cand.json')); P = []
for r in rep['renders']:
    if r['file'] in ('B5_locker_cam_mat_cand.png', 'B5_locker_cam_grey_cand.png'):
        f = r['file'].replace('_cand.png', '_prev.png'); shutil.copy2(j(R2, 'views', 'raw', r['file']), j(rr, f)); P.append({**r, 'file': f, 'tag': 'prev', 'note': r.get('note', '') + '; frame rendered for candidate-b5-r2-entry-stowage (revision 2)'})
json.dump({**{k: v for k, v in rep.items() if k != 'renders'}, 'renders': P}, open(j(rr, 'render-report-prev.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
plan = j(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(CAP)))), 'after', 'inspection-plan.json'); sim = j(V, 'P', 'views', 'raw')
run = lambda *a: print(subprocess.run(py + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.strip()[-300:])
run(j(H, 'v4_comp.py'), 'comp', CAP, j(V, 'R', 'views', 'raw', 'B5_locker_cam_mat_R.png'), j(sim, 'B5_locker_cam_mat_P.png'), j(V, 'R', 'data', 'pieces.npz'), j(W, 'data', 'pieces.npz'), plan, j(V, 'curve.json'), j(W, 'views', 'C_r2-entry-locker_on_capture.png'))
run(j(H, 'v4_comp.py'), 'tone', j(sim, 'B5_ramp_top_mat_P.png'), j(V, 'curve.json'), j(V, 't_ramp_top_P.png'))
run(j(H, 'g5_pair.py'), j(W, 'views', 'C_pair_capture_composite.png'), '听澜 TL-26 · 服装柜原机位 r2-entry-locker · 720p 原大 · 左为客户端实拍，右为本版在实拍上的合成（预览，非实拍）', CAP, '返修二 · 客户端实拍', j(W, 'views', 'C_r2-entry-locker_on_capture.png'), '本版 · 以实拍为底合成：未改动的像素是实拍本身')
run(j(H, 'v7_trip.py'), j(W, 'views', 'C_ramp_top_fitted_light.png'), '听澜 TL-26 · 从坡道顶端走入时 · 原大，左 800 列 · CPU 预览（只有按实拍反推的那盏舱内灯，非客户端实拍）', '0,0,800,720', j(V, 't_ramp_top_R.png') + '=返修二', j(V, 't_ramp_top_P.png') + '=本版')
for src, dst in (('V_A_r2-entry-locker.png', 'CHOICE_A_r2-entry-locker.png'), ('V_B_r2-entry-locker.png', 'CHOICE_B_r2-entry-locker.png'), ('V_AB_ramp_top.png', 'CHOICE_AB_ramp_top.png'), ('V_B_plan_unfolded.png', 'CHOICE_B_plan_unfolded.png')): shutil.copy2(j(V, src), j(W, 'views', dst))
fit = jl(j(V, 'lightfit.json')); cur = jl(j(V, 'curve.json')); rig = jl(j(V, 'rig.json'))
json.dump({'schema': 'tl26-client-light/1', 'capture': 'Starship-Unreal-Lab/Automation/Evidence/TL26Batch05EntryR2/shipping/after/720/r2-entry-locker.png', 'method': 'one light fitted on a coarse pixel grid: first hit, Lambert, shadow ray; score = correlation with the linearised capture (v1_lightfit.py)',
           'fitted': {'kind': 'point light in the helm, shining through the open helm door', 'positionUECm': rig['lights'][0][:3], 'bestCandidates': fit['best'][:5], 'samples': fit['samples']},
           'simulation': {'rig': rig, 'note': 'direct light only, metals drawn without the metal lobe, linear output'}, 'toneCurve': {'fit': cur['fit'], 'note': 'one curve for all channels from the simulated frame of revision 2 to the capture, interior pixels only (v4_comp.py fit)'},
           'composite': 'capture pixels everywhere; where the nearest surface changed: the simulation through the curve; where only the shading changed: capture times the ratio (v4_comp.py comp)',
           'limits': ['a fit, not the engineering light list: one light explains the frame, others may exist', 'no bounce light in the simulation', 'if the helm door is closed or the lighting changes, the bay reads differently']},
          open(j(W, 'data', 'client-light.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('prep done: prev', len(P))
