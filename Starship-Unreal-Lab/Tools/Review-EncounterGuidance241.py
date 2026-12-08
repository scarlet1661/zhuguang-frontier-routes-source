"""MAIN241: read-only, independent semantic probes of the frozen UI-04 P0.

Does not build/render/import anything. Writes evidence only outside the author package.
The known-defect assertions document reproducible P0 findings, not acceptance of them.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'Starship-Unreal-Lab'
PACKAGE = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-UI-04-encounter-guidance-proposal/staging-p0'
OUT = LAB / 'Automation/Evidence/EncounterGuidance241-20261030'
EXPECTED = 'e17311eaaae6a70bc1253666ad3433c4d0546a2185e85740c0cde23177739daa'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def package_hashes():
    return {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}


before = package_hashes()
assert before['SHA256SUMS.txt'] == EXPECTED
assert before == json.loads((OUT / 'package-before.json').read_text(encoding='utf-8'))['files']
sys.path.insert(0, str(PACKAGE / 'source'))
import enc_model as M

findings = []


def record(code, name, state, actual, expected, reproduced):
    assert reproduced, name
    findings.append(dict(issue=code, name=name, input=state, observed=actual, required=expected,
                         reproduced=True, scope='frozen CPU reference model; not runtime'))


s = M.state('C1')
o = M.comp_dock(s)
record('E241-01', 'missing_component_defaults_to_normal', s, o,
       'Only propulsion is known degraded; sensor/power/cooling/weapon must stay unavailable, not normal.',
       o['sensor'] == 'normal' and 'sensor' not in s['enc']['components'])
s = M.state('A5', enc={'track': None})
o = M.target(s)
record('E241-01', 'missing_track_defaults_to_clear', s, o,
       'Hide actionable target geometry until track validity is known.', o['style'] == 'clear')
s = M.state('B1', enc={'threat': None}, flight={'navRunning': False, 'mode': 'manual_idle'})
o = M.page(s)
record('E241-01', 'unknown_encounter_still_allows_takeover', s, o,
       'Unknown active encounter suppresses ordinary navigation advice/commands, unless a safe command is explicitly supplied.',
       o['primary'] == ('page.route.btn_takeover', 'C', True))
s = M.state('B4', saveFailed=True)
o = {'dock': M.intent_dock(s), 'world': M.world(s), 'page': M.page(s)}
record('E241-02', 'save_failure_keeps_executing_caption_and_fire_suggestion', s, o,
       'One authoritative hold: no executing caption, no new fire/hit cues, no advancing progress; retain factual threat/damage and retry.',
       o['dock']['label'] == 'enc.intent.defending' and any('muzzle' in x for x in o['world']))
s = M.state('C1', enc={'components': {'propulsion': 'normal', 'cooling': 'failed'},
                      'event': 'component', 'eventArgs': {'component': 'cooling', 'state': 'failed'}})
o = M.journal(s)
record('E241-03', 'component_event_uses_first_nonempty_snapshot_entry', s, o,
       'Exactly 冷却失效 for event payload cooling/failed, independent of component dictionary order.', o == '推进恢复')
s = M.state('C1', enc={'components': {}, 'event': 'component'})
s['enc']['components'] = {}  # state() deep-merges dictionaries; explicitly replace the fixture's existing component.
try:
    M.journal(s)
    error = None
except Exception as exc:
    error = type(exc).__name__
record('E241-03', 'empty_component_event_crashes_reference_model', s, error,
       'Malformed/missing event args produce no success/history entry and no crash.', error == 'StopIteration')

controls = {}
controls['paused_hud_collapses'] = all(M.surfaces(M.state('B4', paused=True))[k] is None
                                     for k in ('strip', 'target', 'compDock', 'intentDock', 'alert', 'toast', 'page'))
controls['terminal_hides_docks_target_next'] = all(M.surfaces(M.state('C6'))[k] is None
                                               for k in ('target', 'compDock', 'intentDock', 'cardNext', 'page'))
controls['lost_not_escaped'] = M.strip(M.state('D2'))['phrase'] == 'enc.threat.lost'
controls['unknown_distance_not_zero'] = M.target(M.state('A5', enc={'distanceText': None}))['tag'] is None
controls['unknown_progress_not_zero'] = M.intent_dock(M.state('B2', enc={'escapeProgress': None}))['progress'] is None
controls['ended_unconfirmed_not_safe'] = '结果未确认' in M.toast(M.state('D5'))['text']
controls['reference_layout_all_combinations'] = next(x['ok'] for x in json.loads((OUT / 'author-check.json').read_text(encoding='utf-8'))['checks'] if x['check'] == 'layoutNoOverlap')
assert all(controls.values()), controls

code_paths = [
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameplay.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameplayStellar.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameplayEngineer.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGameRuntime.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerClientHUD.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerFlightGuidance.cpp',
    'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRepair.cpp',
    'Docs/总体策划.md',
    'Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json',
]
after = package_hashes()
assert before == after
result = dict(id='MAIN241-independent-review', packageSha256sums=EXPECTED, files=len(after),
              controls=controls, findings=findings, sourceSnapshot={p: sha(LAB / p) for p in code_paths},
              packageUnchanged=True, gpuUsed=False, engineStarted=False,
              conclusion='Accept P0 as P1 starting point; three semantic corrections are required in new P1, not a P0 repack.')
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'independent-review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'reproducedProbes': len(findings), 'correctionGroups': sorted({x['issue'] for x in findings}),
                  'positiveControls': controls, 'packageUnchanged': True}, ensure_ascii=False))
