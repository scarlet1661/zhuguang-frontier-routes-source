# ART-FLIGHT-01 E237-01 notes (Claude): build the interface supplement in work-notes/ from the frozen staging-p1/effects.json (read only).
# Writes effects-clock.json (two clocks, gate table, JSON patch anchored on the frozen values, cross fixtures, mutants), effects.json
# (= frozen effects.json with that patch applied; FBX / texture paths still resolve against ../staging-p1) and reports/clock-fixtures.json
# (reference-model timelines). No FBX, texture or colour is touched.
# Usage: python fl_notes_build.py <kit dir> <游戏 root>
import sys, os, json, hashlib, copy, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fl_clock as K

BASE_SUMS = '1db2b8ea6c7282a94938b50f981efc8d3391f41df007d625fbd9ba27ff8bff87'
REVIEW = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-FLIGHT-01-main237-review.json'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def ptr(doc, path):
    # JSON pointer -> (parent, key); '-' appends to a list
    parts = [p.replace('~1', '/').replace('~0', '~') for p in path.lstrip('/').split('/')]
    for p in parts[:-1]:
        doc = doc[int(p)] if isinstance(doc, list) else doc[p]
    k = parts[-1]
    return doc, (k if isinstance(doc, dict) else len(doc) if k == '-' else int(k))


def apply_patch(doc, ops):
    doc = copy.deepcopy(doc)
    for op in ops:
        par, k = ptr(doc, op['path'])
        if op['op'] == 'replace':
            if par[k] != op['was']:
                raise ValueError('patch anchor differs at ' + op['path'])
            par[k] = copy.deepcopy(op['value'])
        elif op['op'] == 'add':
            if isinstance(par, dict):
                if k in par:
                    raise ValueError('add over an existing key ' + op['path'])
                par[k] = copy.deepcopy(op['value'])
            else:
                par.insert(k, copy.deepcopy(op['value']))
        else:
            raise ValueError(op['op'])
    return doc


def clean(o):
    # JSON-safe copy of the fixtures: tuples -> lists, non-finite floats -> strings
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, float) and not math.isfinite(o):
        return 'NaN' if o != o else ('Infinity' if o > 0 else '-Infinity')
    return o


QUANTUM = list(K.QUANTUM)
CLOCKS = {
    'continuous': {
        'layers': ['ring', 'motes', 'sheath', 'streaks'],
        'valuesFrom': ['Phase', 'PhaseProgress'], 'visibleWhile': ['ShowQuantum', 'Phase in phases'], 'phases': QUANTUM,
        'clockAdvanceWhile': ['Animate'], 'clockUse': 'art-time scroll of sheath / streaks only (never a speed, never PhaseProgress)',
        'otherPhases': 'every other Phase (inactive, orbital_depart, orbital_arrive, local_approach_ready, manual, rejoin, invalid, unknown) draws 0 here and does NOT affect the one-shot layer'},
    'oneShot': {
        'cues': {k: {'durationS': d, 'gain': g} for k, (d, g) in K.SHOTS.items()}, 'nonVisualCues': ['ChargeStarted', 'ExitStarted'],
        'startOn': "a new edge from this consumer's own FCursor.Poll (same Epoch, same View, new Sequence, AllowCues) carrying a visual cue; the latest edge restarts at 0",
        'advanceWhile': ['AllowCues', 'not held'], 'independentOf': ['ShowQuantum', 'Animate', 'Phase', 'PhaseProgress'],
        'step': 'ShotAgeS += clamp(dt, 0, 0.1); non-finite dt counts as 0', 'flipbookFrame': 'min(floor(ShotAgeS * fps), frames - 1)',
        'endOn': 'ShotAgeS >= durationS (the last flipbook cell is zero, so the end is invisible)',
        'holdWhile': ['Suspended (pause / terminal / report / panel)', 'MAIN235 Frozen without save failure'],
        'clearOn': ['level off / Enabled false', 'snapshot Valid false', 'MAIN235 flight space Valid false', 'HasTransit false', 'View interior', 'BlockReason save_failed', 'BlockReason read_only'],
        'rebaselineOn': ['first bind', 'new Epoch (load / new session)', 'View change'],
        'maxLifetimeS': max(d for d, g in K.SHOTS.values()), 'feedsNavigation': False,
        'notATimeline': 'local and bounded by durationS; never feeds flight time, PhaseProgress, navigation, the continuous clock or any save'},
    'pollEveryFrame': 'FCursor.Poll runs every frame, also while off or held, so a stale edge is consumed and never backfilled',
}
GATES = [
    {'when': 'level off / Enabled false', 'continuous': '0', 'oneShot': 'ended, none started', 'cursor': 'polled (edge consumed)'},
    {'when': 'snapshot Valid false / MAIN235 flight space Valid false / HasTransit false', 'continuous': '0', 'oneShot': 'ended, none started', 'cursor': 'polled'},
    {'when': 'View interior (walking)', 'continuous': '0', 'oneShot': 'ended, none started', 'cursor': 'View change rebaselines; nothing replays on return'},
    {'when': 'BlockReason save_failed / read_only', 'continuous': '0 at once', 'oneShot': 'ended at once', 'cursor': 'polled; a successful retry resumes the continuous layer silently, no replay'},
    {'when': 'Suspended: pause / terminal / report / panel (MAIN235 Frozen)', 'continuous': 'held (values and clock)', 'oneShot': 'held at its current ShotAgeS; resume plays only the remainder', 'cursor': 'polled; AllowCues false so no new edge'},
    {'when': 'ShowQuantum false with AllowCues true (orbital_arrive, manual, orbital_depart, rejoin, ...)', 'continuous': '0', 'oneShot': 'runs on its own clock; new visual edges start', 'cursor': 'polled'},
    {'when': 'Animate false and AllowCues true: ExitCompleted at orbital_arrive, Interrupted at manual', 'continuous': '0, clock stopped', 'oneShot': 'plays and finishes (E237-01)', 'cursor': 'the real edge is delivered once'},
    {'when': 'Animate true (charge / cruise / exit, not suspended)', 'continuous': 'drawn, clock advances', 'oneShot': 'runs side by side (CruiseStarted)', 'cursor': 'polled'},
    {'when': 'new Epoch (load) / View change / first bind', 'continuous': 'recomputed from the snapshot (scroll clock may restart)', 'oneShot': 'live shot ended, nothing replayed', 'cursor': 'rebaseline'},
    {'when': 'same Sequence again (cue kept up to 0.25 s by the runtime)', 'continuous': 'unchanged rule', 'oneShot': 'no restart', 'cursor': 'not delivered twice'},
    {'when': 'new Sequence with Cue None (cleared before this poll), ChargeStarted, ExitStarted, Phase manual without a cue', 'continuous': 'unchanged rule', 'oneShot': 'nothing', 'cursor': 'consumed'},
    {'when': 'dt non-finite / negative / > 0.1 s', 'continuous': 'clock step clamped', 'oneShot': 'step clamped to [0, 0.1]', 'cursor': 'unaffected'},
]
RUNTIME_IDENTITIES = ['Healthy = Valid && !SaveFailed && !ExitSaveFailed && !ReadOnly', 'ShowQuantum = Healthy && View != interior && Phase in {charge, cruise, exit}',
                      'Animate = ShowQuantum && !Suspended', 'AllowCues = Healthy && View != interior && !Suspended', 'Cue = AllowCues ? PresentationCue : None',
                      'FCursor.Poll delivers iff Epoch and View equal its baseline, Sequence differs and AllowCues (MAIN183 WayfarerTransitPresentation.cpp)']


def patch_ops(eff, eff_sha):
    sm = eff['stateMapping']
    return [
        {'op': 'replace', 'path': '/runtime/parameters', 'was': eff['runtime']['parameters'], 'value': eff['runtime']['parameters'] + ['ShotAgeS']},
        {'op': 'replace', 'path': '/runtime/gameplay', 'was': eff['runtime']['gameplay'],
         'value': 'never changes speed, navigation, camera, FOV or exposure; two local presentation clocks only, neither feeds navigation or saves: the continuous '
                  'clock advances only while Animate, the one-shot clock (ShotAgeS) only while a shot is live, AllowCues is true and nothing holds it (stateMapping.clocks)'},
        {'op': 'replace', 'path': '/stateMapping/source', 'was': sm['source'],
         'value': "WFTransitPresentation::FSnapshot (continuous layer) + this consumer's own FCursor.Poll (one-shot layer); MAIN183; MAIN235 adds Valid / Frozen of the "
                  'flight space; E237-01 separates the two clocks (staging-p1-notes effects-clock.json)'},
        {'op': 'replace', 'path': '/stateMapping/off', 'was': sm['off'],
         'value': ['Valid == false', 'View == "interior" (walking)', 'HasTransit == false', 'BlockReason == "save_failed" or "read_only" (both layers 0 at once)', 'level off',
                   'flight-space Valid == false (MAIN235)', 'unknown Cue (ignored, never drawn)']},
        {'op': 'add', 'path': '/stateMapping/continuousOff',
         'value': ['ShowQuantum == false', 'Phase not in {charge, cruise, exit} (includes orbital_arrive, manual and unknown phases; the one-shot layer is not affected)']},
        {'op': 'replace', 'path': '/stateMapping/frozen', 'was': sm['frozen'],
         'value': 'Suspended == true (pause / terminal / report / panel) or MAIN235 Frozen without save failure: hold both layers at the current frame (continuous values, '
                  'continuous clock, the live shot and its ShotAgeS); no new shot (AllowCues is false); resume plays only the remainder, never restarts or replays. '
                  'Animate == false alone is NOT a freeze: ExitCompleted (orbital_arrive) and Interrupted (manual) arrive with Animate false and AllowCues true and must play and finish.'},
        {'op': 'replace', 'path': '/stateMapping/clear/onFailure', 'was': sm['clear']['onFailure'],
         'value': 'Valid false, save failure or read-only: continuous layer 0 at once and the live shot ends; recovery (C retry) resumes the continuous layer silently, no replay'},
        {'op': 'replace', 'path': '/stateMapping/clear/onBindViewChangeLoadResume', 'was': sm['clear']['onBindViewChangeLoadResume'],
         'value': 'FCursor.Poll every frame, also while off or held, so stale edges are consumed; first bind, a new Epoch (load) or a View change rebaselines and ends any live '
                  'shot; resume after a pause keeps the held shot and plays its remainder only; one-shots are never replayed'},
        {'op': 'add', 'path': '/stateMapping/oneShots/Interrupted/alsoClearContinuousNote',
         'value': 'at manual ShowQuantum is already false, so the continuous layer is 0; an optional fade of at most 0.15 s may run only on the one-shot clock'},
        {'op': 'replace', 'path': '/stateMapping/interrupted', 'was': sm['interrupted'],
         'value': "only an Interrupted cue delivered by this consumer's FCursor (a real user stop / pilot takeover of a running transit); Phase == manual or Control == manual "
                  'with Cue None never starts it'},
        {'op': 'add', 'path': '/stateMapping/clocks', 'value': CLOCKS},
        {'op': 'add', 'path': '/revision',
         'value': {'id': 'E237-01', 'package': 'staging-p1-notes', 'base': {'package': 'staging-p1', 'sha256sums': BASE_SUMS, 'file': 'effects.json', 'sha256': eff_sha},
                   'assetRoot': '../staging-p1', 'changed': 'runtime.parameters / runtime.gameplay / stateMapping text and the new stateMapping.clocks only; meshes, textures, '
                   'colours, levels, safety, budget and luminance are the frozen P1 values', 'clockSpec': 'effects-clock.json'}},
    ]


if __name__ == '__main__':
    KIT, ROOT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    BASE = os.path.join(KIT, 'staging-p1'); W = os.path.join(KIT, 'work-notes')
    sums = os.path.join(BASE, 'SHA256SUMS.txt')
    if sha(sums) != BASE_SUMS:
        sys.exit('staging-p1 SHA256SUMS.txt differs from %s' % BASE_SUMS)
    listed = dict((l[66:], l[:64]) for l in open(sums, encoding='utf-8').read().splitlines() if l.strip())
    if sha(os.path.join(BASE, 'effects.json')) != listed['effects.json']:
        sys.exit('frozen effects.json differs from its SHA256SUMS entry')
    eff = json.load(open(os.path.join(BASE, 'effects.json'), encoding='utf-8'))
    ops = patch_ops(eff, listed['effects.json']); merged = apply_patch(eff, ops)
    os.makedirs(os.path.join(W, 'reports'), exist_ok=True)
    runs = {}
    for fx in K.FIXTURES:
        tl = K.run(fx); pr = K.judge(fx, tl); sp = K.snapshot_problems(fx)
        if pr or sp:
            sys.exit('reference model fails %s: %s %s' % (fx['id'], pr, sp[:3]))
        runs[fx['id']] = {'shots': K.shots_of(tl), 'frames': len(tl), 'timeline': [[o['shot'], o['age'], o['cont'], o['clock']] for o in tl]}
    mut = {}
    for m, d in K.MUTANTS.items():
        failed = [fx['id'] for fx in K.FIXTURES if K.judge(fx, K.run(fx, m))]
        mut[m] = dict(d, failedFixtures=failed, caught=all(f in failed for f in d['mustFail']))
        if not mut[m]['caught']:
            sys.exit('mutant %s not caught' % m)
    clock = {
        'schema': 'flight01-effects-clock/1', 'id': 'E237-01', 'author': 'Claude',
        'request': {'path': REVIEW, 'sha256': sha(os.path.join(ROOT, REVIEW))},
        'base': {'package': 'Starship-Interior/artifacts/gameplay-art/ART-FLIGHT-01-flight-visuals-v1/staging-p1', 'sha256sums': BASE_SUMS, 'effects.json': listed['effects.json']},
        'summary': 'continuous quantum layer follows ShowQuantum / Animate; one-shots (CruiseStarted, ExitCompleted, Interrupted) start only from this consumer\'s FCursor '
                   'new edge and run on their own bounded local clock while AllowCues, so ExitCompleted at orbital_arrive and Interrupted at manual (Animate false) play and finish',
        'runtimeIdentities': RUNTIME_IDENTITIES, 'clocks': CLOCKS, 'gates': GATES, 'patch': ops,
        'fixtureModel': {'dtS': K.DT, 'cueLifeFrames': K.CUE_LIFE_FRAMES, 'frameOrder': 'poll FCursor; rebaseline on Epoch / View change; clear gates; hold gates; clamp dt; '
                         'continuous clock if Animate; continuous values; one-shot: clear if !AllowCues, else age += dt and end at durationS, then start a new edge',
                         'source': 'source/fl_clock.py (reference consumer, fixtures, mutants)', 'expectations': 'shots = (cue, start frame, frames whose age advanced, frames held, end frame); '
                         'ranges are [first, last) frame indices'},
        'fixtures': clean(K.FIXTURES), 'mutants': mut,
        'limits': 'consumer-side reference model on CPU; the authoritative state stays MAIN183 / MAIN235 and the real consumer is Codex\'s FWayfarerFlightVisuals::FState; '
                  'not an Unreal, GPU or Shipping run',
    }
    json.dump(clock, open(os.path.join(W, 'effects-clock.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(merged, open(os.path.join(W, 'effects.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'reference-model timelines of every fixture: per frame [shot, ShotAgeS, continuous ring / motes / sheath / streaks, continuous clock]; dt = 1/64 s',
               'fixtures': runs}, open(os.path.join(W, 'reports', 'clock-fixtures.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('NOTES_BUILD fixtures', len(runs), 'mutants caught', sum(v['caught'] for v in mut.values()), '/', len(mut), 'patch ops', len(ops))
