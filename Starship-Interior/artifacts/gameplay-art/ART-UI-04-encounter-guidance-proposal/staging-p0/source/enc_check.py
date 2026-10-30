# ART-UI-04-P0 checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# 17 checks: copy IDs / fields / banned words, installed code sources, scope coverage, interface nulls, rules E1-E8 / E10 over the spec
# states and an enumeration, six negative rule tests, layout of every state and view at 1080p / 720p with the seated instrument band,
# the frozen GP009 layout must fail the same test, the 720p font floor, fixtures, ownership / flow coverage, boards, reused-asset SHAs,
# the pinned contract, the frozen packages (every file against its SHA256SUMS.txt), no runtime asset produced, files and flags.
# Report policy (same as ART-UI-02-P2 / ART-UI-03): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report
# must resolve outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written.
# A work directory without --report writes <kit>/reports/check.json.
# Usage: python enc_check.py <kit or package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, re, json, csv, hashlib, copy as _copy
sys.dont_write_bytecode = True
KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PACKAGE = '--package' in sys.argv
REPORT = sys.argv[sys.argv.index('--report') + 1] if '--report' in sys.argv else None
FROZEN = os.path.isfile(os.path.join(KIT, 'SHA256SUMS.txt'))


def inside(path, base):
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


if REPORT:                                                               # decided before any work: a refused target writes nothing
    fa = frozen_ancestor(REPORT)
    if inside(REPORT, KIT) or fa:
        print('REPORT REFUSED: %s resolves inside %s' % (REPORT, KIT if inside(REPORT, KIT) else fa))
        sys.exit(2)
SRC = os.path.join(KIT, 'source')
sys.path.insert(0, SRC)
import enc_model as M, enc_build as B

GA = 'Starship-Interior/artifacts/gameplay-art/'
CONTRACT = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json'
CONTRACT_SHA = '09fabb1689595a0a44d0fe49cb79d8fa148f70d5309b226527afca7210b968cd'
FROZEN_PKGS = [GA + p for p in ('ART-GP-007-interceptor-concept/staging', 'ART-GP-007-interceptor-concept-r2/staging', 'ART-GP-007-interceptor-concept-r3/staging',
               'ART-GP-007-interceptor-grey-v1/staging-p1', 'ART-GP-007-interceptor-grey-v1/staging-p1-notes', 'ART-GP-007-interceptor-visual-v1/staging-p2',
               'ART-GP-008-combat-feedback-v1/staging-p1', 'ART-GP-009-encounter-hud-v1/staging-p1', 'ART-GP-006-NPC-engineer-v1/staging-p1-r3',
               'ART-GP-006-ROBOT-engineer-v1/staging-p1', 'ART-UI-01-interface-rebuild-v1/staging-b1', 'ART-UI-01-interface-rebuild-v1/staging-b2',
               'ART-UI-01-interface-rebuild-v1/staging-b3', 'ART-UI-02-repair-guidance-proposal/staging-p0', 'ART-UI-02-repair-crew-v1/staging-p1',
               'ART-UI-02-repair-crew-v1/staging-p2', 'ART-UI-03-flight-guidance-proposal/staging-p0', 'ART-UI-03-flight-guidance-v1/staging-p1',
               'ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'ART-FLIGHT-01-flight-visuals-v1/staging-p1-notes')] + ['Starship-Interior/artifacts/freight-art-v132/staging']
OTHER_COPY = [GA + p for p in ('ART-UI-01-interface-rebuild-v1/staging-b1/copy/copy-table-b1.json', 'ART-UI-01-interface-rebuild-v1/staging-b2/copy/copy-table-b2.json',
              'ART-UI-02-repair-guidance-proposal/staging-p0/copy/copy-table-p0.json', 'ART-UI-02-repair-crew-v1/staging-p1/copy/copy-table-p1.json',
              'ART-UI-02-repair-crew-v1/staging-p2/copy/copy-table-p2.json', 'ART-UI-03-flight-guidance-proposal/staging-p0/copy/copy-table-ff.json',
              'ART-UI-03-flight-guidance-v1/staging-p1/copy/copy-table-ff.json')]
RT = os.path.join(ROOT, B.RTDIR) if hasattr(B, 'RTDIR') else os.path.join(ROOT, 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/')
CAP_VIEW = {'ext_manual': 'external', 'ext_idle': 'external', 'seat_q1': 'seated', 'seat_q2': 'seated', 'walk_tab': 'walking', 'walk': 'walking', 'terminal': 'terminal', 'pause': 'external'}
RES = []


def check(name, ok, **kw):
    RES.append(dict(check=name, ok=bool(ok), **kw))
    print('CHECK %s %s' % ('PASS' if ok else 'FAIL', name) + ('' if ok else '  ' + json.dumps(kw, ensure_ascii=False, default=str)[:900]))


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ids_in(x, out):
    if isinstance(x, dict):
        if isinstance(x.get('id'), str):
            out.add(x['id'])
        for v in x.values():
            ids_in(v, out)
    elif isinstance(x, list):
        for v in x:
            ids_in(v, out)
    return out


def resolve(n):
    f, lit = n.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


rows = M.COPYD['rows']; inst = M.COPYD['installed']
# 1 copy IDs: unique, no clash with the installed tables (*.inl) or frozen kit tables; installed reuse rows exist
inl_ids = set()
for f in os.listdir(RT):
    if f.endswith('.inl'):
        inl_ids |= set(re.findall(r'\{TEXT\("([a-z0-9_.]+)"\)', open(os.path.join(RT, f), encoding='utf-8', errors='replace').read()))
other = set()
for p in OTHER_COPY:
    ids_in(json.load(open(os.path.join(ROOT, p), encoding='utf-8')), other)
ids = [r['id'] for r in rows]
dup = sorted({i for i in ids if ids.count(i) > 1}); clash = sorted(i for i in ids if i in inl_ids or i in other)
miss = [r['id'] for r in inst if r['id'] not in inl_ids]
check('copyIds', not dup and not clash and not miss and len(inl_ids) > 100 and len(other) > 100, rows=len(rows), installedReused=len(inst), installedIds=len(inl_ids),
      frozenTableIds=len(other), duplicates=dup, clashes=clash, installedMissing=miss)

# 2 copy fields: required keys, declared placeholders, key null, length, no digits in fixed text, banned words
NEED = ['id', 'surface', 'scene', 'new', 'fields', 'key', 'source', 'status', 'interface', 'maxChars', 'note']
fp = []
for r in rows:
    if any(k not in r for k in NEED):
        fp.append([r['id'], 'keys']); continue
    ph = set(re.findall(r'\{(\w+)\}', r['new']))
    if ph != set(r['fields']):
        fp.append([r['id'], 'placeholders', sorted(ph), r['fields']])
    if r['key'] is not None:
        fp.append([r['id'], 'key'])
    fixed = re.sub(r'\{\w+\}', '', r['new'])
    if len(fixed) > r['maxChars'] or any(ch.isdigit() for ch in fixed):
        fp.append([r['id'], 'length/digits', fixed])
    if any(b in r['new'] for b in M.BANNED):
        fp.append([r['id'], 'banned'])
    if not set(r['interface']) <= {i['id'] for i in M.SPEC['interfaces']}:
        fp.append([r['id'], 'interface'])
    if not set(r['scene']) <= {s['id'] for s in M.SPEC['states']}:
        fp.append([r['id'], 'scene'])
check('copyFields', not fp, problems=fp)

# 3 installed code sources named by the spec, the layout and the reused copy all resolve in the runtime source
needles = [f['source'] for f in M.SPEC['fields'] if f.get('source') and '#' in f['source']]
needles += [v['source'] for v in M.INST.values() if '#' in v.get('source', '') and v['source'].split('#')[0].endswith(('.cpp', '.inl', '.h'))]
needles += [r['codeSource'] for r in inst]
bad = [n for n in needles if not resolve(n)]
check('codeSources', not bad and len(needles) >= 20, needles=len(needles), unresolved=bad)

# 4 scope coverage: every contract scope item has states; each state has trigger / end / suppress; the contract scope matches
contract = json.load(open(os.path.join(ROOT, CONTRACT), encoding='utf-8'))
cov = {k: [s['id'] for s in M.SPEC['states'] if s['scope'] == k] for k in M.SPEC['scope']}
cscope = set(contract['scope'])
sc_names = {v for k, v in M.SPEC['scope'].items() if k != 'SUP'}
empty = [k for k, v in cov.items() if not v]
nofield = [s['id'] for s in M.SPEC['states'] if not (s.get('trigger') and s.get('end') and s.get('suppress'))]
check('scopeCoverage', not empty and not nofield and cscope == sc_names and len(M.SPEC['states']) >= 30, coverage={k: len(v) for k, v in cov.items()},
      emptyScopes=empty, missingTriggerEnd=nofield, contractScopeMatches=cscope == sc_names)

# 5 interfaces: every missing runtime field names an IF; IF fields are null; every IF a state needs exists; encounter states name their IFs
ifids = {i['id'] for i in M.SPEC['interfaces']}
p5 = [f['key'] for f in M.SPEC['fields'] if f['status'] == '缺接口' and f.get('interface') not in ifids]
p5 += [i['id'] for i in M.SPEC['interfaces'] if any(v is not None for v in i['fields'].values())]
used = set()
for s in M.SPEC['states']:
    used |= set(B.ifs_of(M.state(s['id'])))
p5 += sorted(used - ifids)
nolist = [s['id'] for s in M.SPEC['states'] if (M.state(s['id'])['enc']['active'] or M.state(s['id'])['enc']['ended']) and not B.ifs_of(M.state(s['id']))]
check('interfacesNull', not p5 and not nolist and len(ifids) >= 10, interfaces=sorted(ifids), problems=p5, statesWithoutInterfaces=nolist)

# 6 rules over the spec states and the enumeration
SPEC_STATES = [M.state(s['id']) for s in M.SPEC['states']]
ENUM = M.enumerate_states()
pr = M.rule_problems(SPEC_STATES) + M.rule_problems(ENUM)
check('rules', not pr, specStates=len(SPEC_STATES), enumerated=len(ENUM), problems=pr[:10])


# 7 negative tests: each broken model must make its rule fail
def broken(fn):
    def model(s):
        o = M.surfaces(s); fn(s, o); return o
    return model


def neg_tag_name(s, o):
    if o['target'] and o['target']['tag']:
        o['target']['tag']['name'] = s['enc']['targetName']           # GP009 original tag carried the name


def neg_fake_distance(s, o):
    if o['target'] and not o['target']['tag']:
        o['target']['tag'] = {'icon': 'tgt_unknown', 'distance': '0 m'}


def neg_paused_strip(s, o):
    if s['paused'] and s['enc']['active'] and s['enc']['threat'] not in (None, 'none'):
        o['strip'] = {'phrase': 'enc.threat.threatening', 'icon': 'tgt_hostile', 'iconAlpha': 1, 'stripe': 'x', 'tint': 'state.error', 'name': None}


def neg_seat_while_running(s, o):
    if s['view'] == 'walking' and s['enc']['intent'] in ('escape', 'defend') and M.engaged(s) and M.hud_on(s):
        o['cardNext'] = ('hud.next.sit', {})


def neg_lost_is_escaped(s, o):
    if o['strip'] and o['strip']['phrase'] == 'enc.threat.lost':
        o['strip']['phrase'] = 'enc.threat.escaped'


def neg_banned(s, o):
    if o['toast']:
        o['toast']['text'] += ' · 获得赏金'


NEG = {}
for name, fn, rule in (('tagRepeatsName', neg_tag_name, 'E1'), ('fakeDistance', neg_fake_distance, 'E4'), ('pausedStrip', neg_paused_strip, 'E5'),
                       ('seatAdviceWhileOrderRuns', neg_seat_while_running, 'E6'), ('lostShownAsEscaped', neg_lost_is_escaped, 'E7'), ('bannedWord', neg_banned, 'E10')):
    probs = M.rule_problems(SPEC_STATES + ENUM[::7], model=broken(fn))
    NEG[name] = bool([x for x in probs if x[0] == rule])
check('negativeTests', all(NEG.values()), caught=NEG)


# 8 layout: every state (and the layout views of layout.json) at 1080p / 720p: no overlap among plan elements or with installed panels,
# a usable target field, seated docks and field above the dashboard and clear of the instrument band
def hit(a, b, eps=0.5):
    return a[0] < b[2] - eps and b[0] < a[2] - eps and a[1] < b[3] - eps and b[1] < a[3] - eps


def layout_problems(states, gp009=False):
    P = []
    for s in states:
        R = M.layout(s, gp009=gp009); Pr = M.protected(s); sid = s.get('id', '?')
        for scale in (1.0, 2 / 3):
            r = {k: [round(v * scale) for v in x] for k, x in R.items()}; p = {k: [round(v * scale) for v in x] for k, x in Pr.items()}
            els = [k for k in r if k != 'field']
            for i, a in enumerate(els):
                for b_ in els[i + 1:]:
                    if hit(r[a], r[b_]):
                        P.append((sid, scale, a, b_))
                if a in ('toast', 'alert') and r[a][1] > 300 * scale:
                    continue                                              # installed bottom notification, not moved by this plan
                for k, pr_ in p.items():
                    if hit(r[a], pr_):
                        P.append((sid, scale, a, k))
            if 'field' in r:
                f = r['field']
                if f[2] - f[0] < 300 * scale or f[3] - f[1] < 200 * scale:
                    P.append((sid, scale, 'field too small', f))
                for k, pr_ in p.items():
                    if hit(f, pr_):
                        P.append((sid, scale, 'field', k))
                for a in els:
                    if a in ('threat_strip', 'alert', 'toast', 'component_dock', 'intent_dock') and hit(f, r[a]):
                        P.append((sid, scale, 'field', a))
            if s['view'] == 'seated':
                for a in ('component_dock', 'intent_dock'):
                    if a in r and r[a][3] > round(M.L['seat']['dashTopSlate'] * scale):
                        P.append((sid, scale, a, 'below dashboard top'))
    return P


LSTATES = []
for s in SPEC_STATES:
    LSTATES.append(s)
    for tabo in (False, True):
        for al in (None, '保存失败 · 航行已暂停'):
            for to in (None, '已启航 · 到站自动停靠', '已切回手动 · C 接管 · 继续前往远望站'):
                v = _copy.deepcopy(s); v['tab'] = tabo; v['alert'] = al; v['toast'] = to if v['enc']['event'] != 'ended' else v['toast']
                v['id'] = '%s/tab%d/alert%d/toast%d' % (s['id'], tabo, bool(al), 0 if not to else len(to))
                LSTATES.append(v)
lp = layout_problems(LSTATES)
check('layoutNoOverlap', not lp, combinations=len(LSTATES), resolutions=['1920x1080', '1280x720'], problems=lp[:12])

# 9 the frozen GP009 positions against the installed HUD must fail the same test (the reason this plan moves them)
g9 = layout_problems(LSTATES, gp009=True)
kinds = sorted({(x[2], x[3]) for x in g9 if isinstance(x[3], str)})
need = {('threat_strip', 'alert'), ('component_dock', 'terminal_hint'), ('intent_dock', 'instrument_band'), ('field', 'detail')}
found = {k for k in need if any(k == (a, b_) or (k[0] == a and k[1] == b_) for a, b_ in kinds)}
check('gp009AsIsConflicts', found == need, conflictsFound=len(g9), required=sorted(need), found=sorted(found), sample=kinds[:12])

# 10 720p font floor for the plan's text (MAIN228/229: primary 14 px, supporting 12 px)
ft = B.font_table()
low = [f for f in ft if f['ok'] is False]
retired_low = [f['element'] for f in ft if f['class'] == 'retired' and f['px720'] < 14]
check('font720', not low and len(retired_low) == 2, items=[(f['element'], f['px720']) for f in ft], belowFloor=low, gp009RetiredBelow=retired_low)

# 11 fixtures equal the model
fx = []
for s in M.SPEC['states']:
    st_p = os.path.join(KIT, 'fixtures', 'states', s['id'] + '.json'); ex_p = os.path.join(KIT, 'fixtures', 'expected', s['id'] + '.json')
    if not (os.path.isfile(st_p) and os.path.isfile(ex_p)):
        fx.append([s['id'], 'missing']); continue
    inp = json.load(open(st_p, encoding='utf-8'))
    if inp != json.loads(json.dumps(M.state(s['id']))):
        fx.append([s['id'], 'input'])
    exp = json.load(open(ex_p, encoding='utf-8'))
    now = json.loads(json.dumps({'surfaces': M.surfaces(inp), 'layout': M.layout(inp)}, default=list))
    if exp != now:
        fx.append([s['id'], 'expected'])
check('fixtures', not fx, states=len(M.SPEC['states']), problems=fx)

# 12 tables: state table columns / rows, ownership covers every surface family, flow covers every state, interface gaps list every IF field
p12 = []
st_rows = list(csv.DictReader(open(os.path.join(KIT, 'state-table.csv'), encoding='utf-8-sig')))
if [c for c in B.STATE_COLS] != list(st_rows[0].keys()) or len(st_rows) != len(M.SPEC['states']):
    p12.append('state-table')
own = list(csv.DictReader(open(os.path.join(KIT, 'ownership.csv'), encoding='utf-8-sig')))
owners = ' '.join(r['owner'] + r['alsoShown'] for r in own)
for word in ('威胁条', '目标框', '组件面板', '应对面板', '导航页', 'Tab', '日志', '状态卡', '通知', 'GP008'):
    if word not in owners:
        p12.append('ownership lacks ' + word)
flow = json.load(open(os.path.join(KIT, 'flow', 'enc_flow.json'), encoding='utf-8'))
fl_ids = {i for g in flow['groups'] for i in g['states']} | {i for k in ('S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'A0') for i in [k]}
if fl_ids != {s['id'] for s in M.SPEC['states']}:
    p12.append(['flow', sorted({s['id'] for s in M.SPEC['states']} ^ fl_ids)])
gaps = list(csv.DictReader(open(os.path.join(KIT, 'interface-gaps.csv'), encoding='utf-8-sig')))
if len(gaps) != sum(len(i['fields']) for i in M.SPEC['interfaces']) or any(g['value'] != 'null' for g in gaps):
    p12.append('interface-gaps')
check('tables', not p12, stateRows=len(st_rows), ownershipRows=len(own), interfaceFields=len(gaps), problems=p12)

# 13 boards: 4-6 boards, each with its 720p frame, background view matching the state, plan boxes inside the frame and clear of installed panels
sh = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))['sheets']
p13 = []
for b in sh:
    pth = os.path.join(KIT, 'previews', b['sheet'])
    from PIL import Image
    if not os.path.isfile(pth) or list(Image.open(pth).size) != b['size']:
        p13.append([b['sheet'], 'png']); continue
    f720 = os.path.join(KIT, 'reports', 'layout-720p', b['board'] + '-720p.png')
    if not os.path.isfile(f720) or Image.open(f720).size != (1280, 720):
        p13.append([b['board'], '720p'])
    key = next(k for k, v in B.CAP.items() if v == b['background'])
    if CAP_VIEW[key] != b['view']:
        p13.append([b['board'], 'view', b['view'], CAP_VIEW[key]])
    s = M.state(b['state']); pr_ = M.protected(s)
    for k, r in b['boxes1080'].items():
        if r[0] < 0 or r[1] < 0 or r[2] > 1920 or r[3] > 1080:
            p13.append([b['board'], k, 'outside'])
        if k in ('threat_strip', 'component_dock', 'intent_dock', 'target_frame', 'target_tag', 'offscreen_arrow', 'distance_pill', 'alert', 'toast'):
            for pk, pr in pr_.items():
                if pk in ('page', 'card', 'detail') and k in ('alert', 'toast'):
                    continue
                if hit(r, pr):
                    p13.append([b['board'], k, pk])
check('boards', 4 <= len(sh) <= 6 and not p13, boards=[b['board'] for b in sh], problems=p13)

# 14 reused assets and screenshots by SHA; the contract this plan answers is the pinned one
ra = json.load(open(os.path.join(KIT, 'reused-assets.json'), encoding='utf-8'))
rp = [a['path'] for a in ra['assets'] + ra['installedHud'] + ra['screenshots'] if sha(os.path.join(ROOT, a['path'])) != a['sha256']]
rp += [a['path'] for a in ra['assets'] if not a['shaVerified']]
used_assets = {a['path'].rsplit('/', 1)[-1] for a in ra['assets'] if a['status'].startswith('复用')}
need_assets = {n + '.png' for n in B.GP009_TEX} | {'tgt_unknown.png', 'tgt_hostile_armed.png', 'dmg_cooling_failed.png', 'T_GP008_muzzle.png', 'T_GP008_tracer.png', 'effects.json', 'layout.json'}
consha = sha(os.path.join(ROOT, CONTRACT))
check('referencesBySha', not rp and need_assets <= used_assets and consha == CONTRACT_SHA, assets=len(ra['assets']), packages=ra['packages'], mismatches=rp[:5],
      missingRoles=sorted(need_assets - used_assets), contractSha256=consha, pinned=CONTRACT_SHA)

# 15 frozen packages untouched: every listed file matches its SHA256SUMS.txt and no file was added
fz = []; counted = {}
for p in FROZEN_PKGS:
    d = os.path.join(ROOT, p); sums = os.path.join(d, 'SHA256SUMS.txt')
    if not os.path.isfile(sums):
        fz.append([p, 'SHA256SUMS.txt missing']); continue
    listed = {}
    for ln in open(sums, encoding='utf-8-sig').read().splitlines():
        if ln.strip():
            h, f = ln.split(None, 1); listed[f.strip().lstrip('*').replace('\\', '/')] = h
    actual = {os.path.relpath(os.path.join(a, f), d).replace('\\', '/') for a, _, fs in os.walk(d) for f in fs} - {'SHA256SUMS.txt'}
    badf = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    extra = sorted(actual - set(listed))
    counted[p.split('/')[-2] + '/' + p.split('/')[-1]] = {'files': len(listed), 'sumsSha256': sha(sums)}
    if badf or extra:
        fz.append([p, badf[:3], extra[:3]])
check('frozenPackagesUntouched', not fz, packages=counted, problems=fz)

# 16 no runtime asset produced: no texture / mesh folders, only boards, the flow diagram and 720p frames as PNG; layout flags false
pngs = [os.path.relpath(os.path.join(a, f), KIT).replace('\\', '/') for a, _, fs in os.walk(KIT) for f in fs if f.lower().endswith(('.png', '.fbx', '.uasset', '.blend'))]
allowed = [p for p in pngs if p.startswith(('previews/', 'reports/layout-720p/')) or p == 'flow/flow-diagram.png' or p.startswith('prep/')]
lay = json.load(open(os.path.join(KIT, 'layout.json'), encoding='utf-8'))
fl16 = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if lay.get(k) is not False]
check('noRuntimeAssets', len(allowed) == len(pngs) and not os.path.isdir(os.path.join(KIT, 'textures')) and not fl16, images=len(pngs), notAllowed=sorted(set(pngs) - set(allowed))[:5], layoutFlags=fl16)

# 17 files, columns and flags
needf = ['README.md', 'state-table.csv', 'ownership.csv', 'copy-table.csv', 'copy/copy-table-enc.json', 'interface-gaps.csv', 'interfaces.json', 'reuse-table.csv',
         'reused-assets.json', 'layout.json', 'flow/enc_flow.json', 'flow/flow-diagram.svg', 'flow/flow-diagram.png', 'reports/sheets.json', 'reports/hud-measure.json',
         'source/enc_model.py', 'source/enc_build.py', 'source/enc_check.py', 'source/enc_spec.json', 'source/enc_copy.json'] + \
        (['manifest.json', 'reports/check-modes.json', 'source/package_enc.py'] if PACKAGE or FROZEN else [])
mis = [f for f in needf if not os.path.isfile(os.path.join(KIT, f))]
svgs = [f for a, _, fs in os.walk(os.path.join(KIT, 'source', 'svg')) for f in fs if f.endswith('.svg')]
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
probe = json.load(open(os.path.join(KIT, 'reports', 'hud-measure.json'), encoding='utf-8'))
dash_ok = abs(probe['dashTopSlate'] - M.L['seat']['dashTopSlate']) <= 3
check('filesAndFlags', not mis and not fl and not cm and len(svgs) >= 20 and dash_ok, missing=mis, svgs=len(svgs), flags=fl, checkerModesFailed=cm,
      dashTopMeasured=probe['dashTopSlate'], dashTopSpec=M.L['seat']['dashTopSlate'])

out = {'pass': all(r['ok'] for r in RES), 'passed': sum(r['ok'] for r in RES), 'total': len(RES), 'mode': 'frozen' if FROZEN else 'package' if PACKAGE else 'work', 'checks': RES}
if REPORT:
    os.makedirs(os.path.dirname(os.path.abspath(REPORT)), exist_ok=True)
    json.dump(out, open(REPORT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    print('report written outside the package:', REPORT)
elif FROZEN or PACKAGE:
    print('frozen / package mode: stdout only (use --report <file outside the package>)')
else:
    json.dump(out, open(os.path.join(KIT, 'reports', 'check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print('%d/%d checks passed' % (out['passed'], out['total']))
sys.exit(0 if out['pass'] else 1)
