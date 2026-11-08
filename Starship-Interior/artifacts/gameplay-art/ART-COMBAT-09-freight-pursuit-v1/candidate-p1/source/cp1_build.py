# ART-COMBAT-09 (Claude, MAIN403 follow-up): build the integration-ready delta candidate-p1 from cp1_spec.json + cp1_fixtures.json.
# Verifies every reused file by SHA: the runtime contract (+ parent + evidence index), the six MAIN403 originals (read-only, referenced
# by relative path, never copied), the frozen candidate-p0 trend glyphs (via its SHA256SUMS), GP009 frame / arrow and fonts. The contract's
# source snapshot and the engineering work tree (Pursuit404, uncommitted) are recorded with their current SHA; cited runtime lines are
# located by content at build time. Writes work-p1/pursuit-p1.html and work-p1/data/{snapshot-fixtures,field-map,delta,layout,copy,reuse}.json.
# Usage: python cp1_build.py <source dir> <work dir> <游戏 root>
import sys, os, json, hashlib, re, time
SRC, WORK, G = sys.argv[1:4]
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def rel(p): return os.path.relpath(p, G).replace('\\', '/')
SPEC, FIX = jl(os.path.join(SRC, 'cp1_spec.json')), jl(os.path.join(SRC, 'cp1_fixtures.json'))
CON = jl(gp(SPEC['contract'])); PAR = gp(SPEC['parentContract']); EVI = gp(SPEC['originals'])
assert sha(PAR) == CON['parentContract']['sha256'], 'parent contract changed'
assert sha(EVI) == CON['evidence']['sha256'], 'originals index changed'
SNAPSHOT = [{'path': rel(s['path']), 'sha256': s['sha256'], 'current': sha(s['path']), 'matches': sha(s['path']) == s['sha256']} for s in CON['sourceSnapshot']]
for s in SNAPSHOT:
    if not s['matches']: s['note'] = 'changed after the contract by uncommitted engineering work (MAIN404 Pursuit404); recorded, not used as a rule source'
WIP = [{'path': p, 'sha256': sha(gp(p)), 'modified': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(gp(p)))), 'status': 'uncommitted engineering work tree, read for alignment only'} for p in SPEC['engineeringWip']]
REUSE = []
def reuse(relpath, role, expected=None, via=None):
    h = sha(gp(relpath)); REUSE.append({'path': relpath, 'sha256': h, 'role': role, 'expected': expected, 'verifiedBy': via, 'matches': expected is None or expected == h})
    assert expected is None or expected == h, relpath; return gp(relpath)
reuse(SPEC['contract'], 'runtime handover contract (MAIN403 follow-up)'); reuse(rel(PAR), 'parent contract', CON['parentContract']['sha256'], SPEC['contract'])
reuse(rel(EVI), 'MAIN403 originals index', CON['evidence']['sha256'], SPEC['contract'])
# ---- MAIN403 originals: read-only, referenced by relative path (result / save-failure layouts are drawn over them)
ORIG = jl(EVI); BASES = {}
for view, state in SPEC['installed']['views'].items():
    for im in ORIG['images']:
        if im['state'] != state: continue
        p = reuse(rel(im['path']), 'MAIN403 ordinary Shipping original (%s, %dp), read-only' % (state, im['height']), im['sha256'], rel(EVI))
        BASES.setdefault(view, {})[str(im['height'])] = {'path': rel(im['path']), 'sha256': im['sha256'], 'rel': os.path.relpath(p, WORK).replace('\\', '/')}
assert all(len(v) == 2 for v in BASES.values()) and len(BASES) == 2, BASES
for im in ORIG['images']:
    if im['state'] == 'freight-settled': reuse(rel(im['path']), 'MAIN403 original (settlement, F2 ledger) - checked, not part of the pursuit layout', im['sha256'], rel(EVI))
# ---- frozen candidate-p0 (glyphs reused, not copied)
P0 = SPEC['basePackage']; S0 = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(gp(P0 + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
reuse(P0 + '/SHA256SUMS.txt', 'frozen candidate-p0 sums'); assert sha(gp(P0 + '/SHA256SUMS.txt')).startswith('fc6ba369'), 'candidate-p0 sums changed'
GL = {}
for k in ('closing', 'steady', 'opening'):
    f = 'glyphs/T_CB09_Trend_%s.svg' % k.capitalize(); GL[k] = open(reuse(P0 + '/' + f, 'candidate-p0 trend glyph SVG (reused)', S0[f], P0 + '/SHA256SUMS.txt'), encoding='utf-8').read()
    f2 = f.replace('.svg', '.png'); reuse(P0 + '/' + f2, 'candidate-p0 trend glyph PNG 36 px = 18 SU (for Slate, reused)', S0[f2], P0 + '/SHA256SUMS.txt')
# ---- GP009 frame / arrow, fonts
GP9 = 'Starship-Interior/artifacts/gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1'
S9 = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(gp(GP9 + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
for f in ('layout.json', 'source/svg/T_GP009_OffscreenArrow_Clear.svg', 'source/svg/T_GP009_TargetFrame_Clear.svg'):
    reuse(GP9 + '/' + f, 'GP009 frame / arrow', S9[f], GP9 + '/SHA256SUMS.txt')
for f in sorted(os.listdir(gp(SPEC['fonts']))):
    if f.endswith('.ttf'): reuse(SPEC['fonts'] + '/' + f, 'HarmonyOS Sans SC (installed FreightArt132 font)')
# ---- cited runtime lines, located by content (pinned with the current file SHA)
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
def lines(f, *needles):
    L = open(gp(RT + f), encoding='utf-8').read().split('\n'); out = {}
    for n in needles:
        hit = [i + 1 for i, l in enumerate(L) if n in l]; assert hit, (f, n); out[n] = hit
    return {'path': RT + f, 'sha256': sha(gp(RT + f)), 'lines': out}
CITED = [lines('Private/WayfarerFreightPursuit.cpp', 'Map WFFreightPursuit::Presentation', 'const bool Observed=', 'Set(Contact0,"rangeMetres"', '{"exit",Make(', '{"outcome",', '{"canResumeRoute"'),
         lines('Private/WayfarerEncounterUI.cpp', 'FContext Context(', 'if(I(E,"rules")==3)', 'Set(Source.Target,"distanceText"', 'void FCursor::Baseline'),
         lines('Private/WayfarerWorkbench298.inl', '保存失败，遭遇已暂缓', '重试保存   C', 'TEXT("接应区　%.0f m")', '已脱离截击艇', '手动驾驶 · X', '导航接管 · C', 'const bool Pursuit404='),
         lines('Private/WayfarerPursuitHUD404.inl', 'L.Opaque={', 'if(Cockpit)L.Opaque.Add(', 'V.Trend=Trend==', 'V.Ink=Trend==', 'Box(FVector2f(32,110)', 'for(const auto& S:V.Target.Strokes)Stroke(S.A,S.B,V.Ink)', 'Range appears only in the status strip'),
         lines('Private/WayfarerInterceptor317.inl', 'ContactRange=FString::Printf(TEXT("%.1f km")', 'const bool Observed=!Formal'),
         lines('Private/WayfarerEncounterPresentation.cpp', 'FTargetPlan Target(', 'if(Screen!=TEXT("on")){', 'Out.Reason=TEXT("arrow-under-ui")', 'own-hull-occlusion'),
         lines('Private/WayfarerCharacter.cpp', 'void AWayfarerCharacter::Travel()', 'void AWayfarerCharacter::StopFlight()', 'void AWayfarerCharacter::ToggleMenu()'),
         lines('Private/WayfarerPracticeHUD393.inl', 'case EResult::Patrol:return TEXT("已进入接应区")', 'TEXT("拉开"):TEXT("逼近")')]
def cite(f, n): c = next(c for c in CITED if c['path'].endswith(f)); return '%s:%s' % (f, ','.join(map(str, c['lines'][n])))
# ---- assets for the page
arrow = open(gp(GP9 + '/source/svg/T_GP009_OffscreenArrow_Clear.svg'), encoding='utf-8').read()
arrow = re.sub(r'<\?xml[^>]*\?>\s*', '', arrow); arrow = re.sub(r'<!--.*?-->\s*', '', arrow, flags=re.S).replace('fill="#FFFFFF"', 'fill="%s"' % SPEC['tokens']['gp009']['state.error'][0])
ASSETS = {'arrow': arrow, 'glyph': GL, 'bases': BASES}
# ---- data
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
open(os.path.join(WORK, 'data', 'snapshot-fixtures.json'), 'wb').write(open(os.path.join(SRC, 'cp1_fixtures.json'), 'rb').read())
FIELDS = [
 {'field': 'contact.observed', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', 'const bool Observed='),
  'rule': '!Hold && result Pursuing && Separation <= 3200 m - player-side detection, never enemy Tracking; a range threshold, not radar / line of sight',
  'presentation': 'false: status row 1 reads 截击艇　位置不明 (state.warn), accent bar state.warn; no marker, distance or trend; nothing reads as safe'},
 {'field': 'contact.rangeMetres', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', 'Set(Contact0,"rangeMetres"'),
  'rule': 'only when observed', 'presentation': '%.0f m exactly once, status row 1 after the target name; never at the marker'},
 {'field': 'contact.trend', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', 'Set(Contact0,"rangeMetres"'),
  'rule': 'engine thresholds: opening > 1 m/s, closing < -1 m/s, else steady; unknown when not observed',
  'presentation': 'candidate-p0 glyph (18 SU) + 逼近 / 持平 / 拉开 in the trend token, right after the distance'},
 {'field': 'contact.marker', 'status': 'planned wrapper (native plan; drawn by the work tree)', 'source': cite('WayfarerEncounterPresentation.cpp', 'FTargetPlan Target('),
  'rule': 'GP009 native projection; Opaque = tabs band, right controls, status box, exterior readout, cockpit console rect [300,704,1620,1080] (measured); on screen = frame only (never an arrow), OwnHull hides an occluded target; arrow only off / behind on the true bearing, hidden when its outer 40% is covered',
  'presentation': 'state.error strokes with the GP009 outline, no label; the trend colour never tints the marker'},
 {'field': 'exit.kind / exit.boundaryMetres', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', '{"exit",Make('),
  'rule': 'kind patrol for a valid rules-3 snapshot; boundary = |hauler - patrol| - 500 m', 'presentation': 'status row 2 接应区　%.0f m (moved from the installed escape pane, same format)'},
 {'field': 'mode', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', 'Map WFFreightPursuit::Presentation'),
  'rule': 'navigation | manual', 'presentation': 'cockpit: main instrument only; exterior: installed readout 模式, once'},
 {'field': 'outcome', 'status': 'actual (installed)', 'source': cite('WayfarerFreightPursuit.cpp', '{"outcome",'),
  'rule': 'none | patrol | lost_contact; temporary unseen stays none', 'presentation': 'await pane: patrol 已进入接应区 (' + cite('WayfarerPracticeHUD393.inl', 'case EResult::Patrol:return TEXT("已进入接应区")') + '), lost_contact 已脱离截击艇 (installed)'},
 {'field': 'canResumeRoute', 'status': 'actual + planned guards', 'source': cite('WayfarerFreightPursuit.cpp', '{"canResumeRoute"'),
  'rule': 'patrol | lost_contact plus transaction / read-only guards', 'presentation': 'installed await button 导航接管   C (选择去向   C with several ports); C resumes from the current position'},
 {'field': 'hold', 'status': 'planned wrapper', 'source': cite('WayfarerEncounterUI.cpp', 'FContext Context('),
  'rule': "WFEncounterUI::Context reason; Presentation's Hold bool alone is insufficient",
  'presentation': 'save_failed: installed pane 保存失败，遭遇已暂缓 + 重试保存   C, no live box or marker; pause / panel / terminal: nothing'},
 {'field': 'active', 'status': 'planned wrapper', 'source': cite('WayfarerEncounterUI.cpp', 'if(I(E,"rules")==3)'), 'rule': 'eligible rules 3 and phase escape (await is the result)', 'presentation': 'status box, marker and C / X controls only while active, outcome none and hold none'},
 {'field': 'view', 'status': 'actual', 'source': 'existing player view', 'rule': 'cockpit | exterior | walking | terminal', 'presentation': 'cockpit and exterior as above; walking and terminal add nothing'},
 {'field': 'actions', 'status': 'keys actual; per-state enabled flags planned', 'source': cite('WayfarerCharacter.cpp', 'void AWayfarerCharacter::Travel()') + ', ' + cite('WayfarerCharacter.cpp', 'void AWayfarerCharacter::StopFlight()') + ', ' + cite('WayfarerCharacter.cpp', 'void AWayfarerCharacter::ToggleMenu()'),
  'rule': 'travel / stop / external / pause only; no new key; no practice:*', 'presentation': 'keys and the right-hand 导航接管 · C / 手动驾驶 · X run only when the supplied action is enabled'}]
COMMANDS = {'C': {'commandId': 'travel', 'meaning': 'navigation takeover; save retry while save_failed; after a confirmed outcome, resume the delivery route from the current position. Never switches to manual.',
                  'correction': 'candidate-p0 called C a navigation / manual toggle - wrong, corrected here; the frozen p0 package is unchanged'},
            'X': {'commandId': 'stop', 'meaning': 'manual takeover; keeps position and velocity (caption 手动驾驶 · X, not 制动, while the pursuit is active)'},
            'V': {'commandId': 'external', 'meaning': 'existing view change'}, 'Esc': {'commandId': 'pause', 'meaning': 'existing pause (ToggleMenu -> TogglePause)'}}
jd({'id': 'ART-COMBAT-09 p1 field map - actual vs planned', 'contract': SPEC['contract'], 'commands': COMMANDS, 'fields': FIELDS,
    'holds': CON['holds'], 'knownLimits': CON['knownLimits'], 'installed': False, 'installedSource': None}, os.path.join(WORK, 'data', 'field-map.json'))
WIPD = [
 {'item': 'status box contents', 'workTree': 'three rows: 截击艇　N m / trend text 正在逼近 / 正在拉远 / 距离稳定 with stroke chevrons / 接应区　N m (' + cite('WayfarerPursuitHUD404.inl', 'V.Trend=Trend==') + ')',
  'p1': 'two rows: 截击艇　N m + candidate-p0 glyph + 逼近 / 持平 / 拉开 (the installed practice wording) / 接应区　N m; unseen: 截击艇　位置不明', 'why': 'one glance, no empty row when unseen, delivered glyph instead of ad-hoc strokes, same words as the drill'},
 {'item': 'box look', 'workTree': 'fill (.014,.024,.031,.96) linear, accent = trend ink', 'p1': 'installed Pane298 look #0B181E + 1 px #1F3238; accent 3 SU state.error when observed, state.warn when unseen', 'why': 'matches the other installed panes; the accent says threat, the trend has its own colour'},
 {'item': 'marker colour', 'workTree': 'frame / arrow drawn in the trend ink (' + cite('WayfarerPursuitHUD404.inl', 'for(const auto& S:V.Target.Strokes)Stroke(S.A,S.B,V.Ink)') + ')',
  'p1': 'GP009 state.error with the dark outline, independent of the trend', 'why': 'a teal hostile frame reads as safe / friendly; identity stays red'},
 {'item': 'cockpit mask', 'workTree': 'band [0,704,1920,1080] (' + cite('WayfarerPursuitHUD404.inl', 'if(Cockpit)L.Opaque.Add(') + ')',
  'p1': 'console rect [300,704,1620,1080] measured on the originals (housing bar from y 704, bezel from y 770)', 'why': 'protects the instrument and housing; leaves the lower corners for off-screen arrows. The band is acceptable but hides those arrows'},
 {'item': 'save failure', 'workTree': 'reason line hidden while Pursuit404 (' + cite('WayfarerWorkbench298.inl', '保存失败，遭遇已暂缓') + '), only 重试保存   C',
  'p1': 'keep 保存失败，遭遇已暂缓 above 重试保存   C', 'why': 'player copy rule: a blocked action shows its reason beside the exit'},
 {'item': 'right controls', 'workTree': '导航接管 · C / 手动驾驶 · X while active (' + cite('WayfarerWorkbench298.inl', '手动驾驶 · X') + ')', 'p1': 'same', 'why': 'states the corrected C / X'},
 {'item': 'range at the marker', 'workTree': 'never (' + cite('WayfarerPursuitHUD404.inl', 'Range appears only in the status strip') + ')', 'p1': 'same; GP009 tag / pill not used', 'why': 'one place'},
 {'item': 'world bracket', 'workTree': 'legacy marker hidden (audit legacyMarkerHidden)', 'p1': 'same (its %.1f km is a camera distance, ' + cite('WayfarerInterceptor317.inl', 'ContactRange=FString::Printf(TEXT("%.1f km")') + ')', 'why': 'one distance'}]
DELTA = [
 {'element': 'status box (top left, 32,110, 326 wide)', 'installed': 'none (MAIN403 shows 接应区　N m in the centre pane)', 'p1': 'row 1 截击艇　N m + trend glyph + word, or 截击艇　位置不明; row 2 接应区　N m', 'reuse': 'candidate-p0 trend glyphs, installed Pane298 colours'},
 {'element': 'enemy marker', 'installed': 'world-space red bracket with %.1f km camera distance; nothing off screen', 'p1': 'GP009 native frame / arrow, red, no label; world bracket hidden in rules 3', 'reuse': 'GP009 staging-p1 frame / arrow'},
 {'element': 'right-hand controls (active pursuit)', 'installed': 'none (encounter pane returns first)', 'p1': '导航接管 · C, 手动驾驶 · X, 离座 · E / 进入船内 · E', 'reuse': 'installed BenchButton'},
 {'element': 'exterior readout (active pursuit)', 'installed': 'none (encounter pane returns first)', 'p1': 'installed plate: 目的地 / 模式 / 航行 / 距离 - speed and mode once outside the cockpit', 'reuse': 'installed ExteriorReadout'},
 {'element': 'escape centre pane', 'installed': '接应区　N m', 'p1': 'not shown while active; the line moves to status row 2', 'reuse': '—'},
 {'element': 'await pane', 'installed': '已脱离截击艇 + 导航接管   C', 'p1': 'patrol reads 已进入接应区; lost_contact unchanged', 'reuse': 'installed Pane298'},
 {'element': 'save failure pane', 'installed': '保存失败，遭遇已暂缓 + 重试保存   C', 'p1': 'unchanged; no live box or marker', 'reuse': 'installed'},
 {'element': 'cockpit console protection', 'installed': 'n/a', 'p1': 'Opaque rect [300,704,1620,1080]', 'reuse': 'measurement'}]
jd({'id': 'ART-COMBAT-09 p1 delta vs installed MAIN403, and vs the engineering work tree', 'vsInstalled': DELTA, 'vsWorkTree': WIPD, 'workTree': WIP}, os.path.join(WORK, 'data', 'delta.json'))
COPY = [{'key': k, 'text': v['text'], 'new': v['new'], 'source': v.get('source'), 'command': v.get('command')} for k, v in SPEC['copy'].items()]
jd({'table': COPY, 'dropped': SPEC['dropped'], 'rule': 'no new strings; numbers come from the snapshot'}, os.path.join(WORK, 'data', 'copy.json'))
jd({'units': SPEC['units'], 'tiers': SPEC['tiers'], 'installed': SPEC['installed'], 'box': SPEC['box'], 'gp009': SPEC['gp009'], 'trend': SPEC['trend'],
    'masks': {'cockpit': ['tabs + 限速 (measured)', 'right controls', 'status box', 'console rect [300,704,1620,1080] (measured)'], 'exterior': ['tabs + 限速 (measured)', 'right controls', 'status box', 'readout']},
    'measured': 'data/geometry.json (DOM, every state x view x tier)'}, os.path.join(WORK, 'data', 'layout.json'))
jd({'reused': REUSE, 'contractSourceSnapshot': SNAPSHOT, 'engineeringWorkTree': WIP, 'citedSources': CITED, 'bases': BASES,
    'derivedInHtml': {'arrow': 'T_GP009_OffscreenArrow_Clear core fill = state.error', 'glyph': 'candidate-p0 SVG, core #FFFFFF replaced by the trend token'}, 'new': []}, os.path.join(WORK, 'data', 'reuse.json'))
html = open(os.path.join(SRC, 'cp1.template.html'), encoding='utf-8').read()
font = os.path.relpath(gp(SPEC['fonts']), WORK).replace('\\', '/') + '/'
for k, v in (('/*@FONT@*/', font), ('/*@SPEC@*/', json.dumps(SPEC, ensure_ascii=False)), ('/*@SNAP@*/', json.dumps(FIX, ensure_ascii=False)), ('/*@ASSETS@*/', json.dumps(ASSETS, ensure_ascii=False))):
    assert k in html, k; html = html.replace(k, v)
assert '</script' not in json.dumps(ASSETS) and '</script' not in json.dumps(FIX) and '</script' not in json.dumps(SPEC)
open(os.path.join(WORK, 'pursuit-p1.html'), 'w', encoding='utf-8', newline='\n').write(html)
print('CP1_BUILD reuse', len(REUSE), 'all match', all(r['matches'] for r in REUSE), 'snapshot changed', [s['path'].split('/')[-1] for s in SNAPSHOT if not s['matches']],
      'wip', [w['path'].split('/')[-1] + '@' + w['modified'][11:] for w in WIP], 'cited', len(CITED), 'html', len(html))
