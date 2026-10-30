# ART-FLIGHT-01 E237-01 (Claude): reference consumer model of the two presentation clocks, the MAIN183 snapshot rules it is fed with,
# cross fixtures with declarative expectations, and mutant consumers that must fail them. Pure Python, no I/O; imported by
# fl_notes_build.py (writes the fixtures and their timelines) and fl_notes_check.py (re-runs everything read only).
#  - continuous layer: values are a pure function of Phase / PhaseProgress while ShowQuantum; its scroll clock advances only while Animate.
#  - one-shot layer: started only by this consumer's own FCursor new edge; its local clock (ShotAgeS) advances while AllowCues and not held,
#    independent of ShowQuantum / Animate, and ends at durationS. It never feeds PhaseProgress, flight time or the continuous clock.
import math

DT = 1.0 / 64.0                                     # exact binary step, so frame counts are exact
QUANTUM = ('charge', 'cruise', 'exit')
SHOTS = {'CruiseStarted': (0.8, 0.6), 'ExitCompleted': (1.0, 1.0), 'Interrupted': (0.5, 1.0)}   # durationS, gain (effects.json oneShots)
CUE_LIFE_FRAMES = 16                                 # MAIN183 AgePresentationCue clears a cue after 0.25 s


def snapshot(st, epoch, seq, cue):
    # MAIN183 FWayfarerGameplay::TransitPresentation() identities; st = authored inputs of one frame
    valid, view, has = st.get('valid', True), st.get('view', 'cockpit'), st.get('hasTransit', True)
    susp, block = st.get('suspended', False), st.get('block')
    phase = st.get('phase', 'inactive') if valid and has else ('invalid' if not valid else 'inactive')
    healthy = valid and block not in ('save_failed', 'read_only')
    show = healthy and view != 'interior' and phase in QUANTUM
    allow = healthy and view != 'interior' and not susp
    reason = 'invalid_source' if not valid else block if block in ('save_failed', 'read_only') else 'interior_view' if view == 'interior' else \
        (block or 'paused') if susp else ''
    return {'Epoch': epoch, 'Sequence': seq, 'Cue': cue if allow else 'None', 'Phase': phase, 'Control': st.get('control', 'navigation' if phase in QUANTUM else 'none'),
            'View': view, 'BlockReason': reason, 'PhaseProgress': st.get('p', 0.0), 'HasTransit': has, 'Valid': valid, 'Suspended': susp,
            'ShowQuantum': show, 'Animate': show and not susp, 'AllowCues': allow}


def space(st, snap):
    # MAIN235 WFFlightSpace::FSnapshot: Valid of the flight space, Frozen = Suspended or save failure or read-only
    return {'Valid': st.get('spaceValid', True), 'Frozen': snap['Suspended'] or st.get('block') in ('save_failed', 'read_only')}


def expand(fx):
    # fixture segments -> per-frame (space, snapshot, dt, level). A segment may emit a cue at its first frame: Sequence + 1 and the cue
    # stays in the snapshot for CUE_LIFE_FRAMES frames (same Sequence), as the runtime does. 'load' starts a new Epoch with Sequence 0.
    frames, epoch, seq = [], 1, 0
    for sg in fx['segments']:
        st = dict(sg['state']); n = sg['frames']; p0, p1 = sg.get('p', (st.get('p', 0.0),) * 2)
        if sg.get('load'):
            epoch += 1; seq = 0
        cue = sg.get('emit', 'None')
        if cue != 'None' or sg.get('bumpSequence'):
            seq += 1
        for i in range(n):
            st['p'] = p0 + (p1 - p0) * (i / max(n - 1, 1))
            c = cue if i < CUE_LIFE_FRAMES else 'None'
            if sg.get('bumpSequence') and cue == 'None':
                c = 'None'                       # edge whose cue the runtime already cleared before this consumer polled
            sn = snapshot(st, epoch, seq, c)
            if sg.get('adversarialCue') and i == 0:
                sn['Cue'] = sg['adversarialCue']; sn['Sequence'] = seq = seq + 1   # not reachable from MAIN183; consumer must still be safe
            dts = sg.get('dts')
            frames.append({'space': space(st, sn), 'snap': sn, 'dt': dts[i] if dts else DT, 'level': st.get('level', 'standard'), 'adversarial': bool(sg.get('adversarialCue'))})
    return frames


class Consumer:
    # contract reference model (same order as the consumer the contract describes); 'mut' switches one deliberate fault on
    def __init__(self, mut=None):
        self.mut = mut; self.c_epoch = None; self.c_seq = 0; self.c_view = None     # FCursor
        self.epoch = None; self.view = None; self.clock = 0.0; self.cont = [0.0] * 4; self.shot = 'None'; self.age = 0.0; self.dur = 0.0; self.prev_phase = None

    def poll(self, s):
        if self.mut == 'cursorIgnoresSequence':
            return s['Cue'] if s['AllowCues'] else 'None'
        deliver = self.c_epoch == s['Epoch'] and self.c_view == s['View'] and self.c_seq != s['Sequence'] and s['AllowCues']
        self.c_epoch, self.c_seq, self.c_view = s['Epoch'], s['Sequence'], s['View']
        return s['Cue'] if deliver else 'None'

    def step(self, sp, s, dt, level):
        m = self.mut; changed = self.epoch != s['Epoch'] or self.view != s['View']
        cue = self.poll(s)                                     # always consumed, also while off or held: stale edges never backfill
        self.epoch, self.view = s['Epoch'], s['View']; prev_phase, self.prev_phase = self.prev_phase, s['Phase']
        if changed and m not in ('noRebaseline', 'cursorIgnoresSequence'):
            self.shot = 'None'; self.age = 0.0; self.clock = 0.0
        off = level == 'off' or not sp['Valid'] or not s['Valid'] or s['View'] == 'interior' or not s['HasTransit'] or s['BlockReason'] in ('save_failed', 'read_only')
        if m == 'unknownPhaseOff' and s['Phase'] not in QUANTUM:
            off = True                                         # P1 effects.json off list: "unknown Phase" also killed the one-shots
        if off:
            self.cont = [0.0] * 4
            if m != 'shotSurvivesSaveFailure':
                self.shot = 'None'
            return
        if sp['Frozen'] or s['Suspended']:
            if m == 'shotAdvancesWhilePaused' and self.shot != 'None':
                self.age += DT
                if self.age >= self.dur:
                    self.shot = 'None'
            return                                             # hold both layers, shot age included
        dt = min(max(dt, 0.0), 0.1) if isinstance(dt, (int, float)) and math.isfinite(dt) else 0.0
        if s['Animate'] or (m == 'shotDrivesClock' and self.shot != 'None'):
            self.clock += dt
        p = min(max(s['PhaseProgress'], 0.0), 1.0); ph = s['Phase']
        if s['ShowQuantum'] and ph in QUANTUM:
            self.cont = [p ** 1.5, smooth(0.1, 0.9, p), 0.35 * p, 0.0] if ph == 'charge' else [0.0, 0.0, 1.0, 1.0] if ph == 'cruise' else [0.0, 0.0, (1 - p) ** 2, 1 - p]
        else:
            self.cont = [0.0] * 4
        gate = s['Animate'] if m == 'shotGatedOnAnimate' else s['AllowCues']
        if not gate:
            if m != 'shotGatedOnAnimate':
                self.shot = 'None'
            return
        if self.shot != 'None':
            self.age += dt
            if self.age >= self.dur:
                self.shot = 'None'
        if m == 'interruptFromManual' and ph == 'manual' and prev_phase != 'manual' and self.shot == 'None':
            cue = 'Interrupted'
        if (not changed or m in ('noRebaseline', 'cursorIgnoresSequence')) and cue in SHOTS:
            self.shot = cue; self.age = 0.0; self.dur = SHOTS[cue][0]

    def out(self):
        return {'shot': self.shot, 'age': self.age, 'cont': list(self.cont), 'clock': self.clock}


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def run(fx, mut=None):
    c = Consumer(mut); tl = []
    for f in expand(fx):
        c.step(f['space'], f['snap'], f['dt'], f['level']); tl.append(c.out())
    return tl


def shots_of(tl):
    # shot records: start frame, frames whose age advanced (start included), frames held at the same age, end frame
    rec = []
    for i, o in enumerate(tl):
        pv = tl[i - 1] if i else {'shot': 'None', 'age': 0.0}
        if o['shot'] != 'None' and o['age'] == 0.0 and (pv['shot'] != o['shot'] or pv['age'] > 0.0):
            rec.append({'cue': o['shot'], 'start': i, 'live': 1, 'held': 0, 'end': None})
        elif o['shot'] != 'None' and rec and rec[-1]['end'] is None:
            if o['age'] > pv['age']:
                rec[-1]['live'] += 1
            else:
                rec[-1]['held'] += 1
        if rec and rec[-1]['end'] is None and (o['shot'] == 'None' or i == len(tl) - 1):
            rec[-1]['end'] = i if o['shot'] == 'None' else None
    return rec


def judge(fx, tl):
    # declarative expectations of one fixture against one timeline -> list of problems (empty = pass)
    ex = fx['expect']; pr = []; got = shots_of(tl)
    want = ex.get('shots', [])
    if [(g['cue'], g['start'], g['live'], g['held']) for g in got] != [(w['cue'], w['start'], w['live'], w.get('held', 0)) for w in want]:
        pr.append(['shots', [(g['cue'], g['start'], g['live'], g['held']) for g in got], [(w['cue'], w['start'], w['live'], w.get('held', 0)) for w in want]])
    for w, g in zip(want, got):
        if 'end' in w and g['end'] != w['end']:
            pr.append(['shot end', g['cue'], g['end'], w['end']])
    for a, b in ex.get('continuousZero', []):
        if any(any(v != 0.0 for v in tl[i]['cont']) for i in range(a, b)):
            pr.append(['continuous not zero', a, b])
    for a, b in ex.get('continuousOn', []):
        if any(not any(v > 0.0 for v in tl[i]['cont']) for i in range(a, b)):
            pr.append(['continuous off', a, b])
    for a, b in ex.get('clockHeld', []):
        if any(tl[i]['clock'] != tl[a - 1]['clock'] for i in range(a, b)):
            pr.append(['continuous clock moved', a, b])
    for a, b in ex.get('clockAdvances', []):
        if any(tl[i]['clock'] <= tl[i - 1]['clock'] for i in range(max(a, 1), b)):
            pr.append(['continuous clock not advancing', a, b])
    for a, b in ex.get('heldExact', []):
        if any(tl[i] != tl[a - 1] for i in range(a, b)):
            pr.append(['not held', a, b])
    if 'shotAgeStepMax' in ex:
        st = max([tl[i]['age'] - tl[i - 1]['age'] for i in range(1, len(tl)) if tl[i]['shot'] != 'None' and tl[i]['shot'] == tl[i - 1]['shot']] or [0.0])
        if st > ex['shotAgeStepMax'] + 1e-12:
            pr.append(['shot age step', st])
    if len(tl) != ex['frames']:
        pr.append(['frames', len(tl), ex['frames']])
    return pr


def frames_for(d):
    return math.ceil(d / DT - 1e-9)


C, X, M = {'phase': 'cruise'}, {'phase': 'exit'}, {'phase': 'manual', 'control': 'manual'}
A = {'phase': 'orbital_arrive', 'control': 'navigation'}
P = {'suspended': True, 'block': 'paused'}
FIXTURES = [
    {'id': 'F01-exitCompleted-orbitalArrive', 'kind': 'real MAIN183 combination', 'note': 'exit ends; ExitCompleted arrives with Phase orbital_arrive, ShowQuantum / Animate false, AllowCues true; the cue stays 0.25 s in the snapshot with one Sequence',
     'segments': [{'state': X, 'frames': 32, 'p': (0.9, 1.0)}, {'state': A, 'frames': 96, 'emit': 'ExitCompleted'}],
     'expect': {'frames': 128, 'shots': [{'cue': 'ExitCompleted', 'start': 32, 'live': frames_for(1.0), 'end': 32 + frames_for(1.0)}], 'continuousZero': [(32, 128)],
                'clockAdvances': [(0, 32)], 'clockHeld': [(32, 128)]}},
    {'id': 'F02-interrupted-manual', 'kind': 'real MAIN183 combination', 'note': 'pilot takeover from a running cruise: Phase manual, Control manual, Animate false, AllowCues true, Interrupted cue',
     'segments': [{'state': C, 'frames': 32}, {'state': M, 'frames': 64, 'emit': 'Interrupted'}],
     'expect': {'frames': 96, 'shots': [{'cue': 'Interrupted', 'start': 32, 'live': frames_for(0.5), 'end': 64}], 'continuousZero': [(32, 96)], 'clockHeld': [(32, 96)]}},
    {'id': 'F03-manual-without-cue', 'kind': 'real MAIN183 combination', 'note': 'manual without an event: blocked stop (no cue), an edge whose cue was already cleared (new Sequence, Cue None), then free manual flight without a transit',
     'segments': [{'state': C, 'frames': 16}, {'state': M, 'frames': 64}, {'state': M, 'frames': 32, 'bumpSequence': True}, {'state': dict(M, hasTransit=False), 'frames': 64}],
     'expect': {'frames': 176, 'shots': [], 'continuousZero': [(16, 176)]}},
    {'id': 'F04-pause-during-exit-shot', 'kind': 'real MAIN183 combination', 'note': 'ExitCompleted plays 16 frames, pause 128 frames (Suspended, AllowCues false), resume: the held shot plays its remainder once',
     'segments': [{'state': X, 'frames': 8, 'p': (0.95, 1.0)}, {'state': A, 'frames': 16, 'emit': 'ExitCompleted'}, {'state': dict(A, **P), 'frames': 128}, {'state': A, 'frames': 64}],
     'expect': {'frames': 216, 'shots': [{'cue': 'ExitCompleted', 'start': 8, 'live': frames_for(1.0), 'held': 128, 'end': 8 + 16 + 128 + frames_for(1.0) - 16}],
                'heldExact': [(24, 152)], 'clockHeld': [(8, 216)]}},
    {'id': 'F05-pause-during-charge', 'kind': 'real MAIN183 combination', 'note': 'continuous layer and its clock hold through a pause and continue after it; ChargeStarted draws nothing',
     'segments': [{'state': {'phase': 'orbital_depart'}, 'frames': 8}, {'state': {'phase': 'charge'}, 'frames': 32, 'p': (0.0, 0.4), 'emit': 'ChargeStarted'},
                  {'state': dict({'phase': 'charge', 'p': 0.4}, **P), 'frames': 64}, {'state': {'phase': 'charge'}, 'frames': 32, 'p': (0.4, 0.6)}],
     'expect': {'frames': 136, 'shots': [], 'heldExact': [(40, 104)], 'clockAdvances': [(9, 40), (105, 136)], 'continuousOn': [(9, 40), (104, 136)]}},
    {'id': 'F06-save-failure-during-shot', 'kind': 'real MAIN183 combination', 'note': 'Interrupted plays 8 frames, save failure clears both layers at once, C retry resumes cruise without any cue or replay',
     'segments': [{'state': C, 'frames': 16}, {'state': M, 'frames': 8, 'emit': 'Interrupted'}, {'state': dict(M, block='save_failed'), 'frames': 64}, {'state': C, 'frames': 64}],
     'expect': {'frames': 152, 'shots': [{'cue': 'Interrupted', 'start': 16, 'live': 8, 'end': 24}], 'continuousZero': [(16, 88)], 'continuousOn': [(88, 152)]}},
    {'id': 'F07-read-only-during-shot', 'kind': 'real MAIN183 combination', 'note': 'CruiseStarted plays, read-only session clears both layers',
     'segments': [{'state': {'phase': 'charge'}, 'frames': 8, 'p': (0.9, 1.0)}, {'state': C, 'frames': 16, 'emit': 'CruiseStarted'}, {'state': dict(C, block='read_only'), 'frames': 64}],
     'expect': {'frames': 88, 'shots': [{'cue': 'CruiseStarted', 'start': 8, 'live': 16, 'end': 24}], 'continuousZero': [(24, 88)]}},
    {'id': 'F08-load-new-epoch', 'kind': 'real MAIN183 combination + one adversarial frame', 'note': 'shot live, disk load (new Epoch, Sequence 0, paused), resume; then a new-Epoch frame that carries a cue (not reachable) must not play',
     'segments': [{'state': X, 'frames': 8, 'p': (0.95, 1.0)}, {'state': A, 'frames': 16, 'emit': 'ExitCompleted'}, {'state': dict(A, **P), 'frames': 32, 'load': True},
                  {'state': A, 'frames': 32}, {'state': A, 'frames': 32, 'load': True, 'adversarialCue': 'ExitCompleted'}],
     'expect': {'frames': 120, 'shots': [{'cue': 'ExitCompleted', 'start': 8, 'live': 16, 'end': 24}], 'continuousZero': [(8, 120)]}},
    {'id': 'F09-view-change', 'kind': 'real MAIN183 combination + one adversarial frame', 'note': 'Interrupted in the cockpit, switch to the external view whose first frame still carries a cue with a new Sequence (the runtime clears it; consumer must still not flash)',
     'segments': [{'state': C, 'frames': 8}, {'state': M, 'frames': 8, 'emit': 'Interrupted'}, {'state': dict(M, view='external'), 'frames': 64, 'adversarialCue': 'Interrupted'}],
     'expect': {'frames': 80, 'shots': [{'cue': 'Interrupted', 'start': 8, 'live': 8, 'end': 16}], 'continuousZero': [(8, 80)]}},
    {'id': 'F10-interior-walk', 'kind': 'real MAIN183 combination', 'note': 'CruiseStarted, walk into the cabin (all off), back to the seat: continuous returns silently, no replay',
     'segments': [{'state': {'phase': 'charge'}, 'frames': 8, 'p': (0.9, 1.0)}, {'state': C, 'frames': 16, 'emit': 'CruiseStarted'}, {'state': dict(C, view='interior'), 'frames': 64},
                  {'state': C, 'frames': 64}],
     'expect': {'frames': 152, 'shots': [{'cue': 'CruiseStarted', 'start': 8, 'live': 16, 'end': 24}], 'continuousZero': [(24, 88)], 'continuousOn': [(88, 152)]}},
    {'id': 'F11-level-off', 'kind': 'real MAIN183 combination', 'note': 'level off at the edge: nothing drawn; switching to standard later does not replay',
     'segments': [{'state': X, 'frames': 8, 'p': (0.95, 1.0)}, {'state': dict(A, level='off'), 'frames': 32, 'emit': 'ExitCompleted'}, {'state': A, 'frames': 64}],
     'expect': {'frames': 104, 'shots': [], 'continuousZero': [(8, 104)]}},
    {'id': 'F12-dt-robustness', 'kind': 'consumer robustness', 'note': 'non-finite, huge and negative frame times: the shot clock steps at most 0.1 s and never runs backwards',
     'segments': [{'state': C, 'frames': 4}, {'state': M, 'frames': 9, 'emit': 'Interrupted', 'dts': [DT, float('nan'), 5.0, -1.0, 0.1, 0.1, 0.1, 0.1, 0.1]}],
     'expect': {'frames': 13, 'shots': [{'cue': 'Interrupted', 'start': 4, 'live': 5, 'held': 2, 'end': 11}], 'shotAgeStepMax': 0.1}},
    {'id': 'F13-cruiseStarted-with-continuous', 'kind': 'real MAIN183 combination', 'note': 'CruiseStarted with Animate true: both clocks run side by side',
     'segments': [{'state': {'phase': 'charge'}, 'frames': 32, 'p': (0.9, 1.0)}, {'state': C, 'frames': 96, 'emit': 'CruiseStarted'}],
     'expect': {'frames': 128, 'shots': [{'cue': 'CruiseStarted', 'start': 32, 'live': frames_for(0.8), 'end': 32 + frames_for(0.8)}], 'clockAdvances': [(1, 128)], 'continuousOn': [(1, 128)]}},
    {'id': 'F14-interrupted-then-rejoin', 'kind': 'real MAIN183 combination', 'note': 'Interrupted, then C hands control back to navigation (cruise, Animate true, no cue): the shot finishes on its own clock',
     'segments': [{'state': C, 'frames': 16}, {'state': M, 'frames': 16, 'emit': 'Interrupted'}, {'state': C, 'frames': 64}],
     'expect': {'frames': 96, 'shots': [{'cue': 'Interrupted', 'start': 16, 'live': frames_for(0.5), 'end': 48}], 'continuousZero': [(16, 32)], 'clockHeld': [(16, 32)],
                'clockAdvances': [(32, 96)]}},
    {'id': 'F15-flight-space-invalid', 'kind': 'real MAIN235 gate', 'note': 'MAIN235 flight space Valid false at the edge: nothing drawn',
     'segments': [{'state': X, 'frames': 8, 'p': (0.95, 1.0)}, {'state': dict(A, spaceValid=False), 'frames': 32, 'emit': 'ExitCompleted'}],
     'expect': {'frames': 40, 'shots': [], 'continuousZero': [(8, 40)]}},
    {'id': 'F16-non-visual-cues', 'kind': 'real MAIN183 combination', 'note': 'ChargeStarted and ExitStarted edges have no one-shot',
     'segments': [{'state': {'phase': 'orbital_depart'}, 'frames': 8}, {'state': {'phase': 'charge'}, 'frames': 32, 'p': (0.2, 0.6), 'emit': 'ChargeStarted'},
                  {'state': X, 'frames': 32, 'p': (0.0, 0.5), 'emit': 'ExitStarted'}],
     'expect': {'frames': 72, 'shots': [], 'continuousOn': [(8, 72)]}},
]
MUTANTS = {
    'shotGatedOnAnimate': {'means': 'E237-01 fault: one-shots admitted and timed by Animate', 'mustFail': ['F01-exitCompleted-orbitalArrive', 'F02-interrupted-manual']},
    'unknownPhaseOff': {'means': 'P1 off list: a non-quantum Phase (orbital_arrive, manual) also kills one-shots', 'mustFail': ['F01-exitCompleted-orbitalArrive', 'F02-interrupted-manual']},
    'interruptFromManual': {'means': 'Interrupted inferred from Phase == manual without a cue', 'mustFail': ['F03-manual-without-cue']},
    'cursorIgnoresSequence': {'means': 'no FCursor dedupe / rebaseline: a cue held 0.25 s restarts the shot, stale cues replay', 'mustFail': ['F01-exitCompleted-orbitalArrive', 'F09-view-change']},
    'shotAdvancesWhilePaused': {'means': 'one-shot clock keeps running while Suspended', 'mustFail': ['F04-pause-during-exit-shot']},
    'shotSurvivesSaveFailure': {'means': 'save failure / read-only leave a live shot on screen', 'mustFail': ['F06-save-failure-during-shot', 'F07-read-only-during-shot']},
    'shotDrivesClock': {'means': 'a live shot advances the continuous clock (second timeline)', 'mustFail': ['F01-exitCompleted-orbitalArrive', 'F14-interrupted-then-rejoin']},
    'noRebaseline': {'means': 'load / view change keep the live shot and accept a stale cue', 'mustFail': ['F08-load-new-epoch', 'F09-view-change']},
}


def snapshot_problems(fx):
    # every non-adversarial frame must satisfy the MAIN183 identities (true combinations, not invented ones)
    pr = []
    for i, f in enumerate(expand(fx)):
        s = f['snap']
        if s['Animate'] != (s['ShowQuantum'] and not s['Suspended']):
            pr.append([i, 'Animate'])
        if s['ShowQuantum'] and (s['View'] == 'interior' or s['Phase'] not in QUANTUM or s['BlockReason'] in ('save_failed', 'read_only')):
            pr.append([i, 'ShowQuantum'])
        if s['AllowCues'] and (s['Suspended'] or s['View'] == 'interior' or not s['Valid'] or s['BlockReason'] in ('save_failed', 'read_only')):
            pr.append([i, 'AllowCues'])
        if s['Cue'] != 'None' and not s['AllowCues'] and not f['adversarial']:
            pr.append([i, 'Cue without AllowCues'])
    return pr
