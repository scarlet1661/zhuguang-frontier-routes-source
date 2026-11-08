# ART-COMBAT-09 (Claude, MAIN403): build the formal freight-pursuit presentation candidate from cp_spec.json + cp_fixtures.json.
# Reused assets are resolved by path and verified against their package SHA256SUMS (GP009 staging-p1, GP007 index via GP009
# reused-assets.json, COMBAT08 staging-p0); white sprites are tinted at build time into data URIs (derived renders, sources recorded).
# The only new vectors are the three distance-trend glyphs (closing / steady / opening), told apart by shape, written as SVG + PNG
# (2 px per Slate unit, straight alpha, outer 2 px transparent). Writes work/pursuit.html, work/data/*.json, work/glyphs/*.
# Usage: python cp_build.py <source dir> <work dir> <游戏 root>
import sys, os, json, hashlib, base64, io, re
import numpy as np
from PIL import Image
SRC, WORK, G = sys.argv[1:4]
def jl(p): return json.load(open(p, encoding='utf-8'))
def jd(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
SPEC, FIX = jl(os.path.join(SRC, 'cp_spec.json')), jl(os.path.join(SRC, 'cp_fixtures.json'))
CONTRACT = jl(gp(SPEC['contract']))
GP9 = 'Starship-Interior/artifacts/gameplay-art/ART-GP-009-encounter-hud-v1/staging-p1'
C08 = 'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-08-patrol-rendezvous-v1/staging-p0'
def sums(pkg): return {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(gp(pkg + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
S9, S8 = sums(GP9), sums(C08)
REUSE = []
def reuse(rel, role, expected=None, via=None):
    h = sha(gp(rel)); REUSE.append({'path': rel, 'sha256': h, 'role': role, 'expected': expected, 'verifiedBy': via, 'matches': expected is None or expected == h}); return gp(rel)
for f in ('layout.json', 'reused-assets.json', 'textures/T_GP009_ThreatHatch.png', 'textures/T_GP009_LostDash.png', 'source/svg/T_GP009_OffscreenArrow_Clear.svg',
          'source/svg/T_GP009_TargetFrame_Clear.svg', 'source/svg/T_GP009_Plate.svg', 'source/svg/T_GP009_TagPlate.svg'):
    reuse(GP9 + '/' + f, 'GP009 encounter HUD (frame / arrow / strip / tag / pill)', S9.get(f), GP9 + '/SHA256SUMS.txt')
RA = jl(gp(GP9 + '/reused-assets.json')); icon = [a for a in RA['assets'] if a.get('key') == 'tgt_hostile_armed'][0]
reuse(icon['path'], 'GP007 identity icon tgt_hostile_armed (strip, tag, pill)', icon['sha256'], GP9 + '/reused-assets.json')
reuse(C08 + '/data/rendezvous-beacons.json', 'COMBAT08 three lights (patrol zone world cue, recommended C)', S8.get('data/rendezvous-beacons.json'), C08 + '/SHA256SUMS.txt')
for f in sorted(os.listdir(gp(SPEC['fonts']))):
    if f.endswith('.ttf'): reuse(SPEC['fonts'] + '/' + f, 'HarmonyOS Sans SC (installed /Game/Wayfarer/Runtime/FreightArt132)')
for r in CONTRACT['reuse']:
    rel = os.path.relpath(r['path'], G).replace('\\', '/'); reuse(rel, 'MAIN403 contract reuse entry', r['sha256'], 'ART-COMBAT-09 contract')
SRCSNAP = [{'path': os.path.relpath(s['path'], G).replace('\\', '/'), 'sha256': s['sha256'], 'matches': os.path.exists(s['path']) and sha(s['path']) == s['sha256']} for s in CONTRACT['sourceSnapshot']]
for s in SRCSNAP:
    if not s['matches']: s['note'] = 'changed after the contract (engineering WIP); this candidate takes no value from it'
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
CITED = [{'path': RT + f, 'sha256': sha(gp(RT + f)), 'lines': l} for f, l in (
    ('WayfarerWorkbench298.inl', '138 BenchButton; 170 Pane298; 873-879 tabs; 881-929 encounter pane (887-888 save failure, 894-898 escape line 接应区 %.0f m = uncommitted WIP, 922 已脱离截击艇 + 导航接管 / 选择去向); 931-936 right controls; 937-981 ExteriorReadout'),
    ('WayfarerEncounterPresentation.cpp', '9-17 Active; 44-119 Target frame / label / arrow placement'),
    ('WayfarerEncounterUI.cpp', '26-68 context, holds, TargetVisible; 75 截击艇; 79-88 rules-3 pursuit adapter in the work tree (uncommitted WIP: track lost when unobserved, distanceText %.0f m); 94-97 CanRequestIntent'),
    ('WayfarerInterface225.cpp', '21 Metres'),
    ('WayfarerInterceptor317.inl', '274-309 world-space contact bracket; 305 %.1f km; 288 range hidden during the practice'),
    ('WayfarerPracticeHUD393.inl', '28 距接应区, 36 已进入接应区, 90 拉开 / 逼近'),
    ('WayfarerCharacter.cpp', '46-57 key bindings; 78 ToggleView -> external; 141-147 ToggleMenu -> TogglePause; 159 Travel -> travel; 160 StopFlight -> stop'),
    ('WayfarerClientHUD.cpp', '237-242 practice keys (practice:pause) vs campaign V -> external with WFFlightGuidance::CanToggleView'))]

def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def tint_png(path, token, opacity=1.0):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float64); c = hexrgb(SPEC['tokens']['gp009'][token][0])
    out = np.zeros_like(a); out[..., 0], out[..., 1], out[..., 2] = c; out[..., 3] = np.round(a[..., 3] * opacity)
    buf = io.BytesIO(); Image.fromarray(out.astype(np.uint8), 'RGBA').save(buf, 'PNG', optimize=True); return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
arrow = open(gp(GP9 + '/source/svg/T_GP009_OffscreenArrow_Clear.svg'), encoding='utf-8').read()
arrow = re.sub(r'<\?xml[^>]*\?>\s*', '', arrow); arrow = re.sub(r'<!--.*?-->\s*', '', arrow, flags=re.S)
arrow = arrow.replace('fill="#FFFFFF"', 'fill="%s"' % SPEC['tokens']['gp009']['state.error'][0])

# ---------------------------------------------------------------- the new trend glyphs (glyphSU square; SVG in 28-unit space, core white, GP009 dark outline)
GLYPH = {'closing': ['M 2.5 5 L 12.5 14 L 2.5 23 Z', 'M 25.5 5 L 15.5 14 L 25.5 23 Z'],    # two triangles pointing at each other: range shrinking
         'opening': ['M 12.5 5 L 2.5 14 L 12.5 23 Z', 'M 15.5 5 L 25.5 14 L 15.5 23 Z'],   # pointing apart: range growing
         'steady': ['M 3 8.5 L 25 8.5 L 25 12 L 3 12 Z', 'M 3 16 L 25 16 L 25 19.5 L 3 19.5 Z']}
def glyph_svg(name):
    d = ''.join('<path d="%s"/>' % p for p in GLYPH[name])
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28">'
            '<g id="outline" fill="none" stroke="#0B1A1E" stroke-opacity="0.85" stroke-width="3" stroke-linejoin="round">%s</g>'
            '<g id="core" fill="#FFFFFF" stroke="none">%s</g></svg>') % (d, d)
def polys(name): return [np.array([[float(v) for v in seg.split()[1:3]] for seg in re.findall(r'[ML] [^MLZ]+', p)]) for p in GLYPH[name]]
def raster(name, n, ss=16):   # n px square (2 px per SU), exact area sampling of the 28-unit geometry
    g = (np.arange(n * ss) + .5) / ss * (28 / n); X, Y = np.meshgrid(g, g); px_, py = X.ravel(), Y.ravel(); core = np.zeros(px_.shape, bool); line = np.full(px_.shape, np.inf)
    for P in polys(name):
        ins = np.zeros(px_.shape, bool)
        for (x1, y1), (x2, y2) in zip(P, np.roll(P, -1, 0)):
            if y1 != y2: ins ^= ((y1 > py) != (y2 > py)) & (px_ < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
            dx, dy = x2 - x1, y2 - y1; t = np.clip(((px_ - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy), 0, 1)
            line = np.minimum(line, np.hypot(px_ - (x1 + t * dx), py - (y1 + t * dy)))
        core |= ins
    cov_core = core.reshape(n, ss, n, ss).mean((1, 3)); cov_out = ((line <= 1.5) | core).reshape(n, ss, n, ss).mean((1, 3))
    a_out = cov_out * .85; a = cov_core + a_out * (1 - cov_core)                                   # white core over the dark outline
    rgb = np.where(a[..., None] > 0, (cov_core[..., None] * 255 + (a_out * (1 - cov_core))[..., None] * np.array([11, 26, 30])) / np.maximum(a, 1e-9)[..., None], 255)
    return np.dstack([np.clip(rgb + .5, 0, 255).astype(np.uint8), np.round(a * 255).astype(np.uint8)])
os.makedirs(os.path.join(WORK, 'glyphs'), exist_ok=True); GL = {}
for k in GLYPH:
    s = glyph_svg(k); open(os.path.join(WORK, 'glyphs', 'T_CB09_Trend_%s.svg' % k.capitalize()), 'w', encoding='utf-8', newline='\n').write(s); GL[k] = s
    Image.fromarray(raster(k, 2 * SPEC['trend']['glyphSU']), 'RGBA').save(os.path.join(WORK, 'glyphs', 'T_CB09_Trend_%s.png' % k.capitalize()), optimize=True)
ASSETS = {'hatchError': tint_png(gp(GP9 + '/textures/T_GP009_ThreatHatch.png'), 'state.error'), 'dashWarn': tint_png(gp(GP9 + '/textures/T_GP009_LostDash.png'), 'state.warn'),
          'iconError': tint_png(gp(icon['path']), 'state.error'), 'iconWarn': tint_png(gp(icon['path']), 'state.warn'), 'arrow': arrow, 'glyph': GL}

# ---------------------------------------------------------------- data: fixtures (verbatim input), bindings (deltas only), layout rules, copy, reuse
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
open(os.path.join(WORK, 'data', 'snapshot-fixtures.json'), 'wb').write(open(os.path.join(SRC, 'cp_fixtures.json'), 'rb').read())
P = {'installed': False, 'installedSource': None}
FIELDS = [
 ('active', 'bool', 'Strip, contact marker and the readout zone binding exist only while true and outcome is none.'),
 ('view', 'cockpit|chase|walking|terminal', 'Cockpit: no HUD speed / mode (main instrument). Chase: existing ExteriorReadout. Walking / terminal: strip only, no frame, arrow, lights or pane (the GP009 layout.json walking / terminal rule).'),
 ('hold', 'none|pause|terminal|save_failed', 'pause: all pursuit HUD hidden under the existing pause menu. terminal: strip only. save_failed: existing pane 保存失败，遭遇已暂缓 + 重试保存   C keeps priority and the marker stays (visual tracking survives save failure, WayfarerEncounterPresentation.cpp:10-16); which actions remain is the supplied guard.'),
 ('contact.observed', 'bool', 'false removes marker, distance and trend; the strip turns to 位置不明 (warn stripe, icon at 60%) - never a safe or success state. Not FRun.Tracking (that is the enemy tracking the player).'),
 ('contact.rangeM', 'number|null', 'Distance as target.distanceText %.0f m, the format the engineering work-tree adapter writes (WayfarerEncounterUI.cpp:86, uncommitted WIP); null hides it. Shown once: in the tag / pill, or - piloting only, when the native rules leave no label (arrow-under-ui, under-ui, no free slot) - after the target name in the strip.'),
 ('contact.trend', 'closing|steady|opening|unknown', 'New: glyph + word after the distance - closing 逼近 (state.warn), steady 持平 (text.secondary), opening 拉开 (accent.teal); unknown hides both. Thresholds / smoothing are engineering.'),
 ('contact.marker', 'screen-position/offscreen-direction|null', 'on: GP009 frame (projected size x1.15, 56-360 SU) + tag below / above / right / left; off or behind: GP009 arrow on the true bearing (outer 40%) + pill; null: nothing. Masks = opaque HUD + the cockpit main-instrument polygon (WayfarerEncounterPresentation.cpp:44-119 rules).'),
 ('exit.kind', 'patrol|null', 'patrol: COMBAT08 three lights mark the zone (occulting while guiding, steady once entered); chase: ExteriorReadout 目的地 shows 接应区 and 距离 shows exit.distanceM while outcome is none; cockpit: the same exit feeds the existing main-instrument guidance (engineering binding, not redrawn here), no HUD copy. null: no zone cue, the voyage destination stays.'),
 ('exit.distanceM', 'number|null', 'Distance to the effective boundary, WFUI225::Metres; no ETA, countdown or percentage.'),
 ('outcome', 'none|lost_contact|patrol', 'patrol: pane 已进入接应区; lost_contact: pane 已脱离截击艇; none: no success cue. Temporary unseen never becomes lost_contact here.'),
 ('navigationMode', 'manual|navigation', 'Shown once: main instrument (cockpit) or ExteriorReadout 模式 (chase).'),
 ('canResumeRoute', 'bool', 'Pane button 导航接管   C (travel) only after a confirmed outcome and while true; no automatic restart.'),
 ('actions', 'existing-command-id/enabled/key list', 'Supplied guards: a key or click runs only when its action is enabled. C travel (helm navigation toggle while active, route resume after a confirmed outcome, retry on save failure - the runtime decides), X stop, V external, Esc pause. Disabled resume / retry buttons draw as the existing disabled BenchButton. No practice:* command in the campaign.')]
BIND = {'id': 'ART-COMBAT-09 bindings - new formal-pursuit deltas only', 'status': 'planned', 'installed': False, 'installedSource': None,
        'runtime': 'campaign pursuit adapter not implemented (MAIN403); pursuit.html reads data/snapshot-fixtures.json (synthetic)',
        'fields': [dict(P, field=f, type=t, presentation=u) for f, t, u in FIELDS],
        'commands': [{'key': 'C', 'commandId': 'travel', 'source': 'AWayfarerCharacter::Travel (WayfarerCharacter.cpp:159)', 'meaningInSample': {
                         'nav': 'active pursuit: helm navigation / manual toggle (existing ownership, displayed once)',
                         'resume': 'confirmed outcome && canResumeRoute: route resume, also the pane button 导航接管   C (existing, WayfarerWorkbench298.inl:922)',
                         'retry': 'hold save_failed: retry save, also the pane button 重试保存   C (existing C.RetryCommandId travel, WayfarerEncounterUI.cpp:29 / WayfarerWorkbench298.inl:888)'}},
                     {'key': 'X', 'commandId': 'stop', 'source': 'AWayfarerCharacter::StopFlight (WayfarerCharacter.cpp:160)'},
                     {'key': 'V', 'commandId': 'external', 'source': 'ClientHUD V with WFFlightGuidance::CanToggleView (WayfarerClientHUD.cpp:242); the author does not move the camera'},
                     {'key': 'Esc', 'commandId': 'pause', 'source': 'AWayfarerCharacter::ToggleMenu -> TogglePause (WayfarerCharacter.cpp:141-147); no command id, named pause here'},
                     {'key': None, 'commandId': 'encounter:escape', 'source': 'existing decision pane (WayfarerEncounterUI.cpp:43); unchanged, outside these mid-pursuit states'}],
        'guardRule': 'pursuit.html never derives a guard: every key and click looks up the supplied action (snapshot.actions; walkingActions while walking; the hold-pause actions while paused) and runs only when enabled is true; the log records supplied vs executed.',
        'engineeringChangesImplied': [
            'WayfarerWorkbench298.inl:881-929 returns before the right-hand controls and the ExteriorReadout during decision / escape / await; the active chase keeps both (readout owns speed / mode outside the cockpit per the contract).',
            'GP009 strip / frame / arrow / tag / pill are not drawn by the runtime yet (WayfarerEncounterPresentation::Target is audited only); the installed contact is the world-space red bracket with %.1f km (WayfarerInterceptor317.inl:274-309), whose range text the practice already hides (288). The campaign pursuit should hide that bracket text too, so the distance appears once.',
            'The cockpit main-instrument polygon joins the marker masks so the arrow / pill never cover it.',
            'The work-tree rules-3 adapter (WayfarerEncounterUI.cpp:79-88) already sets track lost and no distance when unobserved; trend, exit and the outcome mapping are still to be supplied.',
            'The work-tree escape pane line 接应区 %.0f m (WayfarerWorkbench298.inl:894-898, uncommitted WIP) is shown whenever a patrol point exists and would repeat the readout distance; this candidate keeps the zone distance once (chase readout / cockpit main-instrument guidance), only for a reachable exit, and uses the pane for the confirmed outcome and save failure only.',
            'When the native projection leaves no drawable label while piloting, the distance + trend move into the strip after the target name (closing-low fixture); engineering decides that from the same TargetPlan result (Mode Hidden / HasLabel false).'],
        'notIncluded': ['ETA, countdown, escape percentage', 'enemy Tracking as player visibility', 'weapon range, damage, save fields, win / loss rules', 'new keys, pages or practice:* commands']}
jd(BIND, os.path.join(WORK, 'data', 'bindings.json'))
COPY = [{'key': k, 'text': v['text'], 'new': v['new'], 'source': v.get('source'), 'command': v.get('command')} for k, v in SPEC['copy'].items()]
jd({'table': COPY, 'rule': 'no numbers baked into copy; distances come from the snapshot; new strings: %s' % ', '.join(c['text'] for c in COPY if c['new'])}, os.path.join(WORK, 'data', 'copy.json'))
LAYOUT = {'units': SPEC['units'], 'tiers': SPEC['tiers'], 'existing': SPEC['existing'], 'gp009': SPEC['gp009'], 'trend': SPEC['trend'],
          'newElements': {'trend glyph + word': 'after the distance inside the GP009 tag / pill: glyph %d SU, gap %d, word %d pt Medium in the trend colour; T_CB09_Trend_{Closing,Steady,Opening}.png (%d px, 2 px per SU) + SVG' % (
                              SPEC['trend']['glyphSU'], SPEC['trend']['gap'], SPEC['trend']['wordFont'], 2 * SPEC['trend']['glyphSU']),
                          'strip fallback': 'piloting only: when the native rules leave no tag / pill (arrow-under-ui, under-ui, no free label slot), the same distance (17 pt Medium) + glyph + word (17 pt Medium) follow the target name in the GP009 strip; never both'},
          'masks': {'cockpit': ['tabs', 'commands', 'strip', 'pane', 'console polygon'], 'chase': ['tabs', 'commands', 'strip', 'pane', 'readout']},
          'measured': 'data/geometry.json (DOM, every state x view x tier)'}
jd(LAYOUT, os.path.join(WORK, 'data', 'layout.json'))
jd({'reused': REUSE, 'contractSourceSnapshot': SRCSNAP, 'citedSources': CITED, 'derivedInHtml': {'hatchError': 'T_GP009_ThreatHatch x state.error', 'dashWarn': 'T_GP009_LostDash x state.warn',
     'iconError': 'tgt_hostile_armed x state.error', 'iconWarn': 'tgt_hostile_armed x state.warn (drawn at 60%)', 'arrow': 'T_GP009_OffscreenArrow_Clear core fill = state.error'},
    'new': ['T_CB09_Trend_Closing', 'T_CB09_Trend_Steady', 'T_CB09_Trend_Opening']}, os.path.join(WORK, 'data', 'reuse.json'))
html = open(os.path.join(SRC, 'cp.template.html'), encoding='utf-8').read()
font = os.path.relpath(gp(SPEC['fonts']), WORK).replace('\\', '/') + '/'   # same depth for work/ and candidate-p0/
for k, v in (('/*@FONT@*/', font), ('/*@SPEC@*/', json.dumps(SPEC, ensure_ascii=False)), ('/*@SNAP@*/', json.dumps(FIX, ensure_ascii=False)), ('/*@ASSETS@*/', json.dumps(ASSETS, ensure_ascii=False))):
    assert k in html, k; html = html.replace(k, v)
assert '</script' not in json.dumps(ASSETS) and '</script' not in json.dumps(FIX)
open(os.path.join(WORK, 'pursuit.html'), 'w', encoding='utf-8', newline='\n').write(html)
bad = [r['path'] for r in REUSE if not r['matches']]
print('CP_BUILD', 'reuse', len(REUSE), 'reuse mismatch', bad, 'contract snapshot changed', [s['path'].split('/')[-1] for s in SRCSNAP if not s['matches']], 'glyphs', list(GL), 'html', len(html))
