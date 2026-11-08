# ART-AUDIO-01 (Claude, MAIN403 follow-up): run the event fixtures through a line-by-line port of the installed WFEncounterUI
# ValidEvent + FCursor::Baseline / Consume (WayfarerEncounterUI.cpp), then the cue choice (mapping, once per epoch, priority, one voice,
# no queue / replay). Cue lengths are read from the frozen candidate-p0 WAV headers after checking their SHA. Nothing is played.
# Usage: python au1_check.py <source dir> <work dir> <游戏 root>
import sys, os, json, hashlib, wave, math
SRC, WORK, G = sys.argv[1:4]
FX = json.load(open(os.path.join(SRC, 'au1_fixtures.json'), encoding='utf-8'))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
P0 = os.path.join(G, FX['cueSource'].replace('/', os.sep))
SUMS = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
assert sha(os.path.join(P0, 'SHA256SUMS.txt')).startswith('03cfb465'), 'candidate-p0 sums changed'
CUES = {}
for cid, c in FX['cues'].items():
    p = os.path.join(P0, c['file']); h = sha(p); assert h == SUMS[c['file']], c['file']
    with wave.open(p, 'rb') as w: secs = w.getnframes() / w.getframerate()
    CUES[cid] = dict(c, sha256=h, seconds=secs)
# ---------------------------------------------------------------- port of the installed rules
COMPONENTS, STATES = {'propulsion', 'sensor', 'power', 'cooling', 'weapon'}, {'normal', 'degraded', 'failed', 'isolated'}
def vec3(a, k): v = a.get(k); return isinstance(v, dict) and all(isinstance(v.get(x), (int, float)) for x in 'xyz')
def valid(e):   # ValidEvent
    a = e.get('args')
    if not e.get('epoch') or e.get('seq', 0) == 0 or not isinstance(e.get('t'), (int, float)) or not math.isfinite(e['t']) or e['t'] < 0 or a is None: return False
    k = e['kind']
    if k == 'component': return a.get('component') in COMPONENTS and a.get('state') in STATES
    if k == 'intent': return a.get('intent') in ('escape', 'defend', 'none')
    if k == 'ended': return a.get('outcome') in ('escaped', 'retreated', 'disabled', 'unconfirmed')
    if k == 'resumed': return bool(a.get('destination')) and a.get('actor') == 'player' and a.get('commandId') == 'travel'
    if k in ('targetFired', 'ownHit', 'targetDisabled'):
        return bool(a.get('sourceActorId')) and bool(a.get('effectId')) and vec3(a, 'positionCm') and (k != 'targetFired' or vec3(a, 'directionUE')) and (k != 'ownHit' or vec3(a, 'normalUE'))
    return k in ('contact', 'identified', 'threat', 'lost') and len(a) > 0
FXK = ('targetFired', 'ownHit', 'targetDisabled')
class Cursor:   # FCursor
    def __init__(s): s.ready, s.epoch, s.seq = False, '', 0
    def baseline(s, epoch, committed): s.epoch, s.seq, s.ready = epoch, committed, True
    def consume(s, view, epoch, committed, events):
        if not s.ready or s.epoch != epoch: s.baseline(epoch, committed); return [], 'baseline'
        if committed < s.seq: return [], 'stale-batch'
        prev = s.seq; s.seq = committed
        if not epoch or not view['allowEvents'] or view['epoch'] != epoch: return [], 'held'
        srt = sorted([e for e in events if e['epoch'] == epoch and prev < e['seq'] <= committed and valid(e)], key=lambda e: e['seq'])
        out, seen = [], prev
        for e in srt:
            if e['seq'] == seen: continue
            seen = e['seq']
            if not view['allowFX'] and e['kind'] in FXK: continue
            out.append(e); out = out[-64:] if len(out) > 64 else out
        return out, 'ok'
def cue_for(e):
    a = e['args']
    if e['kind'] == 'identified' and a.get('identity') in ('hostile', 'hostile_armed'): return 'threat_confirmed'
    if e['kind'] == 'targetFired': return 'incoming_attack'
    if e['kind'] == 'ended' and a.get('outcome') in ('escaped', 'retreated', 'disabled'): return 'threat_cleared'
    return None
ONCE = {'threat_confirmed', 'threat_cleared'}
# ---------------------------------------------------------------- run
REPORT, ALLOK = [], True
for case in FX['cases']:
    cur, voice, spent, rows = Cursor(), None, {}, []
    for st in case['steps']:
        t = st['t']
        if voice and t >= voice['end']: voice = None
        row = {'t': t, 'op': st['op']}
        if st['op'] == 'baseline': cur.baseline(st['epoch'], st['committed']); spent.setdefault(st['epoch'], set()); row['cursor'] = 'baseline'
        elif st['op'] == 'reload':
            cur, voice = Cursor(), None; snap = st['snapshot']; s0 = set()
            if snap.get('identity') in ('hostile', 'hostile_armed'): s0.add('threat_confirmed')
            if snap.get('ended'): s0.add('threat_cleared')
            spent = {'*reload*': s0}; row['cursor'] = 'new process (unready)'; row['spentFromSnapshot'] = sorted(s0)
        else:
            if '*reload*' in spent: spent.setdefault(st['epoch'], set()).update(spent.pop('*reload*'))
            ep = spent.setdefault(st['epoch'], set())
            out, how = cur.consume(st['view'], st['epoch'], st['committed'], st['events'])
            cands = []
            for e in out:
                c = cue_for(e)
                if c is None: continue
                if c in ONCE:
                    if c in ep: continue
                    ep.add(c)
                cands.append(c)
            start = interrupt = None; drop = []
            if cands:
                best = max(cands, key=lambda c: CUES[c]['priority'])
                drop = [c for c in cands if c != best]
                if voice and CUES[best]['priority'] <= CUES[voice['cue']]['priority']: drop.append(best)
                else:
                    if voice: interrupt = voice['cue']
                    start = best; voice = {'cue': best, 'end': t + CUES[best]['seconds']}
            row.update({'cursor': how, 'out': [e['seq'] for e in out], 'start': start, 'interrupt': interrupt, 'drop': sorted(drop)})
            ex = st.get('expect', {})
            ok = ex.get('start') == start and ex.get('interrupt') == interrupt and sorted(ex.get('drop', [])) == sorted(drop)
            row['expect'] = ex; row['ok'] = ok; ALLOK &= ok
        rows.append(row)
    REPORT.append({'id': case['id'], 'title': case['title'], 'ok': all(r.get('ok', True) for r in rows), 'steps': rows})
os.makedirs(WORK, exist_ok=True)
json.dump({'id': 'ART-AUDIO-01 event fixtures report', 'allPass': ALLOK, 'cues': CUES, 'cases': REPORT,
           'notes': ['line-by-line port of WFEncounterUI ValidEvent and FCursor::Baseline / Consume; the cue choice follows au1_fixtures.json voice / mapping',
                     'nothing was played; listening remains pending']}, open(os.path.join(WORK, 'fixtures-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in REPORT: print('AU1', c['id'], 'ok' if c['ok'] else 'FAIL', ' | '.join('%s:%s%s' % (r['t'], r.get('start') or '-', '' if r.get('ok', True) else '(!expect %s)' % r['expect']) for r in c['steps'] if r['op'] == 'consume'))
print('AU1 allPass', ALLOK, {k: round(v['seconds'], 3) for k, v in CUES.items()}); sys.exit(0 if ALLOK else 1)
