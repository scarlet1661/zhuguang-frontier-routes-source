# ART-WORLD-03 P1 terrain r2 (Claude): one-command, fail-stop candidate run of the P1 terrain tool chain on the P0 layout, in its
# own work directory (a CPU candidate, not formal LOD packaging or terrain replacement; nothing frozen is written). MAIN277 inputs:
# accepted near budgets, far screen-error switching (30 / 100 km), the 10 m ramp-top fade, E277-01 tangent repair, delivered materials.
#   1 frozen     staging-p0, prep-p1 and staging-p1-material-sample match their SHA256SUMS (every file, no extra file); P0 pin; contract SHA
#   2 guard      the work directory resolves (real path) outside every frozen package and kit folder, and is new or empty
#   3 prepNext   <work>/prep-next = copy of the frozen prep-p1 with the accepted near LOD1 / LOD2 budgets and the analytic reference
#                points moved by the 10 m fade (exactly one: dumpTier3_toe); the frozen prep-p1 is not touched
#   4 base       frozen staging-p0/source/w03_build.py rebuilds the P0 formula units into <work>/base
#   5 lods       w03p1_terrain.py in background Blender (freight-art-v132/run_bl.ps1): LOD0 / LOD1 / LOD2 of the 8 chunks + FBX,
#                near and far held at their budgets, the fade in the height function
#   6 tangents   w03p1_fbx_tangents.py: zero tangents of the export repaired in place; all 24 then zero 0, unit, orthogonal
#     fade       NE LOD0 / 1 / 2: fade-zone triangles <= 55 deg (the ramp cut slope), no height jump across s = L + 5 m
#   7 checks     prep-p1/source/w03p1_lodcheck.py --mode p1 on each LOD against prep-next; totals within the lodCapRatio caps
#   8 extra      w03p1_trialcheck.py (near enforced, far information) + 3 tampered runs; the height one must raise the near LOD2 natural
#                maximum above both its budget and the clean value (E277-N01)
#   9 switches   w03p1_switch_check.py: projected / skyline pixel error at the far switch thresholds, 42 / 52 / 76 deg, 1080p / 720p
#  10 materials  w03p1_material_check.py: delivered MIs only, valid tangents on normal-mapped corners, 4 m UV scale, dump rock slot
#  11 frozen     the three packages are re-checked unchanged; <work>/reports/trial-summary.json
# Usage: python w03p1_trial_run.py --work <new dir> [--far-cap 1.0] [--near-cap 1.0] [--fade 10]
import sys, os, json, hashlib, subprocess, argparse, time, shutil
KIT = os.path.dirname(os.path.realpath(__file__)); M = os.path.dirname(KIT); ROOT = os.path.realpath(os.path.join(M, '..', '..', '..', '..'))
P0, PREP, MAT = (os.path.join(M, d) for d in ('staging-p0', 'prep-p1', 'staging-p1-material-sample'))
CONTRACT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-WORLD-03-terrain-trial-main277.json')
PWSH = r'C:\Users\A\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe'
RUNBL = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'run_bl.ps1')
ap = argparse.ArgumentParser(); ap.add_argument('--work', required=True)
ap.add_argument('--far-cap', type=float, default=1.0); ap.add_argument('--near-cap', type=float, default=1.0); ap.add_argument('--fade', type=float, default=10.0)
A = ap.parse_args(); WORK = os.path.realpath(A.work)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); LOG = []; PY = [sys.executable, '-B', '-X', 'utf8']
RECORD_ONLY = ('fade', 'checks', 'extra', 'negatives', 'switches', 'materials')


def step(name, ok, detail):
    LOG.append({'step': name, 'ok': bool(ok), 'detail': detail}); print('%-9s %s %s' % (name, 'OK  ' if ok else 'FAIL', json.dumps(detail, ensure_ascii=False)[:300]), flush=True)
    if not ok and name not in RECORD_ONLY:
        dump(); raise SystemExit('run stopped at %s' % name)


def dump():
    if os.path.isdir(os.path.join(WORK, 'reports')):
        json.dump({'note': 'P1 terrain r2 candidate on the P0 layout (MAIN277); CPU only, not formal LOD packaging', 'args': dict(vars(A), work=os.path.basename(WORK)), 'steps': LOG},
                  open(os.path.join(WORK, 'reports', 'trial-summary.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def frozen():
    out = {}
    for d in (P0, PREP, MAT):
        rows = [l.split('  ', 1) for l in open(os.path.join(d, 'SHA256SUMS'), encoding='utf-8').read().splitlines() if l.strip()]
        files = {os.path.relpath(os.path.join(dp, f), d).replace(os.sep, '/') for dp, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS'}
        bad = [p for h, p in rows if not os.path.isfile(os.path.join(d, p)) or sha(os.path.join(d, p)) != h]
        out[os.path.basename(d)] = {'SHA256SUMS': sha(os.path.join(d, 'SHA256SUMS')), 'files': len(rows), 'bad': bad, 'extra': sorted(files - {p for _, p in rows})}
    cfg = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8'))
    ok = all(not v['bad'] and not v['extra'] for v in out.values()) and out['staging-p0']['SHA256SUMS'] == cfg['pins']['frozenP0SHA256SUMS']
    return ok, out


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8'); return r


def report(path):
    return json.load(open(path, encoding='utf-8')) if os.path.isfile(path) else {'checks': []}


ok, det = frozen(); C77 = json.load(open(CONTRACT, encoding='utf-8')); det['contractMAIN277'] = sha(CONTRACT)
step('frozen', ok and C77['frozen'] == {k: det[k]['SHA256SUMS'] for k in C77['frozen']}, det); before = {k: v for k, v in det.items() if k != 'contractMAIN277'}
inside = [d for d in (P0, PREP, MAT, os.path.join(M, 'source'), os.path.join(M, 'source-p1mat'), os.path.join(M, 'source-p1terrain'), KIT)
          if os.path.normcase(os.path.commonpath([os.path.realpath(d), WORK])) == os.path.normcase(os.path.realpath(d))]
fresh = not os.path.exists(WORK) or not os.listdir(WORK)
step('guard', not inside and fresh, {'work': os.path.basename(WORK), 'insideFrozenOrKit': inside, 'newOrEmpty': fresh})
for d in ('base', 'reports'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
# ---- 3 prep-next: accepted near budgets + the fade's analytic reference points (frozen prep-p1 untouched)
PN = os.path.join(WORK, 'prep-next'); shutil.copytree(PREP, PN)
LPn = json.load(open(os.path.join(PN, 'data', 'lod-plan.json'), encoding='utf-8')); nb = C77['decisions']['nearBudget']; set_b = {}
for u in LPn['units']:
    q = u['unit'].split('_')[-1]
    if 'Near' in u['unit']:
        u['LOD1'], u['LOD2'] = nb['LOD1'][q], nb['LOD2'][q]; set_b[u['unit']] = [u['LOD1'], u['LOD2']]
LPn['candidateNote'] = 'prep-next (MAIN277 a): accepted near LOD1 / LOD2 budgets; far budgets unchanged; candidate only, frozen prep-p1 untouched'
json.dump(LPn, open(os.path.join(PN, 'data', 'lod-plan.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
sys.path.insert(0, os.path.join(P0, 'source')); sys.path.insert(0, KIT); sys.dont_write_bytecode = True
import numpy as np, w03_kit as K, w03p1_formula as WF, w03p1_fbx_tangents as FT
G0, GF = K.Ground(ROOT), WF.fade_ground(K, ROOT, A.fade); BEn = json.load(open(os.path.join(PN, 'data', 'bench-edges.json'), encoding='utf-8')); moved = {}
for nm, ln in BEn['analyticLines'].items():
    P = np.array(ln['pointsB'], float); d = GF.height(P[:, :2]) - G0.height(P[:, :2]); idx = np.nonzero(np.abs(d) > 1e-6)[0]
    if len(idx):
        for i in idx:
            ln['pointsB'][int(i)][2] = float(P[i, 2] + d[i])
        moved[nm] = {'points': idx.tolist(), 'changeM': [round(float(d[i]), 3) for i in idx]}
BEn['candidateNote'] = 'prep-next (MAIN277 c): analytic reference points under the %.0f m ramp-top fade moved with it' % A.fade
json.dump(BEn, open(os.path.join(PN, 'data', 'bench-edges.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
caps = {}
for g in ('Near', 'Far'):
    p0 = sum(u['LOD0'] for u in LPn['units'] if '_%s_' % g in u['unit'])
    for lod in (1, 2):
        tot = sum(u['LOD%d' % lod] for u in LPn['units'] if '_%s_' % g in u['unit']); caps['%s LOD%d' % (g, lod)] = [tot, int(json.load(open(os.path.join(PN, 'config', 'p1_params.json'), encoding='utf-8'))['lodCapRatio'][lod] * p0)]
one = list(moved) == ['dumpTier3_toe'] and len(moved['dumpTier3_toe']['points']) == 1 if A.fade > 0 else not moved
step('prepNext', one and all(t <= c for t, c in caps.values()), {'nearBudgets': set_b, 'movedReferencePoints': moved, 'budgetTotalsVsCaps': caps})
# ---- 4 base, 5 lods
t = time.time(); r = run(PY + [os.path.join(P0, 'source', 'w03_build.py'), os.path.join(P0, 'source'), ROOT, os.path.join(WORK, 'base')])
step('base', r.returncode == 0 and 'W03_BUILD' in r.stdout, {'exit': r.returncode, 'out': r.stdout.strip()[-160:], 'err': r.stderr.strip()[-300:], 'seconds': round(time.time() - t)})
t = time.time(); blog = os.path.join(WORK, 'bl_terrain.log')
r = run([PWSH, '-NoProfile', '-File', RUNBL, '-Script', os.path.join(KIT, 'w03p1_terrain.py'), '-Log', blog,
         '-ScriptArgs', '|'.join([os.path.join(P0, 'source'), PN, WORK, ROOT, repr(A.far_cap), repr(A.near_cap), repr(A.fade)])])
txt = open(blog, encoding='utf-8', errors='replace').read() if os.path.isfile(blog) else ''
step('lods', r.returncode == 0 and 'exit 0' in r.stdout and 'W03P1_TERRAIN_OK' in txt,
     {'runbl': r.stdout.strip()[-120:], 'tail': [l for l in txt.splitlines() if 'Error' in l or 'W03P1_TERRAIN' in l or 'SystemExit' in l][-6:], 'seconds': round(time.time() - t)})
# ---- 6 tangents (E277-01 rule on every export)
FB = os.path.join(WORK, 'fbx'); rep_t = {}
for fn in sorted(x for x in os.listdir(FB) if x.endswith('.fbx')):
    p = os.path.join(FB, fn); fx = FT.repair(p, p + '.tmp'); os.replace(p + '.tmp', p)
    s = FT.stats(FT.basis(FT.parse(open(p, 'rb').read()))); rep_t[fn] = {'repaired': [x['corner'] for x in fx], 'minCornerAngleDeg': [x['cornerAngleDeg'] for x in fx], **{k: v for k, v in s.items() if k != 'zeroCorners'}}
json.dump(rep_t, open(os.path.join(WORK, 'reports', 'tangents.json'), 'w', encoding='utf-8'), indent=1)
step('tangents', len(rep_t) == 24 and all(v['zeroTangents'] == 0 and v['nonFinite'] == 0 and 0.9999 <= v['tangentLengthRange'][0] and v['tangentLengthRange'][1] <= 1.0001
                                          and v['normalTangentAbsDotMax'] <= 1e-4 for v in rep_t.values()),
     {'files': len(rep_t), 'repairedCorners': {k: v['repaired'] for k, v in rep_t.items() if v['repaired']}, 'worstNormalTangentAbsDot': max(v['normalTangentAbsDotMax'] for v in rep_t.values())})
# ---- 6b fade (MAIN277 c / MAIN278): in every LOD of the NE chunk, no triangle in the fade zone steeper than the ramp's 55 deg cut slope
# (the run-09 step strip was ~85 deg) and no height jump across s = L + 5 m (1 m apart: <= tan 55 deg x 1 m)
import w03_verify as VF
Rr = K.DUMP_RAMP; ra, rb = np.array(Rr['a']), np.array(Rr['b']); RL = float(np.linalg.norm(rb - ra)); ru = (rb - ra) / RL; rn = np.array([-ru[1], ru[0]]); fd = {}
for lod in (0, 1, 2):
    z = np.load(os.path.join(WORK, 'lod%d' % lod, 'mesh', 'SM_W03_Near_NE.npz')); V3, F3 = z['V'], z['F']; T3 = V3[F3]; c = T3.mean(1)[:, :2]; s_ = (c - ra) @ ru; l_ = (c - ra) @ rn
    box = (s_ >= RL + 4) & (s_ <= RL + 6 + A.fade) & (np.abs(l_) <= 100); nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0])
    sl = np.degrees(np.arccos(np.clip(np.abs(nn[:, 2]) / np.linalg.norm(nn, axis=1), 0, 1)))
    Sf = VF.Surface({'NE': {'rec': {'unit': 'NE', 'group': 'nearTerrain', 'slots': ['t']}, 'V': V3, 'F': F3, 'S': np.zeros(len(F3), int)}}, half=K.NEAR, cell=1.0, groups=('nearTerrain',))
    ll = np.arange(-60.0, 60.01, 1.0); Pa = ra + (RL + 4.5) * ru + ll[:, None] * rn; Pb = ra + (RL + 5.5) * ru + ll[:, None] * rn; jump = np.abs(Sf.height(Pb) - Sf.height(Pa))
    fd['LOD%d' % lod] = {'trianglesInZone': int(box.sum()), 'maxSlopeDeg': round(float(sl[box].max()), 1), 'maxJumpAcrossCutM': round(float(np.nanmax(jump)), 3)}
step('fade', A.fade <= 0 or all(v['maxSlopeDeg'] <= 55.0 and v['maxJumpAcrossCutM'] <= 1.428 for v in fd.values()), {'fadeM': A.fade, 'perLod': fd, 'limits': {'slopeDeg': 55.0, 'jumpPer1mM': 1.428}})
# ---- 7 checks against prep-next
res = {}
for lod in (0, 1, 2):
    rep = os.path.join(WORK, 'reports', 'lodcheck-LOD%d.json' % lod)
    r = run(PY + [os.path.join(PREP, 'source', 'w03p1_lodcheck.py'), '--lod', str(lod), '--fbx', FB, '--prep', PN, '--p0', P0, '--root', ROOT, '--report', rep, '--mode', 'p1'])
    j = report(rep); res['LOD%d' % lod] = {'exit': r.returncode, 'failed': [c['check'] for c in j['checks'] if c.get('enforced', True) and not c['ok']],
                                           'passed': sum(1 for c in j['checks'] if c.get('enforced', True) and c['ok']), 'err': r.stderr.strip()[-300:]}
step('checks', all(v['exit'] == 0 for v in res.values()), res)
# ---- 8 extra + tampered runs (E277-N01: the height negative must move the near LOD2 natural maximum itself)
TC = PY + [os.path.join(KIT, 'w03p1_trialcheck.py'), '--fbx', FB, '--prep', PN, '--p0', P0, '--root', ROOT, '--report']; ext = {}
nat2 = lambda j: next((c['detail']['LOD2']['natural']['maxM'] for c in j['checks'] if c['check'] == 'heightVsLod0'), None)
for mut, want in (('none', None), ('border', 'borderIdentity'), ('height', 'heightVsLod0'), ('pitface', 'pitFaceAngle')):
    rep = os.path.join(WORK, 'reports', 'trialcheck%s.json' % ('' if mut == 'none' else '-neg-' + mut)); r = run(TC + [rep, '--mutate', mut]); j = report(rep)
    failed = [c['check'] for c in j['checks'] if c.get('enforced', True) and not c['ok']]
    ext[mut] = {'exit': r.returncode, 'failed': failed, 'ok': r.returncode == 0 if want is None else (r.returncode == 1 and want in failed), 'nearLod2NaturalMaxM': nat2(j), 'err': r.stderr.strip()[-300:]}
budget2 = json.load(open(os.path.join(PN, 'config', 'p1_params.json'), encoding='utf-8'))['heightErrorBudgetM']['near'][2]
h = ext['height']; h['assertNearLod2Natural'] = h['nearLod2NaturalMaxM'] is not None and ext['none']['nearLod2NaturalMaxM'] is not None and h['nearLod2NaturalMaxM'] > budget2 > ext['none']['nearLod2NaturalMaxM']
h['ok'] = h['ok'] and h['assertNearLod2Natural']
step('extra', ext['none']['ok'], ext['none']); step('negatives', all(v['ok'] for k, v in ext.items() if k != 'none'), {k: v for k, v in ext.items() if k != 'none'})
# ---- 9 switches, 10 materials
r = run(PY + [os.path.join(KIT, 'w03p1_switch_check.py'), '--fbx', FB, '--p0', P0, '--contract', CONTRACT, '--report', os.path.join(WORK, 'reports', 'switch-check.json')])
j = report(os.path.join(WORK, 'reports', 'switch-check.json'))
step('switches', r.returncode == 0, {'exit': r.returncode, 'worstPx': max((c['maxPx'] for c in j.get('configs', [])), default=None),
                                     'push': [(c['hfovDeg'], c['widthPx'], c['lod'], c['pushOutTo_m']) for c in j.get('configs', []) if not c['pass']], 'err': r.stderr.strip()[-300:]})
r = run(PY + [os.path.join(KIT, 'w03p1_material_check.py'), '--fbx', FB, '--p0', P0, '--mat', MAT, '--report', os.path.join(WORK, 'reports', 'material-check.json')])
j = report(os.path.join(WORK, 'reports', 'material-check.json')); step('materials', r.returncode == 0, {'exit': r.returncode, 'checks': {c['check']: c['ok'] for c in j['checks']}, 'err': r.stderr.strip()[-300:]})
ok, det = frozen(); step('frozen2', ok and det == before, {k: v['SHA256SUMS'] for k, v in det.items()})
dump(); print('W03P1_TRIAL', 'PASS' if all(s['ok'] for s in LOG) else 'RECORDED_FAILURES', flush=True)
sys.exit(0 if all(s['ok'] for s in LOG) else 1)
