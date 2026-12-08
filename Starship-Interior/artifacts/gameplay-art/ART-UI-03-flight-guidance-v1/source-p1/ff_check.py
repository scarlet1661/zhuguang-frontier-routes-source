# ART-UI-03-P0 checks (CPU, read only). Exit 1 if any check fails, 2 if the report path is refused.
# 16 checks: copy IDs and fields, code sources and old texts, state flow, the approach advice order against the runtime source, rules
# G1 / G5-G10 over an enumeration of existing states, text fit, the 720p font floor for the new elements, HUD layout of every state x view
# x Tab at 1080p / 720p with the cockpit instrument band, synthetic fixtures, ownership / flow diagram / MAIN231 coverage, boards,
# reused-asset SHAs, the frozen packages (every file against its SHA256SUMS.txt), four negative tests that must make a rule fail, files.
# Report policy (same as ART-UI-02-P2): a frozen package (SHA256SUMS.txt present) or --package prints to stdout only; --report must
# resolve outside the checked package and outside every frozen package, otherwise exit 2 and nothing is written.
# A work directory without --report writes <kit>/reports/check.json.
# Usage: python ff_check.py <kit or package dir> <游戏 root> [--package] [--report <file outside any package>]
import sys, os, re, json, itertools, csv, hashlib, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.abspath(sys.argv[1]), 'source'))
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ff_model as FM, ff_build as FB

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
GA = 'Starship-Interior/artifacts/gameplay-art/'
FROZEN_PKGS = [GA + 'ART-UI-01-interface-rebuild-v1/staging-b1', GA + 'ART-UI-01-interface-rebuild-v1/staging-b2', GA + 'ART-UI-01-interface-rebuild-v1/staging-b3',
               GA + 'ART-UI-02-repair-guidance-proposal/staging-p0', GA + 'ART-UI-02-repair-crew-v1/staging-p1', GA + 'ART-UI-02-repair-crew-v1/staging-p2',
               'Starship-Interior/artifacts/freight-art-v132/staging', GA + 'ART-GP-007-interceptor-visual-v1/staging-p2', GA + 'ART-GP-008-combat-feedback-v1/staging-p1',
               GA + 'ART-GP-009-encounter-hud-v1/staging-p1', GA + 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', GA + 'ART-UI-03-flight-guidance-proposal/staging-p0']
P0_SUMS = 'e45eb165b28dc87b1421c55bdc51929c16d254f6ec7e5ecbc903c8b0855bb32e'                 # the frozen plan this kit continues
STATUSES = ('proposed', 'confirmed', 'amended', 'rejected')
FINAL = PACKAGE or FROZEN                                                # formal package: no proposed switch, no pending field, contract present
OTHER_COPY = [GA + 'ART-UI-01-interface-rebuild-v1/staging-b1/copy/copy-table-b1.json', GA + 'ART-UI-01-interface-rebuild-v1/staging-b2/copy/copy-table-b2.json',
              GA + 'ART-UI-01-interface-rebuild-v1/staging-b2/copy/sign-copy-b2.json', GA + 'ART-UI-02-repair-guidance-proposal/staging-p0/copy/copy-table-p0.json',
              GA + 'ART-UI-02-repair-crew-v1/staging-p1/copy/copy-table-p1.json', GA + 'ART-UI-02-repair-crew-v1/staging-p2/copy/copy-table-p2.json']
RT = os.path.join(ROOT, FB.RTDIR)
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


def resolve(n):
    f, lit = n.split('#', 1)
    p = os.path.join(RT, f)
    return os.path.isfile(p) and lit in open(p, encoding='utf-8', errors='replace').read()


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


spec, icons, _, _ = U.load(SRC, ROOT)
C = S.Ctx(spec['tokens'], icons)
copyd = json.load(open(os.path.join(SRC, 'ff_copy.json'), encoding='utf-8'))
rows = copyd['rows']
runtime = '\n'.join(open(os.path.join(RT, f), encoding='utf-8', errors='replace').read() for f in os.listdir(RT) if f.endswith(('.cpp', '.inl', '.h')) and 'Audit' not in f)
IFIDS = [i for i, _, _ in FB.IFS]

# 1 copy IDs: unique, no clash with the installed copy tables (*.inl) or the frozen B1 / B2 / P0 / P1 / P2 tables
inl_ids = set()
for f in os.listdir(RT):
    if f.endswith('.inl'):
        inl_ids |= set(re.findall(r'\{TEXT\("([a-z0-9_.]+)"\)', open(os.path.join(RT, f), encoding='utf-8', errors='replace').read()))
other = set()
for p in OTHER_COPY:
    ids_in(json.load(open(os.path.join(ROOT, p), encoding='utf-8')), other)
ids = [r['id'] for r in rows]
dup = sorted({i for i in ids if ids.count(i) > 1})
clash = sorted(i for i in ids if i in inl_ids or i in other)
check('copyIds', not dup and not clash and len(other) > 100 and len(inl_ids) > 100, rows=len(rows), installedIds=len(inl_ids), frozenTableIds=len(other), duplicates=dup, clashes=clash)

# 2 copy fields: required keys, {placeholders} declared, keys are existing keys, interfaces exist, no developer words in player text
NEED = ['id', 'surface', 'scene', 'replaces', 'old', 'new', 'fields', 'key', 'codeSource', 'interface', 'note']
DEV = ['接口', '验收', 'Unreal', 'Unity', 'IF-', 'TODO', '测试', 'ETA']
fp = []
for r in rows:
    if [k for k in NEED if k not in r]:
        fp.append([r['id'], 'keys']); continue
    if sorted(re.findall(r'\{(\w+)\}', r['new'])) != sorted(r['fields']):
        fp.append([r['id'], 'fields', r['fields']])
    if r['key'] not in ('', 'C', 'X'):
        fp.append([r['id'], 'key', r['key']])
    if r['interface'] and r['interface'] not in IFIDS:
        fp.append([r['id'], 'interface', r['interface']])
    if any(w in r['new'] for w in DEV + FM.FORBIDDEN) or not r['new'].strip():
        fp.append([r['id'], 'text', r['new']])
check('copyFields', not fp, problems=fp)

# 3 code sources: every copy and state needle resolves in WayfarerRuntime/Private; every non-empty old text exists in the runtime
cs = [[r['id'], n] for r in rows for n in r['codeSource'] if not resolve(n)]
cs += [[s[0], n] for s in FB.ST for n in s[4] if not resolve(n)]
old = [[r['id'], r['old']] for r in rows if r['old'] and r['old'] not in runtime]
check('codeSources', not cs and not old, needles=sum(len(r['codeSource']) for r in rows) + sum(len(s[4]) for s in FB.ST), unresolved=cs, oldTextMissing=old)

# 4 state flow: ids unique, groups, coverage of every state, transitions, interfaces, example keys exist in the model
base_keys = set(FM.base().keys()) | {'segment', 'block'}
sids = [s[0] for s in FB.ST]
cov = {x for v in FB.COVER.values() for x in v}
fl = {'duplicates': sorted({i for i in sids if sids.count(i) > 1}), 'uncovered': sorted(set(sids) - cov), 'unknownInCoverage': sorted(cov - set(sids)),
      'badTransition': [k for k, v in FB.TRANSITION.items() if k not in sids or v not in FM.TOAST], 'badInterface': [s[0] for s in FB.ST if s[5] and s[5] not in IFIDS],
      'unknownExampleKeys': [[s[0], k] for s in FB.ST for k in s[3] if k not in base_keys], 'noSource': [s[0] for s in FB.ST if not s[4]],
      'interfacesUnused': [i for i in IFIDS if not any(s[5] == i for s in FB.ST) and not any(r['interface'] == i for r in rows)]}
check('flowStates', not any(fl.values()), states=len(sids), groups=sorted({s[1] for s in FB.ST}), coverage={k: len(v) for k, v in FB.COVER.items()}, problems=fl)

# 5 approach advice: the model's order equals the runtime's (WayfarerApproachFeedback.cpp), and every example yields its named advice
afile = open(os.path.join(RT, 'WayfarerApproachFeedback.cpp'), encoding='utf-8').read()
ORDER = ['ramp', 'brake_vertical', 'brake', 'turn', 'surface_descend', 'surface_align', 'autodock', 'takeover']
pos = [afile.find('TEXT("%s")' % FM.ADVICE[a]) for a in ORDER]
EXPECT = {'A1': 'brake', 'A2': 'turn', 'A3': 'brake_vertical', 'A4': 'autodock', 'A5': 'surface_align', 'A6': 'surface_descend', 'E1': 'ramp', 'M1': 'takeover', 'M2': 'takeover'}
got = {sid: (FB.st(sid)['approach'] or {}).get('adviceId') for sid in EXPECT}
noapp = [s[0] for s in FB.ST if FB.st(s[0])['approach'] and (FB.st(s[0])['phase'] is not None or FB.st(s[0])['cruise'] or FB.st(s[0])['docking'])]
check('approachAdvice', all(p >= 0 for p in pos) and pos == sorted(pos) and got == EXPECT and not noapp, runtimeOrder=dict(zip(ORDER, pos)), expected=EXPECT, got=got,
      approachWhileNavigating=noapp, note='WFApproach is valid only for undocked local flight that navigation is not flying')


# 6 rules G1..G9 over an enumeration of existing states (views x situations x destination type) plus every example
def enumerate_states():
    G = FB.G
    ctx = [dict(dock='haven', port='启明港'), dict(dock='haven', port='启明港', canTravel=False), dict(dock='agri', port='青禾地表港', surfaceDock=True),
           dict(cruise=True, leg='depart', guide=G('exit', '240 m', 0, 0)), dict(cruise=True, leg='transit', scene='destination', guide=G('approach', '1600 m', 0, -3)),
           dict(cruise=True, leg='arrive', scene='destination', guide=G('berth', '400 m', 0, 0)), dict(docking=True, leg='arrive', scene='destination', guide=G('berth', '9 m', 0, 0)),
           dict(saveFailed=True, leg='transit'), dict(phase='cruise', saveFailed=True, segment=1), dict(dock='haven', port='启明港', cargoBusy=True),
           dict(paused=True, manualThrust=True, speed=30, scene='destination', guide=G('berth', '300 m', 0, 0), near=('destination', (0, 10), 300))]
    for sid in ('M1', 'M2', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'E1'):
        ctx.append(dict([r for r in FB.ST if r[0] == sid][0][3]))
    for ph in FM.STELLAR_RUNNING + ('rejoin',):
        for paused in (False, True):
            ctx.append(dict(phase=ph, running=True, paused=paused, eta=None if ph == 'rejoin' else 40, progress=.5, offset=900 if ph == 'rejoin' else 0, segment=1,
                            guide=G('quantum_turn', '9420.3 km', 10, 5)))
    for seg in (0, 1, 2):
        ctx.append(dict(phase='manual', speed=30, segment=seg, guide=G('rejoin', '1200 m', 20, 0), offset=1200))
        ctx.append(dict(phase='manual', segment=seg, stopReason='collision_stellar', guide=G('quantum_entry', '4200 m', 0, 0)))
    gates = [{}, {'panel': 'engineering'}, {'paused': True}, {'report': True}, {'saveFailed': True}, {'readOnly': True}, {'coldFault': True}]   # MAIN232 common.priority
    out = []
    for c in ctx:
        for view in ('walking', 'seated', 'external'):
            for surf in (False, True):
                for gate in gates:
                    kw = dict(c, view=view, **gate)
                    kw.setdefault('destSurface', surf)
                    if surf and 'destination' not in c:
                        kw['destination'] = '青禾地表港'
                    out.append(FM.base(**kw))
    return out + [FB.st(s[0]) for s in FB.ST] + [FM.base(**c[2]) for c in FB.CASES]


def visible(s, h, ins, p, card):
    t = [h['situation'], (h['next'] or ('', None))[0], (h['alert'] or ('', ''))[1], p['caption']] + [k[1] for k in h['keys']]
    t += [S.MODES[ins['mode']][0], ins.get('etaLabel', ''), ins.get('bigOffset', ''), ins.get('offset', ''), ins.get('brake', '')] + list((ins.get('guide') or ['', ''])[:2])
    if card:
        t += [card['title'], card['recommend'], card['note'], card['fact'] or ''] + card['keys'] + [x for r in card['rows'] for x in r[:2]]
    return [x for x in t if x]


def rule_problems(states, rules=None, expect=None):
    """Model output under `rules` checked against the switches in `expect` (both default to ff_rules.json). A switch that is off
    is not checked here: its surface then follows the installed code, which the fixtures record."""
    R = FM.rules_of(rules); E = FM.rules_of(expect)
    pr = []
    g5 = set(FM.NEXT_G5.values()) | {('先手动避让', None)}
    for s in states:
        h, ins, p = FM.hud(s, R), FM.instrument(s, R), FM.page(s, R)
        tag = '%s/%s/%s/%s' % (s['view'], s['phase'] or s['leg'], s['dock'] or 'flying', (s['approach'] or {}).get('adviceId', ''))
        a = s['approach'] or {}
        if FM.pilot(s) and h['next'] is not None and (h['next'] not in g5 or h['next'][0] == p['caption']):
            pr.append(['G1', tag, h['next']])
        gate = s['coldFault'] or FM.frozen(s)
        if 'G5' in E and FM.pilot(s) and not s['stopReason'] and not gate:
            want = FM.NEXT_G5.get(a.get('adviceId'))
            if h['next'] != want:
                pr.append(['G5', tag, h['next'], want])
        if gate:                                                         # E232-FF01: the gate holds for every switch setting
            want = ('重试保存', None) if s['saveFailed'] and not (s['readOnly'] or s['coldFault'] or s['panel'] or FM.blocked(s) or FM.pilot(s)) else None
            if h['next'] != want or (s['coldFault'] and (h['nextOwner'] != 'repair' or FB.card_on(s))):
                pr.append(['E232-FF01', tag, h['next'], h['nextOwner']])
        if 'G10' in E and not FM.docked(s) and FM.frozen(s) and not (ins.get('speed', 0) is None and not {'eta', 'progress', 'bigOffset', 'brake', 'berth', 'offset'} & set(ins)):
            pr.append(['G10-unknown', tag, sorted(ins)])
        if FM.pilot(s) and h['alert'] and h['next'] not in (None, ('先手动避让', None)):
            pr.append(['G10-alertFirst', tag, h['next']])
        if FM.docked(s) and FM.pilot(s) and (s['cargoBusy'] or not s['canTravel']) and p['buttonEnabled']:
            pr.append(['blockedDepart', tag])
        live = FM.stellar(s) and s['running'] and not FM.frozen(s)
        if 'G6' in E and live and s['phase'] in FM.STELLAR_RUNNING and not ('eta' in ins and 'speed' not in ins and ins.get('etaLabel') == '全程'):
            pr.append(['G6', tag, sorted(ins)])
        if 'G6' in E and live and s['phase'] == 'rejoin' and not ('bigOffset' in ins and 'speed' not in ins and 'offset' not in ins):
            pr.append(['G6-rejoin', tag, sorted(ins)])
        if 'G7' in E and not FM.pilot(s) and not FM.docked(s) and h['next'] in (('导航接管', None), ('可离座', None)):
            pr.append(['G7', tag, h['next']])
        land = s['destSurface'] and a.get('nearPort') and a.get('port') == 'destination' and not s['saveFailed'] and not s['docking'] and not FM.auto(s)
        if 'G8' in E and (p['caption'] == '自动着陆') != bool(land):
            pr.append(['G8', tag, p['caption']])
        if FM.docked(s) or not s['destination'] or (FM.stellar(s) and not s['stellarValid']):     # addendum IF-22: none, nothing lit
            seg = None
        elif FM.stellar(s) and s['elapsed'] is not None:
            seg = 0 if s['elapsed'] < s['escape'] else 1 if s['elapsed'] < s['escape'] + s['duration'] else 2
        elif FM.stellar(s):
            seg = FM.SEGMENT.get(s['phase'], s.get('segment', 1))
        else:
            seg = {'origin': 0, 'destination': 2}.get(s['scene'])
        if 'G9' in E and ins['legIndex'] != seg:
            pr.append(['G9', tag, ins['legIndex'], seg])
        keys = [('M', '导览'), ('Tab', '详情')] if not FM.pilot(s) else [('Tab', '详情')] if FM.docked(s) else [('C', '接管'), ('X', '制动'), ('Tab', '详情')]
        if h['keys'] != keys:
            pr.append(['keysUnchanged', tag, h['keys']])
        texts = visible(s, h, ins, p, FM.card(s, R) if FB.card_on(s) else None)
        bad = [t for t in texts if any(f in t for f in FM.FORBIDDEN) or '\n' in t or '\r' in t]
        if bad:
            pr.append(['readings', tag, bad[:3]])
    return pr


STATES = enumerate_states()
rp = rule_problems(STATES)
check('rulesG1toG10', not rp, states=len(STATES), rulesOn=sorted(FM.ACTIVE), checked=['G1'] + [g for g in ('G5', 'G6', 'G7', 'G8', 'G9', 'G10') if g in FM.ACTIVE] +
      ['E232-FF01', 'G10-alertFirst', 'keysUnchanged', 'blockedDepart', 'readings'], problems=rp[:12], note='G2-G4 are principles carried by the card copy; a switch that is off follows the installed code')

# 6b MAIN232 corrections E232-FF01 / FF02: every contract test case holds; the installed instrument must break the FF02 cases (the
#    cases discriminate); fixtures/cases match the model
ce = FB.case_problems()
ci_ = FB.case_problems(FM.INSTALLED)
cf = []
for cid, title, inp, exp in FB.CASES:
    pth = os.path.join(KIT, 'fixtures', 'cases', cid + '.json')
    if not os.path.isfile(pth):
        cf.append([cid, 'missing']); continue
    j = json.load(open(pth, encoding='utf-8'))
    if j['input'] != json.loads(json.dumps(inp, ensure_ascii=False)) or j['output'] != FB.snapshot(FM.base(**inp)):
        cf.append([cid, 'differs'])
check('contractE232', not ce and any(p[0].startswith('FF02') for p in ci_) and not cf, cases=len(FB.CASES), problems=ce, fixtures=cf,
      installedBreaks=sorted({p[0] for p in ci_}), contract='Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-03-flight-guidance-main232.json')

# 7 text fit (1080p design px): HUD situation and next line in the 360 panel, card lines inside the 480 card, page caption in its button
over = []
for s in STATES:
    h = FM.hud(s)
    if 42 + D.text_w(h['situation'], 'medium', 17 * Hd.FONT) > 360 - 14:
        over.append(['hud.situation', h['situation']])
    if h['next'] and 42 + D.text_w(h['next'][0], 'medium', 16 * Hd.FONT) + (10 + 24 if h['next'][1] else 0) > 360 - 14:
        over.append(['hud.next', h['next'][0]])
    if FB.card_on(s):
        c = FM.card(s); P = {k: v * Hd.FONT for k, v in FB.CARD_PT.items()}; inner = FB.CARD_W - 2 * FB.CARD_PAD
        if D.text_w(c['title'], 'bold', P['title']) > inner - 110:
            over.append(['card.title', c['title']])
        for r in c['rows']:
            if FB.CARD_STEP_X + D.text_w(r[1], 'regular', P['step']) > inner:
                over.append(['card.step', r[1]])
        for t, k, wgt in [(c['recommend'], 'recommend', 'medium'), (c['note'], 'note', 'regular'), (c['fact'] or '', 'fact', 'regular')] + [(x, 'keys', 'regular') for x in c['keys']]:
            if D.text_w(t, wgt, P[k]) > inner:
                over.append(['card.' + k, t])
    if FM.pilot(s) and D.text_w(FM.page(s)['caption'], 'medium', 17 * Hd.FONT) + 44 > 380 - 28:
        over.append(['page.button', FM.page(s)['caption']])
check('textFit', not over, states=len(STATES), overflow=sorted({tuple(o) for o in over})[:12])

# 8 720p font floor for the new or changed elements (HUD next line >= 14 px, card text and keycaps >= 12 px; P2 floors)
low = []; mins = {'hud.next': 99, 'card': 99}
for sid in sids:
    s = FB.st(sid, tab=True)
    dl, boxes, h = FB.frame_dl(C, s, None)
    for p in dl:
        if p['k'] != 'text' or not p['s'].strip():
            continue
        px = p['size'] * 720 / 1080; f = p.get('field') or ''
        if f == 'hud.next':
            mins['hud.next'] = min(mins['hud.next'], round(px, 2))
            if px < 14 - 1e-6:
                low.append([sid, p['s'], round(px, 2)])
    if FB.card_on(s):
        cdl, _ = FB.card_dl(C, 0, 0, s)
        for p in cdl:
            if p['k'] == 'text' and p['s'].strip():
                px = p['size'] * 720 / 1080; mins['card'] = min(mins['card'], round(px, 2))
                if px < 12 - 1e-6:
                    low.append([sid, p['s'], round(px, 2)])
check('font720Floor', not low, minPx720=mins, floors={'hud.next': 14, 'cardTextAndKeycaps': 12}, low=low[:8],
      note='strip, toast and page labels are the installed / B1 components and are not changed by this plan')

def hit(a, b, eps=0.5):
    return min(a[2], b[2]) - max(a[0], b[0]) > eps and min(a[3], b[3]) - max(a[1], b[1]) > eps


quad = FB.screen_quad(spec)
qbox = [min(x for x, _ in quad), min(y for _, y in quad), max(x for x, _ in quad), max(y for _, y in quad)]

# 9 HUD layout for every state in the walking, seated and external views, Tab closed and open, at 1080p and 720p: safe area, no overlaps,
#   nothing over the projected main instrument in the seated view (the cockpit safety band)
lay = []; frames = 0
for sid in sids:
    for view in ('walking', 'seated', 'external'):
        for tab in (False, True):
            s = FB.st(sid, view=view, tab=tab)
            dl, boxes, _ = FB.frame_dl(C, s, FB.toast_of(sid)); frames += 2
            for res, sc, m in (('1080p', 1.0, 24), ('720p', 720 / 1080, 16)):
                bx = {k: [v * sc for v in b] for k, b in boxes.items()}; Wd, Hd_ = 1920 * sc, 1080 * sc
                for k, b in bx.items():
                    if b[0] < m - 1e-6 or b[1] < m - 1e-6 or b[2] > Wd - m + 1e-6 or b[3] > Hd_ - m + 1e-6:
                        lay.append([sid, view, tab, res, k, 'outside safe area'])
                for (k1, a), (k2, b) in itertools.combinations(bx.items(), 2):
                    if hit(a, b):
                        lay.append([sid, view, tab, res, k1, k2, 'overlap'])
            if view == 'seated':
                lay += [[sid, 'seated', tab, k, 'enters the main instrument band'] for k, b in boxes.items() if hit(b, qbox)]
check('hudLayout1080And720', not lay, frames=frames, instrumentBand=[round(v) for v in qbox], problems=lay[:10])

# 10 synthetic fixtures: inputs equal the flow examples and the expected outputs equal the model (proposed and installed)
fx = []
for s_ in FB.ST:
    pin = os.path.join(KIT, 'fixtures', 'states', s_[0] + '.json'); pex = os.path.join(KIT, 'fixtures', 'expected', s_[0] + '.json')
    if not (os.path.isfile(pin) and os.path.isfile(pex)):
        fx.append([s_[0], 'missing']); continue
    if json.load(open(pin, encoding='utf-8'))['input'] != json.loads(json.dumps(s_[3], ensure_ascii=False)):
        fx.append([s_[0], 'input differs'])
    if json.load(open(pex, encoding='utf-8')) != dict(FB.snapshot(FM.base(**s_[3])), toast=FB.toast_of(s_[0])):
        fx.append([s_[0], 'expected differs'])
check('fixtures', not fx, states=len(FB.ST), problems=fx[:8])

# 11 ownership, flow diagram and coverage of the situations MAIN231 lists
TOPICS = ['停靠装卸未就绪', '手动离港 / 巡航', '一键导航接管', '手动接回', '驾驶途中离座', '量子各现有阶段', '量子真实中断', '进入目标近区', '方向 / 速度不合适', '可停靠',
          '停靠中 / 完成', '暂停 / 读档', '保存失败重试']
op = {'topicsMissing': [t for t in TOPICS if not FB.COVER.get(t)], 'ownershipUnresolved': [o[0] for o in FB.OWN if o[4] and not resolve(o[4])],
      'ownershipInterfaces': [i for i in IFIDS if not any(o[5] == i for o in FB.OWN)], 'ownershipDuplicates': sorted({o[0] for o in FB.OWN if [x[0] for x in FB.OWN].count(o[0]) > 1}),
      'diagramEdges': [[f, t] for f, t, _ in FB.FLOW_EDGES if f not in FB.FLOW_NODES or t not in FB.FLOW_NODES],
      'diagramIsolated': [k for k in FB.FLOW_NODES if not any(k in e[:2] for e in FB.FLOW_EDGES) and FB.FLOW_NODES[k][1] < 600],
      'files': [f for f in ('ownership.csv', 'flow/flow-diagram.svg', 'flow/flow-diagram.png') if not os.path.isfile(os.path.join(KIT, f))]}
check('ownershipFlowCoverage', not any(op.values()), topics=len(TOPICS), ownershipRows=len(FB.OWN), diagram={'nodes': len(FB.FLOW_NODES), 'edges': len(FB.FLOW_EDGES)}, problems=op,
      note='bottom-row diagram nodes are interruptions that can happen in any leg')

# 12 boards: 4-6 key-state boards, images and 720p frames present, boxes inside the safe area, no overlaps, seated HUD clear of the instrument
sheets = json.load(open(os.path.join(KIT, 'reports', 'sheets.json'), encoding='utf-8'))['sheets'] if os.path.isfile(os.path.join(KIT, 'reports', 'sheets.json')) else []
bp = []
if len(sheets) != len(FB.BOARDS) or not 4 <= len(sheets) <= 6:
    bp.append(['boards', len(sheets)])
bp += [[b['id'], 'describes switched-off rules - revise its title / captions', sorted(set(b['needs']) - FM.ACTIVE)] for b in FB.BOARDS if set(b['needs']) - FM.ACTIVE]
for sh in sheets:
    if not os.path.isfile(os.path.join(KIT, 'previews', sh['sheet'])) or not os.path.isfile(os.path.join(KIT, 'reports', 'layout-720p', sh['board'] + '-720p.png')):
        bp.append([sh['sheet'], 'image missing'])
    for res, key, (Wd, Hd_), m in (('1080p', 'boxes', (1920, 1080), 24), ('720p', 'boxes720', (1280, 720), 16)):
        for k, b in sh[key].items():
            if b[0] < m - 1e-6 or b[1] < m - 1e-6 or b[2] > Wd - m + 1e-6 or b[3] > Hd_ - m + 1e-6:
                bp.append([sh['sheet'], res, k, 'outside safe area', b])
        for (k1, a), (k2, b) in itertools.combinations(sh[key].items(), 2):
            if hit(a, b):
                bp.append([sh['sheet'], res, k1, k2, 'overlap'])
    if sh['view'] == 'seated':
        bp += [[sh['sheet'], k, 'enters the projected instrument'] for k, b in sh['boxes'].items() if hit(b, qbox)]
check('boards', not bp, boards=len(sheets), instrumentBox=[round(v) for v in qbox], problems=bp)

# 13 reused assets and screenshots by SHA-256
rprob = []
ra = os.path.join(KIT, 'reused-assets.json')
if os.path.isfile(ra):
    r = json.load(open(ra, encoding='utf-8'))
    for a in r['assets'] + r['screenshots'] + [r['gp007Index']]:
        if sha(os.path.join(ROOT, a['path'])) != a['sha256']:
            rprob.append(a['path'])
check('referencesBySha', not rprob and os.path.isfile(ra), mismatches=rprob)

# 14 frozen packages untouched: every listed file matches its SHA256SUMS.txt and no file was added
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
    bad = [f for f, h in listed.items() if not os.path.isfile(os.path.join(d, f)) or sha(os.path.join(d, f)) != h]
    extra = sorted(actual - set(listed))
    counted[p.split('/')[-2] + '/' + p.split('/')[-1]] = {'files': len(listed), 'sumsSha256': sha(sums)}
    if bad or extra:
        fz.append([p, bad[:3], extra[:3]])
check('frozenPackagesUntouched', not fz, packages=counted, problems=fz)

# 15 negative tests: switching any one active rule back to the installed behaviour must make its rule check fail
NEG = {g: bool([x for x in rule_problems(STATES, rules=FM.ACTIVE - {g}) if x[0].split('-')[0] == g]) for g in ('G5', 'G6', 'G7', 'G8', 'G9', 'G10') if g in FM.ACTIVE}
check('negativeTests', len(NEG) > 0 and all(NEG.values()), caught=NEG, note='each active switch turned off in memory (installed behaviour); nothing is written')

# 16 switches and binding slots: valid statuses, every copy row bound once, every existing field resolves today; in a formal package
#    no switch may still be proposed, no field may be pending, and the contract file must match its SHA
rules_doc = json.load(open(os.path.join(SRC, 'ff_rules.json'), encoding='utf-8'))
slots = json.load(open(os.path.join(SRC, 'ff_slots.json'), encoding='utf-8'))['slots']
bound = [c for sl in slots for c in sl['copyIds']]
cpath = os.path.join(SRC, 'ff_contract.json')
contract = json.load(open(cpath, encoding='utf-8')) if os.path.isfile(cpath) else None
fmap = (contract or {}).get('fields', {})
pend = [FB.field_key(sl, f) for sl in slots for f in sl['fields'] if f['kind'] == 'pending' and FB.field_key(sl, f) not in fmap]
active_ids = {r['id'] for r in rows if r.get('status', 'active') == 'active'}
sp = {'ruleIds': sorted({r['id'] for r in rules_doc['rules']} ^ set(FM.RULE_IDS)),
      'badStatus': [r['id'] for r in rules_doc['rules'] + rules_doc['interfaces'] if r['status'] not in STATUSES],
      'rejectedButOn': [r['id'] for r in rules_doc['rules'] if r['status'] == 'rejected' and r['on']],
      'badDepends': [r['id'] for r in rules_doc['rules'] for d in r['dependsOn'] if d not in IFIDS],
      'sourcePackage': [] if rules_doc['source']['sha256sums'] == P0_SUMS else [rules_doc['source']['sha256sums']],
      'unbound': sorted(active_ids - set(bound)), 'boundTwice': sorted({c for c in bound if bound.count(c) > 1}), 'unknownBound': sorted(set(bound) - active_ids),
      'retiredWithoutReplacement': [r['id'] for r in rows if r.get('status') == 'retired' and not (r.get('replacedBy') and set(r['replacedBy']) <= active_ids)],
      'badCopyStatus': [r['id'] for r in rows if r.get('status', 'active') not in ('active', 'retired')],
      'p0IdsLost': sorted({r['id'] for r in json.load(open(os.path.join(ROOT, GA + 'ART-UI-03-flight-guidance-proposal/staging-p0/copy/copy-table-ff.json'), encoding='utf-8'))['rows']}
                          - {r['id'] for r in rows}),
      'slotRule': [sl['widget'] for sl in slots if sl['rule'] not in (None,) + FM.RULE_IDS],
      'unresolved': ['%s.%s' % (sl['widget'], f['name']) for sl in slots for f in sl['fields'] if not resolve(f['codeSource'])],
      'pendingNoInterface': [p for p in pend if not any(f.get('interface') in IFIDS for sl in slots for f in sl['fields'] if FB.field_key(sl, f) == p)]}
if FINAL:
    sp['stillProposed'] = [r['id'] for r in rules_doc['rules'] + rules_doc['interfaces'] if r['status'] == 'proposed']
    sp['pendingFields'] = pend
    sp['contract'] = [] if contract and os.path.isfile(os.path.join(ROOT, contract['contract']['path'])) and sha(os.path.join(ROOT, contract['contract']['path'])) == contract['contract']['sha256'] \
        else ['ff_contract.json missing or SHA differs']
check('switchesAndSlots', not any(sp.values()), mode='formal' if FINAL else 'draft (pending allowed)', rulesOn=sorted(FM.ACTIVE),
      statuses={r['id']: r['status'] for r in rules_doc['rules'] + rules_doc['interfaces']}, slots=len(slots), pendingFields=pend, problems=sp)

# 16b contract conformance (when ff_contract.json exists): both contract SHAs, switches = the addendum's decisions, field map = the addendum's,
#     every value the model emits inside the addendum's value domains, IF-23 rows = the base contract's bindings
cc = {}
if contract:
    add_p = os.path.join(ROOT, contract['contract']['path']); base_p = os.path.join(ROOT, contract['baseContract']['path'])
    ok_sha = os.path.isfile(add_p) and sha(add_p) == contract['contract']['sha256'] and os.path.isfile(base_p) and sha(base_p) == contract['baseContract']['sha256']
    cc['sha'] = [] if ok_sha else ['contract / base contract SHA differs']
    if ok_sha:
        add = json.load(open(add_p, encoding='utf-8')); base = json.load(open(base_p, encoding='utf-8'))
        mine = {r['id']: (r['status'], r['on']) for r in rules_doc['rules']}
        cc['rules'] = [[r['id'], mine.get(r['id']), (r['status'], r['on'])] for r in add['rules'] if mine.get(r['id']) != (r['status'], r['on'])]
        cc['interfaces'] = [[i['id'], i['status']] for i in add['interfaces'] if {x['id']: x['status'] for x in rules_doc['interfaces']}.get(i['id']) != i['status']]
        cc['fields'] = [] if contract['fields'] == add['fields'] else ['ff_contract fields differ from the addendum']
        dom = add['fieldDefinitions']
        advice_vals = {(s['approach'] or {}).get('adviceId', 'none') for s in STATES}
        seg_vals = {FM.segment(s) for s in STATES}
        cc['adviceDomain'] = sorted(advice_vals - set(dom['hud.next.approach.adviceId']['values']))
        cc['segmentDomain'] = sorted(seg_vals - set(dom['pfd.legs.segment']['values']))
        stp = dom['detail.flight.guide.card']['fields']['steps']
        cc['cardSteps'] = [] if all(x in stp for x in FM.STEP_IDS) else ['step ids']
        bk = next(i for i in base['interfaces'] if i['id'] == 'IF-23')['keys']
        cc['keys'] = [] if {a: k for a, k, _, _ in FM.KEYS} == bk else [{a: k for a, k, _, _ in FM.KEYS}, bk]
        cc['keyContexts'] = sorted({c for _, _, _, cs in FM.KEYS for c in cs} - {'walking', 'seated', 'external'})
        cc['unknownViewKeys'] = [len(FM.key_rows('unknown'))] if FM.key_rows('unknown') else []
    if FINAL:                                                            # the package names both contracts by full SHA
        cr = os.path.join(KIT, 'contract-reference.json')
        crj = json.load(open(cr, encoding='utf-8')) if os.path.isfile(cr) else {}
        cc['contractReference'] = [] if (crj.get('contract') or {}).get('sha256') == contract['contract']['sha256'] and \
            (crj.get('baseContract') or {}).get('sha256') == contract['baseContract']['sha256'] else ['contract-reference.json must carry both contract SHAs']
check('contractConformance', bool(contract) and not any(cc.values()) if FINAL else not any(cc.values()), contract=(contract or {}).get('contract'),
      adviceValuesSeen=sorted({(s['approach'] or {}).get('adviceId', 'none') for s in STATES}), segmentValuesSeen=sorted({FM.segment(s) for s in STATES}), problems=cc)

# 17 components: every state x surface present at 1080p and 720p (the instrument once), well-formed SVG, sizes as in the index, fields = model
import xml.etree.ElementTree as ET
cp_ = []
ci = os.path.join(KIT, 'components', 'index.json')
comps = json.load(open(ci, encoding='utf-8'))['components'] if os.path.isfile(ci) else []
want = {(sid, surf) for sid in sids for surf in FB.SURFACES if FB.has_surface(FB.st(sid), surf)}
have = {(c['state'], c['surface']) for c in comps}
cp_ += [['missing', k] for k in sorted(want - have)] + [['extra', k] for k in sorted(have - want)]
for c in comps:
    dl, w, h = FB.component(C, c['surface'], c['state'])
    if [w, h] != c['size'] or sorted({p['field'] for p in dl if p.get('field')}) != c['fields']:
        cp_.append([c['state'], c['surface'], 'differs from the model'])
    for f in c['files']:
        try:
            root_ = ET.parse(os.path.join(KIT, f)).getroot()
            sc = 1.0 if '/1080p/' in f else 720 / 1080
            if abs(float(root_.get('width')) - round(w * sc, 2)) > .01 or root_.get('viewBox') != '0 0 %g %g' % (w, h):
                cp_.append([f, 'size'])
        except Exception as ex:
            cp_.append([f, repr(ex)[:80]])
check('components', not cp_ and len(comps) > 0, components=len(comps), files=sum(len(c['files']) for c in comps), problems=cp_[:10])

# 18 layout.json matches the constants the components were drawn with, and the seated band includes the b1 band
lp = []
lj = os.path.join(KIT, 'layout.json')
if os.path.isfile(lj):
    L = json.load(open(lj, encoding='utf-8'))
    cd = L['hud']['card']
    if [cd['w'], cd['pad'], cd['stepX'], cd['fontPt'], cd['keycapPx']] != [FB.CARD_W, FB.CARD_PAD, FB.CARD_STEP_X, FB.CARD_PT, FB.CARD_KEYCAP_PX]:
        lp.append('card constants')
    if L['hud']['seatedSafeBand']['b1'] != FB.SEATED_BAND_B1 or L['hud']['situation']['nextFontPt'] != 16:
        lp.append('seated band / next font')
    if sorted(L['boards']) != sorted(b['id'] for b in FB.BOARDS) or L['rulesOn'] != sorted(FM.ACTIVE):
        lp.append('boards / rules')
else:
    lp.append('layout.json missing')
check('layout', not lp, problems=lp)

# 19 files, columns and flags
bfile = 'data/bindings.json' if FINAL or not pend else 'data/bindings-draft.json'
need = ['README.md', 'state-table.csv', 'copy-table.csv', 'ownership.csv', 'copy/copy-table-ff.json', 'flow/ff_flow.json', 'flow/flow-diagram.svg', 'flow/flow-diagram.png',
        'reports/sheets.json', 'reused-assets.json', 'layout.json', 'components/index.json', 'data/rules.json', bfile, 'source/ff_model.py', 'source/ff_build.py', 'source/ff_check.py',
        'source/ff_copy.json', 'source/ff_rules.json', 'source/ff_slots.json'] + (['manifest.json', 'reports/check-modes.json', 'contract-reference.json'] if FINAL else [])
mis = [f for f in need if not os.path.isfile(os.path.join(KIT, f))]
if os.path.isfile(os.path.join(KIT, 'state-table.csv')):
    head = next(csv.reader(open(os.path.join(KIT, 'state-table.csv'), encoding='utf-8-sig')))
    if head != FB.COLS:
        mis.append(['state-table columns', head])
    if sum(1 for _ in csv.reader(open(os.path.join(KIT, 'state-table.csv'), encoding='utf-8-sig'))) - 1 != len(FB.ST):
        mis.append(['state-table rows'])
fl = []; cm = []
if os.path.isfile(os.path.join(KIT, 'manifest.json')):
    m = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
    fl = [k for k in ('unrealVerified', 'gpuVerified', 'installed') if m.get(k) is not False]
if os.path.isfile(os.path.join(KIT, 'reports', 'check-modes.json')):
    cm = [k for k, v in json.load(open(os.path.join(KIT, 'reports', 'check-modes.json'), encoding='utf-8'))['modes'].items() if not v['ok']]
check('filesAndFlags', not mis and not fl and not cm, missing=mis, flags=fl, checkerModesFailed=cm)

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
