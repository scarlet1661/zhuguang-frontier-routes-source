# ART-COMBAT-01-P1 validator (Claude, MAIN251): read only, CPU; exit 1 on any failure, 2 when the report path is refused. Recomputes from the
# frozen packages (incl. ART-COMBAT-01 staging-p0), the frozen UI-04 fix2 model and fonts, Codex's reference policy and fixtures (path + pinned
# SHA, imported read only), the runtime camera source and the ID frames (P0 frozen / this package):
#   files; reused assets and contract SHAs; blend references / templates; installed camera constants; the P1 rules against Codex's fixtures
#   and against Combat251Policy.target_layout itself on every shot; the P1 rules per shot; the MAIN251 navigation / dock layout and the
#   measured conflict; fonts and controls; the UI-04 model per shot; P0 ID frames reused by SHA; metrics from the ID frames; P0 vs P1 at the
#   same cameras; issues; holds and the continuous shot table; replay, model-only boundaries and the planned G2 identity (and, in a package,
#   the replay determinism re-run); the socket up-axis correction; keyframes; synthetic events only; negative self-tests and mutated
#   packages; frozen packages; flags and report modes.
# Report policy: a frozen package or --package prints to stdout only; --report must resolve outside the package and every frozen package.
# Usage: python c01p1_check.py <work or package dir> <游戏 root> [--package] [--report <file>]
import sys, os, json, math, hashlib, glob, re, importlib.util
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside_dir(path, base):
    path, base = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(base))
    return path == base or path.startswith(base.rstrip('\\/') + os.sep)


def frozen_ancestor(path):
    d = os.path.dirname(os.path.realpath(path))
    while True:
        if os.path.isfile(os.path.join(d, 'SHA256SUMS.txt')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            return None
        d = nd


if REPORT and (inside_dir(REPORT, KIT) or frozen_ancestor(REPORT)):
    print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside_dir(REPORT, KIT) else frozen_ancestor(REPORT)))
    sys.exit(2)
SRC = os.path.join(KIT, 'source') if os.path.isdir(os.path.join(KIT, 'source')) else os.path.join(os.path.dirname(KIT), 'source-p1')
sys.path.insert(0, SRC)
import numpy as np
from PIL import Image
import c01_common as C, c01_ui as CU, c01p1_layout as L
M, UI4 = CU.load_model(ROOT, C.PKG)
import ui_common as U, ui_dl as Dl, enc_build as EB
U.load(UI4, ROOT)
TW = lambda t, pt, weight='regular': Dl.text_w(t, weight, pt * EB.FONT)
RES = []
P0REL = C.GA + 'ART-COMBAT-01-visual-integration-v1/staging-p0'; P0_SUMS = '3520ed69eb60f09ba9f03fe32a4924c20c13240ec470bc275c425702fbd027c0'
SOCK_SUMS = '9f2656a06ae12fe95a09dbf4232ce671651cac5808ba8a835bc3b5570a9675c4'
POLICY = ('Starship-Unreal-Lab/Tools/Combat251Policy.py', '6b9bc03a11efd49141313481e9dd06ff9a68e167a451f02606ec9e09f1d7d3fb')
FIXTURES = ('Starship-Unreal-Lab/Automation/Evidence/Deliveries251-20261030/combat-policy-fixtures.json', '4d5452c35ddfc981b74386333a94652b85731bd7b1d2f685599d58da9c9fc435')
CONTRACT251 = ('Starship-Unreal-Lab/Docs/ArtContracts/ART-COMBAT-01-visual-integration-main251.json', '9b296c6e0995712ebc15071f7a36fe60134704c391ad1e162d8aa2ffb551be8b')


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]), flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def J(*p):
    return json.load(open(os.path.join(*p), encoding='utf-8'))


def ov(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def within(a, b, tol=1e-6):
    return a[0] >= b[0] - tol and a[1] >= b[1] - tol and a[2] <= b[2] + tol and a[3] <= b[3] + tol


def sums_of(d):
    return {l[66:]: l[:64] for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines() if l.strip()}


DATA = ('scenario.json', 'cameras.json', 'event-map.json', 'asset-reuse.json', 'hud-assets.json', 'metrics-p1.json', 'layout-p1.json', 'issues-p1.json',
        'policy-crosscheck.json', 'shot-sequence.json', 'socket-up-correction.json', 'distance-ladder.json', 'build-report.json', 'replay-p1.json',
        'ui-audit-p1.json', 'render-reuse.json', 'bindings-p1.json')
SC = J(KIT, 'data', 'scenario.json'); CA = J(KIT, 'data', 'cameras.json'); EV = J(KIT, 'data', 'event-map.json'); AR = J(KIT, 'data', 'asset-reuse.json')
HA = J(KIT, 'data', 'hud-assets.json'); ME = J(KIT, 'data', 'metrics-p1.json'); LY = J(KIT, 'data', 'layout-p1.json'); IS = J(KIT, 'data', 'issues-p1.json')
PC = J(KIT, 'data', 'policy-crosscheck.json'); SQ = J(KIT, 'data', 'shot-sequence.json'); UP = J(KIT, 'data', 'socket-up-correction.json'); BR = J(KIT, 'data', 'build-report.json')
RP = J(KIT, 'data', 'replay-p1.json'); AU = J(KIT, 'data', 'ui-audit-p1.json'); RR = J(KIT, 'data', 'render-reuse.json'); BD = J(KIT, 'data', 'bindings-p1.json')
SHOTS = {s['id']: s for s in CA['shots']}; BEATS = {b['id']: b for b in SC['beats']}
RENDERED = [s for s in SHOTS if not SHOTS[s]['p1'].get('renderFrom') and not SHOTS[s]['p1'].get('background')]
NEW_ID = sorted(k for k, v in RR['shots'].items() if v['source'] == 'P1 new')


def state(sid):
    sh = SHOTS[sid]
    s = CU.build_state(M, BEATS[sh['beat']], sh['view'], sh['target'], C.beat(sh['beat'])['escape'], sh['p1'].get('uiState'))
    return sh, s, M.surfaces(s)


# 1 files
need = ['blend/C01_encounter_preview.blend'] + ['data/' + f for f in DATA] + ['renders/%s.png' % s for s in RENDERED] + ['renders/%s_id.png' % s for s in NEW_ID] + \
       ['keyframes/%s_%s.png' % (s, r) for s in SHOTS for r in ('1080', '720', '720_zones')]
if FROZEN or PACKAGE:
    need += ['README.md', 'manifest.json', 'reports/check-modes.json', 'reports/replay-determinism.json'] + \
            ['previews/C01P1-%s.png' % p for p in ('1-sequence', '2-before-after', '3-rules-holds')] + \
            ['source/%s' % f for f in ('c01_common.py', 'c01_ui.py', 'c01_prep.py', 'c01_build.py', 'c01_render.py', 'c01p1_layout.py', 'c01p1_hud.py', 'c01p1_issues.py',
                                       'c01p1_boards.py', 'c01p1_check.py', 'package_c01p1.py')]
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
engine = [os.path.relpath(p, KIT) for p in glob.glob(os.path.join(KIT, '**', '*'), recursive=True) if p.lower().endswith(('.fbx', '.uasset', '.umap'))]
check('filesPresent', not mis and not engine and len(SHOTS) == 16 and NEW_ID == ['H-pause', 'S3-occ'], missing=mis[:8], engineAssets=engine[:5], shots=len(SHOTS), newIdFrames=NEW_ID)

# 2 reused assets and contract SHAs (frozen packages: also listed in their SHA256SUMS; evidence files: SHA only)
bad = []
for a in AR['assets']:
    p = os.path.join(ROOT, a['path'])
    if not os.path.isfile(p) or sha(p) != a['sha256']:
        bad.append(a['path']); continue
    if a['packagePath'] and sums_of(os.path.join(ROOT, a['packagePath'])).get(a['path'][len(a['packagePath']) + 1:]) != a['sha256']:
        bad.append('unlisted ' + a['path'])
for a in HA['assets']:
    p = os.path.join(ROOT, a['path'])
    if not os.path.isfile(p) or sha(p) != a['sha256']:
        bad.append(a['path'])
for k, c in AR['contracts'].items():
    if sha(os.path.join(ROOT, c['path'])) != c['sha256'] and k != 'request':
        bad.append('contract ' + k)
for k, c in BD['contracts'].items():
    p = os.path.join(ROOT, c['path'])
    if not os.path.isfile(p) or sha(p) != c['sha256'] or (c['pinned'] and c['pinned'] != c['sha256']):
        bad.append('binding ' + k)
review = J(ROOT, BD['contracts']['p0Review']['path'])
bad += [] if review['contract']['sha256'] == BD['contracts']['main251']['sha256'] == CONTRACT251[1] and BD['contracts']['main251']['path'] == CONTRACT251[0] else ['MAIN251 contract pin']
bad += [] if all(BD['presentationSource'][f] == sha(os.path.join(SRC, f)) for f in BD['presentationSource']) else ['presentation source SHA']
check('assetsAndContractsBySha', not bad and len(AR['assets']) >= 70 and len(BD['contracts']) == 6, problems=bad[:8], assets=len(AR['assets']))

# 3 blend references and templates
bd = os.path.join(KIT, 'blend'); want = {a['sha256'] for a in AR['assets']}; p3 = []
for rel in BR['imagesRelative']:
    p = os.path.normpath(os.path.join(bd, rel[2:].replace('\\', os.sep)))
    if not rel.startswith('//') or not os.path.isfile(p) or sha(p) not in want:
        p3.append(rel)
lod = J(ROOT, C.PKG['GP007-P2'], 'lod-mapping.json')['components']; p1tri = {p['part']: p['triangles']['LOD0'] for p in J(ROOT, C.PKG['GP010-P1'], 'data', 'parts-lod.json')['parts']}
for path, t in BR['templates'].items():
    m = re.search(r'SM_GP007_(\w+)_LOD0', path)
    exp = lod[m.group(1)]['LOD0']['triangles'] if m else p1tri[re.search(r'SM_K01Def_(\w+)_LOD0', path).group(1)]
    p3 += [] if t['triangles'] == exp else ['%s %d != %d' % (path, t['triangles'], exp)]
check('blendReferencesAndTemplates', not p3 and len(BR['templates']) == 17, problems=p3[:6])

# 4 installed camera constants
cpp = open(os.path.join(ROOT, C.CONTRACTS['cameraSource']), encoding='utf-8', errors='replace').read()
hdr = open(os.path.join(ROOT, C.CONTRACTS['cameraHeader']), encoding='utf-8', errors='replace').read()
mech = open(os.path.join(ROOT, C.CONTRACTS['mechanisms']), encoding='utf-8', errors='replace').read()
need4 = {'orbitCentre': 'FVector Center(0,0,100)' in cpp, 'orbitFov52': 'SetFieldOfView(52)' in cpp, 'crewFov76': 'FieldOfView=76' in cpp,
         'seat': 'Unity(0,.12,7.25)+FVector(0,0,99)' in cpp, 'defaults': 'OrbitYaw=-.68f,Elevation=.36f,Distance=3100' in hdr, 'unity': 'return FVector(Z,X,Y)*100.' in mech}
check('installedCameraSource', all(need4.values()), found=need4)

# 5 the P1 rules against Codex's policy fixtures (evidence, read only, pinned SHA)
fp = os.path.join(ROOT, FIXTURES[0])
fx = J(fp) if os.path.isfile(fp) else {'fixtures': []}
res5 = [L.same(L.present(x['input']), x['expected']) for x in fx['fixtures']]
check('policyMatchesCodexFixtures', os.path.isfile(fp) and sha(fp) == FIXTURES[1] == PC['reference']['sha256'] and len(res5) == 17 and all(res5) and PC['matched'] == 17,
      matched=sum(res5), total=len(res5))

# 6 the reference policy itself (Combat251Policy.py imported read only by pinned SHA) on the fixtures and on every shot
pp = os.path.join(ROOT, POLICY[0]); p6 = [] if os.path.isfile(pp) and sha(pp) == POLICY[1] else ['policy SHA']
INPUTS = {}
for sid, sh in SHOTS.items():
    m = ME['shots'][sid]; _, st, o = state(sid)
    INPUTS[sid] = {'screen': sh['target']['screen'], 'centre': sh['target']['centrePx'], 'size': [sh['target']['bboxPx']['x'], sh['target']['bboxPx']['y']],
                   'blockers': m['blockers1080'], 'active': bool(o['target']), 'held': not M.hud_on(st), 'terminal': st['terminal'], 'occluded': bool(sh['targetCentreOccluded'])}
if not p6:
    spec = importlib.util.spec_from_file_location('combat251policy_ref', pp); ref = importlib.util.module_from_spec(spec); spec.loader.exec_module(ref)
    for x in fx['fixtures']:
        i = dict(x['input']); r = ref.target_layout(i.pop('screen'), i.pop('centre'), i.pop('size'), i.pop('blockers', []), **i)
        p6 += [] if L.same(L.present(x['input']), r) and L.same(r, x['expected']) else ['fixture ' + x['id']]
    for sid, i in INPUTS.items():
        r = ref.target_layout(i['screen'], i['centre'], i['size'], i['blockers'], active=i['active'], held=i['held'], terminal=i['terminal'], occluded=i['occluded'])
        p6 += [] if L.same(L.present(i), r) and r['mode'] == ME['shots'][sid]['policy']['mode'] and r['reason'] == ME['shots'][sid]['policy']['reason'] else ['shot ' + sid]
check('referencePolicyDirect', not p6, problems=p6[:8], policy=POLICY[0])

# 7 P1 rules per shot
p7 = []
for sid, sh in SHOTS.items():
    m = ME['shots'][sid]; _, st, o = state(sid); p1 = sh['p1']
    mode = L.compact_mode(M, st, p1.get('explicitPage'))
    if mode != m['pageMode']:
        p7.append('%s page mode %s != %s' % (sid, m['pageMode'], mode))
    r = L.present(INPUTS[sid])
    if r['mode'] != m['policy']['mode'] or r['reason'] != m['policy']['reason'] or len(r.get('lines') or []) != m['policyLines']:
        p7.append('%s policy' % sid)
    if sh['target']['screen'] == 'on' and r['mode'] == 'arrow':
        p7.append('%s arrow on screen' % sid)
    if any(L.inside_len(tuple(l), bl) > 0 for l in r.get('lines') or [] for bl in m['blockers1080']):
        p7.append('%s stroke on a panel' % sid)
    if r['mode'] == 'arrow':
        a = L.place_arrow(sh['target']['centrePx'], sh['target']['screen'] == 'behind', m['blockers1080'], 104)
        if not m['arrow'] or a['arrow'] != m['arrow']['arrow'] or any(ov(x, b) for x in [m['arrow']['arrow']] + ([m['arrow']['pill']] if m['arrow']['pill'] else [])
                                                                     for b in m['blockers1080']):
            p7.append('%s arrow placement' % sid)
    if sh['targetCentreOccluded'] and r['mode'] == 'frame':
        p7.append('%s frame through the hull' % sid)
    if p1.get('hold') in ('pause', 'terminal') and r['mode'] != 'hidden':
        p7.append('%s target in a hold' % sid)
    if st['enc']['result']['ended'] and (mode != 'full' or not (o['page'] and o['page']['primary'][0] == 'page.route.btn_takeover')):
        p7.append('%s end: ordinary page with the C takeover expected' % sid)
p7 += [] if ME['shots']['S2-sea-page']['pageMode'] == 'full' and ME['shots']['S2-sea']['pageMode'] == 'compact' else ['player-opened page not kept']
p7 += [] if INPUTS['S2-ext']['screen'] == 'off' and ME['shots']['S2-ext']['policy']['mode'] == 'arrow' and L.present({'screen': 'behind', 'centre': [960, 540], 'size': [0, 0]})['reason'] == 'direction-unknown' else ['off / unknown bearing']
check('p1RulesPerShot', not p7, problems=p7[:8])

# 8 MAIN251 navigation / dock layout (bounds, recomputed measured conflict, no extra panels, response in the existing dock)
ALLOWED = {'compact': {'card', 'threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock', 'tab_card', 'nav_entries', 'existing_actions', 'target_label', 'offscreen_arrow', 'distance_pill'},
           'full': {'card', 'threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock', 'tab_card', 'page', 'target_label', 'offscreen_arrow', 'distance_pill'}}
p8 = []; conflicts = set()
for sid, sh in SHOTS.items():
    m = ME['shots'][sid]; a = AU['shots'][sid]; ly = LY['shots'][sid]; _, st, o = state(sid); mode = m['pageMode']; seated = st['view'] == 'seated'
    if mode and set(m['hudBoxes1080']) - ALLOWED[mode]:
        p8.append('%s extra panel %s' % (sid, sorted(set(m['hudBoxes1080']) - ALLOWED[mode])))
    if mode != 'compact':
        continue
    if m['hudBoxes1080'].get('nav_entries') != L.NAV_ENTRIES:
        p8.append('%s nav entries bound' % sid)
    entries = [c for c in a['controls'] if c['id'].startswith('nav.entry.')]
    if len(entries) != 6 or not all(within(c['rect1080'], L.NAV_ENTRIES) for c in entries):
        p8.append('%s six entries' % sid)
    prim = o['page']['primary'] if o['page'] else ('page.route.btn_cruise', 'C', False); e = '离座 · E' if seated else '进入船内 · E'
    worst = [max((EB.PRIMARY_LABEL[k] + ' · C' for k in EB.PRIMARY_LABEL), key=lambda t: TW(t, 17.0)), '制动 · X', e]
    lay = L.actions_layout(worst, [EB.PRIMARY_LABEL[prim[0]] + ' · ' + prim[1], '制动 · X', e], TW)
    if a['actions']['rect'] != lay['rect'] or a['actions']['conflict'] != lay['conflict'] or a['actions']['pt'] != lay['pt'] or m['hudBoxes1080'].get('existing_actions') != lay['rect']:
        p8.append('%s actions layout' % sid)
    if lay['conflict']:
        conflicts.add(st['view'])
        if not (min(lay['needByPt'].values()) > lay['innerWidth'] and lay['rect'][1:] == L.EXISTING_ACTIONS[1:] and lay['rect'][0] < L.EXISTING_ACTIONS[0]):
            p8.append('%s conflict geometry' % sid)
    elif lay['rect'] != L.EXISTING_ACTIONS:
        p8.append('%s actions bound' % sid)
    acts = [c for c in a['controls'] if c['id'] in ('nav.primary', 'nav.stop', 'nav.seat')]
    if [c['key'] for c in acts] != ['C', 'X', 'E'] or not all(within(c['rect1080'], lay['rect']) for c in acts):
        p8.append('%s C / X / E' % sid)
    grp = o['page'] and o['page'].get('group')
    if grp:
        dock = L.RESPONSE_DOCK['seated' if seated else 'external']; btns = [c for c in a['controls'] if c['id'].startswith('dock.')]
        if ly['responseIn'] != 'intent_dock' or m['hudBoxes1080'].get('intent_dock') != dock or 'page_group' in m['hudBoxes1080']:
            p8.append('%s response not in the existing dock' % sid)
        if [c['command'] for c in btns] != ['encounter:escape', 'encounter:defend'] or not all(within(c['rect1080'], dock) for c in btns) or a['dock']['conflict']:
            p8.append('%s dock buttons' % sid)
        if [c['state'] for c in btns] != [b['state'] for b in grp['buttons']] or [c['reason'] for c in btns] != [b['reason'] for b in grp['buttons']]:
            p8.append('%s dock states / conditions' % sid)
p8 += [] if conflicts == {'external'} and [c['view'] for c in LY['conflicts']] == ['external'] else ['conflict views %s' % sorted(conflicts)]
p8 += [] if LY['shots']['S2-sea-page']['responseIn'] == 'page' else ['explicit page response']
check('navigationAndDockLayout', not p8, problems=p8[:8], conflicts=LY['conflicts'])

# 9 fonts and controls (720p floors from the frozen UI-04 layout; text measured with its fonts; one click)
fl = M.L['font720Floor']; p9 = []
for sid, a in AU['shots'].items():
    for f in a['fonts']:
        px = L.px720(f['pt']); floor = fl['primaryPx'] if f['class'] == 'primary' else fl['supportPx']
        if px < floor - 1e-9 or f['floorPx'] != floor or abs(px - f['px720']) > 0.01 or f['fits'] is False or not f['aboveFloor']:
            p9.append('%s %s %s' % (sid, f['element'], f['text']))
    for c in a['controls']:
        if c['clicks'] != 1 or c['size720'][1] < 28 - 1e-6 or (c['id'].startswith('dock.') and c['key'] is not None):
            p9.append('%s control %s' % (sid, c['id']))
n9 = sum(len(a['fonts']) for a in AU['shots'].values())
check('fontsAndControls', not p9 and n9 >= 100, problems=p9[:8], textItems=n9, controls=sum(len(a['controls']) for a in AU['shots'].values()))

# 10 UI-04 model per shot (strip / world as recorded at prep)
p10 = []
for sid, sh in SHOTS.items():
    _, st, o = state(sid)
    strip = (M.COPY[o['strip']['phrase']] + (' ' + o['strip']['name'] if o['strip'].get('name') else '')) if o['strip'] else None
    if o['world'] != sh['hud']['world'] or strip != sh['hud']['strip']:
        p10.append(sid)
p10 += [] if not any(w.startswith('GP008 muzzle') for w in SHOTS['H-pause']['hud']['world'] + SHOTS['H-save']['hud']['world'] + SHOTS['H-term']['hud']['world']) else ['cue in a hold']
p10 += [] if BR['shots'].get('H-pause', {}).get('cards') == 3 else ['H-pause world cards (thrust only expected)']
check('ui04ModelPerShot', not p10, problems=p10)

# 11 frozen P0 3D frames reused by SHA (pixel-identical re-render recorded), only the two new cameras / hold FX rendered as new ID frames
p0d = os.path.join(ROOT, P0REL); p0s = sums_of(p0d); p11 = []
for k, v in RR['shots'].items():
    if v['source'] == 'P0 frozen':
        rel = v['path'][len(P0REL) + 1:]
        if not v['path'].startswith(P0REL + '/') or p0s.get(rel) != v['sha256'] or sha(os.path.join(ROOT, v['path'])) != v['sha256'] or v.get('p1RerenderPixelsDiffering') != 0:
            p11.append(k)
    elif sha(os.path.join(KIT, v['path'])) != v['sha256']:
        p11.append(k)
n11 = sum(v['source'] == 'P0 frozen' for v in RR['shots'].values())
check('renderReuseFromP0', not p11 and n11 == 11 and set(RR['shots']) == set(RENDERED), problems=p11, reusedFromP0=n11, newIdFrames=NEW_ID)

# 12 metrics from the ID frames
p12 = []
for sid, m in ME['shots'].items():
    if not m['idFrame']:
        continue
    v = RR['shots'][m['idFrame']]; idp = os.path.join(ROOT, v['path']) if v['source'] == 'P0 frozen' else os.path.join(KIT, v['path'])
    idm = np.asarray(Image.open(idp).convert('RGB')) > 127
    code = idm[..., 0] * 4 + idm[..., 1] * 2 + idm[..., 2]; tgt = code == 1; opq = np.zeros(code.shape, bool)
    for k, r in m['hudBoxes1080'].items():
        x0, y0, x1, y1 = [int(round(q)) for q in r]; opq[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    h = round(float((tgt & opq).sum()) / max(1, int(tgt.sum())), 4)
    if int(tgt.sum()) != m['targetPixels'] or abs(h - m['hudOverTarget']) > 1e-4:
        p12.append({'shot': sid, 'targetPixels': int(tgt.sum()), 'hudOverTarget': h})
check('metricsFromIdFrames', not p12, problems=p12[:4])

# 13 P0 vs P1 at the same cameras (P0 frozen package by SHA)
p13 = [] if sha(os.path.join(p0d, 'SHA256SUMS.txt')) == P0_SUMS else ['P0 package SHA256SUMS']
P0M = J(p0d, 'data', 'metrics.json')['shots']
for sid in P0M:
    m = ME['shots'][sid]
    if not os.path.isfile(os.path.join(p0d, 'keyframes', sid + '_720.png')) or m['p0']['hudOverTarget'] != P0M[sid]['hudOverTarget']:
        p13.append('%s P0 reference' % sid)
    if m['hudOverTarget'] > P0M[sid]['hudOverTarget'] + 1e-9:
        p13.append('%s worse than P0' % sid)
for sid in ('S1-ext', 'S2-sea', 'S3-ext', 'S4-ext'):
    if ME['shots'][sid]['hudOverTarget'] > 0.05 or ME['shots'][sid]['policy']['mode'] != 'frame':
        p13.append('%s not resolved' % sid)
check('p0VersusP1SameCameras', not p13 and len(P0M) == 11, problems=p13[:6])

# 14 issues from the metrics
st14 = {i['id']: i['priority'] for i in IS['issues']}
p14 = [] if all(st14.get(k) == 'RESOLVED' for k in ('C01-I01', 'C01-I02', 'C01-I05')) and all(st14.get(k) == 'OK' for k in ('C01-P1-R1', 'C01-P1-R2', 'C01-P1-R3', 'C01-P1-R4', 'C01-I09')) else ['statuses']
p14 += [] if abs(next(i for i in IS['issues'] if i['id'] == 'C01-I01')['evidence']['after'] - ME['shots']['S2-sea']['hudOverTarget']) < 1e-9 else ['I01 evidence']
p14 += [] if st14.get('C01-I04') == 'ACCEPTED' and (st14.get('C01-P1-C1') == 'P2') == bool(LY['conflicts']) else ['MAIN251 decisions / conflict']
p14 += [] if all(not i['blockingCandidate'] for i in IS['issues'] if i['priority'] != 'P1') and 'P1' not in st14.values() else ['blocking']
check('issuesFromMetrics', not p14, problems=p14, issues=st14)

# 15 holds and the continuous shot table
cuts = SQ['cuts']; p15 = [] if sorted(c['shot'] for c in cuts) == sorted(SHOTS) else ['sequence coverage']
p15 += [] if all(abs(cuts[i + 1]['t0'] - (cuts[i]['t0'] + cuts[i]['duration'])) < 1e-9 for i in range(len(cuts) - 1)) else ['sequence not continuous']
p15 += [] if [c['beat'] for c in cuts] == sorted([c['beat'] for c in cuts]) else ['beat order']
hs = {SHOTS[s]['p1'].get('hold') for s in SHOTS} - {None}
p15 += [] if hs == {'pause', 'save_failed', 'terminal'} else ['hold coverage %s' % sorted(hs)]
tc = next(a for a in AR['assets'] if a['package'] == 'evidence')
p15 += [] if SHOTS['H-term']['p1']['background'] == tc['path'] == C.TERMINAL_CAPTURE else ['terminal background']
p15 += [] if 'not combat timing' in SQ['note'] else ['sequence label']
check('holdsAndShotSequence', not p15, problems=p15, seconds=SQ['totalSeconds'])

# 16 replay timeline, model-only boundaries, planned G2 identity; in a package the determinism re-run
p16 = [] if [r['shot'] for r in RP['timeline']] == [c['shot'] for c in cuts] else ['timeline order']
event_fx = lambda ws: [w for w in ws or [] if w.startswith('GP008') and 'thrust' not in w]   # event cues; the thrust loop only freezes with the clock
for r in RP['timeline']:
    if r['hold'] and (r['events'] or event_fx(r['worldCues'])):
        p16.append('%s held events / FX replayed' % r['shot'])
    if r['pageMode'] != ME['shots'][r['shot']]['pageMode'] or r['target']['mode'] != ME['shots'][r['shot']]['policy']['mode']:
        p16.append('%s replay row' % r['shot'])
g2rows = [e for r in RP['timeline'] for e in r['events'] if e['contract'].startswith('G2')]
p16 += [] if g2rows and all(e['g2']['turretId'] == RP['g2Identity']['turretId'] and e['g2']['muzzleId'] in RP['g2Identity']['sockets'] for e in g2rows) else ['G2 rows']
g2 = RP['g2Identity']; fb = os.path.join(ROOT, g2['fbx']['path'])
p16 += [] if os.path.isfile(fb) and sha(fb) == g2['fbx']['sha256'] == sums_of(os.path.join(ROOT, C.PKG['GP010-socket'])).get('fbx/SM_K01Def_barrels_LOD0.fbx') and 'planned' in g2['status'] \
    and g2['uses'] == ['socket position', 'socket forward (+X)'] and '-Z' in g2['roll'] and BD['g2Identity'] == g2 else ['G2 identity']
ex = {e['uiState']: e for e in RP['modelOnlyExamples']}
p16 += [] if set(ex) == {'R5', 'S5', 'A0', 'R3'} and ex['R5']['hudOn'] is False and not event_fx(ex['R5']['worldCues']) else ['load baseline']
p16 += [] if ex['S5']['pageMode'] == 'full' and ex['A0']['pageMode'] == 'full' and not ex['A0']['target'] and ex['R3']['pageMode'] == 'full' else ['ordinary navigation examples']
for sid in ex:
    s = CU.build_state(M, BEATS['S3'], 'external', SHOTS['S3-ext']['target'], None, sid); o = M.surfaces(s)
    p16 += [] if o['world'] == ex[sid]['worldCues'] and M.hud_on(s) == ex[sid]['hudOn'] and L.compact_mode(M, s, False) == ex[sid]['pageMode'] else ['example %s' % sid]
det = None
if FROZEN or PACKAGE:
    det = J(KIT, 'reports', 'replay-determinism.json')
    p16 += [] if det['keyframes'] == 2 * len(SHOTS) and det['keyframesEqual'] == det['keyframes'] and all(det['dataEqual'].values()) and len(det['dataEqual']) >= 8 else ['determinism re-run']
check('replayAndG2Identity', not p16, problems=p16[:8], g2Rows=len(g2rows), determinism=det and {k: det[k] for k in ('keyframes', 'keyframesEqual')})

# 17 socket up-axis correction (Codex native re-import, read only) and the frozen socket fix
ev = os.path.join(ROOT, UP['evidence']['path']); p17 = []
p17 += [] if os.path.isfile(ev) and sha(ev) == UP['evidence']['sha256'] else ['evidence changed / missing']
p17 += [] if all(v['up'][2] < -0.999 and v['direction'][0] > 0.999 and v['positionErrorCm'] <= 0.01 and v['directionErrorDegrees'] <= 0.01 for v in UP['measured'].values()) else ['measured values']
p17 += [] if all(v[2] > 0.999 for v in UP['predictedInSocketFix'].values()) else ['recorded prediction']
p17 += [] if sha(os.path.join(ROOT, C.PKG['GP010-socket'], 'SHA256SUMS.txt')) == SOCK_SUMS else ['socket-fix package changed']
readme = open(os.path.join(KIT if os.path.isfile(os.path.join(KIT, 'README.md')) else SRC, 'README.md'), encoding='utf-8').read()
p17 += [] if '−Z' in readme and '+Z' in readme else ['README correction']
check('socketUpCorrection', not p17, problems=p17)

# 18 keyframes
p18 = []
for sid in SHOTS:
    for r, size in (('1080', (1920, 1080)), ('720', (1280, 720)), ('720_zones', (1280, 720))):
        p = os.path.join(KIT, 'keyframes', '%s_%s.png' % (sid, r))
        if not os.path.isfile(p) or Image.open(p).size != size:
            p18.append('%s_%s' % (sid, r))
        elif r != '720_zones' and hashlib.sha256(np.asarray(Image.open(p).convert('RGB')).tobytes()).hexdigest() != LY['shots'][sid]['keyframePixelSha256'][r]:
            p18.append('%s_%s pixels' % (sid, r))
check('keyframes1080and720', not p18, problems=p18[:6])


# 19 events synthetic, no invented gameplay numbers (data keys only)
def keys(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            out.add(re.sub(r'[^a-z]', '', k.lower())); keys(v, out)
    elif isinstance(x, list):
        for v in x:
            keys(v, out)
    return out


BANNED = ('rateoffire', 'firerate', 'rpm', 'damage', 'hitchance', 'firingarc', 'finalarc', 'autoresume', 'savefield', 'ammo', 'cooldown')
banned = sorted(k for k in keys([SC, EV, CA, SQ, LY, RP], set()) if any(b in k for b in BANNED))
p19 = [r for r in EV['rows'] if not r['synthetic']] + ([] if EV['allSynthetic'] is True else ['allSynthetic']) + \
      [e for r in RP['timeline'] for e in r['events'] if e['synthetic'] is not True]
check('eventsSyntheticNoInventedNumbers', not p19 and not banned, problems=p19[:3], banned=banned)

# 20 negative self-tests + mutated packages
NEG = {}
inp = {'screen': 'on', 'centre': [1700, 350], 'size': [70, 70], 'blockers': [[1508, 32, 1888, 980]]}
NEG['frameUnderPageHidden'] = L.present(inp)['reason'] == 'under-ui'
inp2 = {'screen': 'on', 'centre': [1061, 122], 'size': [129, 79], 'blockers': [[700, 32, 1220, 80]]}
r2 = L.present(inp2); NEG['topEdgeNotArrow'] = r2['mode'] == 'frame' and all(L.inside_len(tuple(l), [700, 32, 1220, 80]) == 0 for l in r2['lines'])
NEG['occludedHidden'] = L.present(dict(inp2, occluded=True))['mode'] == 'hidden'
NEG['pausedHidden'] = L.present(dict(inp2, held=True))['reason'] == 'state-gate'
NEG['unknownDirection'] = L.present({'screen': 'behind', 'centre': [960, 540], 'size': [0, 0], 'blockers': []})['reason'] == 'direction-unknown'
NEG['strokeOnPanelCaught'] = L.inside_len((1000.0, 50.0, 1016.0, 50.0), [700, 32, 1220, 80]) > 0
NEG['overflowReported'] = L.actions_layout(['导航接管中 · C', '制动 · X', '进入船内 · E' * 2], ['a', 'b', 'c'], TW)['conflict'] is True
NEG['arrowAvoidsPanel'] = (lambda a: a is not None and not ov(a['arrow'], [1700, 400, 1920, 700]))(L.place_arrow([2500, 540], False, [[1700, 400, 1920, 700]], 104))
mx = J(KIT, 'reports', 'check-modes.json').get('negativeExits', {}) if (FROZEN or PACKAGE) else {}
NEG['mutatedPackagesExitNonZero'] = (not (FROZEN or PACKAGE)) or (len(mx) >= 3 and all(v.get('exit') == 1 for v in mx.values()))
check('negativeSelfTests', all(NEG.values()), caught=NEG, mutatedPackages=mx)

# 21 frozen packages untouched
fz = []
for p in list(C.PKG.values()) + [P0REL]:
    d = os.path.join(ROOT, p); b = [rel for rel, h in sums_of(d).items() if sha(os.path.join(d, rel.strip().lstrip('*'))) != h]
    if b:
        fz.append([p, b[:3]])
check('frozenPackagesUntouched', not fz, problems=fz)

# 22 flags and modes
fl = []; cmf = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = J(KIT, 'manifest.json')
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed', 'finalGameplayDimensions') if m.get(k) is not False] + \
         [k for k in ('prototypeOnly', 'cpuOnly', 'syntheticEvents', 'lightingGlassCpuApproximation') if m.get(k) is not True]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cmf = [k for k, v in J(KIT, 'reports', 'check-modes.json')['modes'].items() if not v['ok']]
check('flagsAndModes', not fl and not cmf, flags=fl, checkerModesFailed=cmf)

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work',
       'scope': 'CPU only (numpy / PIL, frozen UI-04 model and fonts, Codex reference policy + fixtures, ID frames); no Unreal, no GPU, no backend', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str); print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    os.makedirs(os.path.join(KIT, 'reports'), exist_ok=True)
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
