# ART-UI-04-P1 (Claude): single reference presentation model for the first self-defence encounter (MAIN241 contract).
# P1-fix (MAIN244 review): holds gate events and cues also after the end (presentation_held); foreign epochs are rejected; IF-35 cues need
# actor / effect / position / direction or normal; retry follows exit > engineer > flight (read-only none); no direction -> no arrow.
# P1-fix2 (MAIN246 E246-01): as MAIN242 Read / FCursor, nothing is presented unless the source is available, active is a boolean, an active
# encounter has a threat and an epoch, and the hold is an explicit 'none'; null is never read as false / none. Without a known current
# epoch (source unavailable or epoch null) events are not consumed and the event's own epoch is never adopted; the first known frame
# after that sets an explicit baseline (everything delivered so far is consumed silently), so recovery never replays.
# Input = installed fields (view, pause, modal, terminal, Tab, the installed save-failure contexts, alert, toast, flight, the independent
# WFUI231 cold-chain repair snapshot) + the planned encounter bindings of ART-UI-04-encounter-guidance-main241.json (IF-25..IF-35 and the
# two IF-32 additions), grouped by their binding prefix. A runtime value that is not given is None and stays unknown: never normal,
# clear, executable or 0 (E241-01). One hold (IF-32 holdReason) gates HUD, commands and world cues together (E241-02). History comes
# only from committed IF-31 events with typed payloads, deduplicated by epoch / sequence against a watermark (E241-03).
# The model reads nothing from the engine and invents no gameplay: no numbers, keys, outcomes or repairs.
import json, os, math, copy as _copy

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, 'enc_spec.json'), encoding='utf-8'))
COPYD = json.load(open(os.path.join(HERE, 'enc_copy.json'), encoding='utf-8'))
COPY = {r['id']: r['new'] for r in COPYD['rows']}
COPY.update({r['id']: r['text'] for r in COPYD['installed']})
COMPONENTS = ['propulsion', 'sensor', 'power', 'cooling', 'weapon']
CSTATES = ('normal', 'degraded', 'failed', 'isolated')
PILOT = ('external', 'seated')
THREATS = ('none', 'contact', 'hostile', 'threatening', 'retreating', 'disabled', 'lost', 'escaped')
IDENTITIES = ('unknown', 'neutral', 'hostile', 'hostile_armed', 'retreating', 'disabled')
OUTCOMES = ('escaped', 'retreated', 'disabled', 'unconfirmed')
HOLDS = ('none', 'pause', 'modal', 'terminal', 'save_failed', 'read_only', 'unknown')
RETRY = {'travel': ('page', 'page.route.btn_retry'), 'crew:retry': ('crew', 'enc.page.retry_crew'), 'quit': ('menu', 'enc.page.retry_menu')}
IDENTITY_ICON = {'unknown': 'tgt_unknown', 'neutral': 'tgt_neutral', 'hostile': 'tgt_hostile', 'hostile_armed': 'tgt_hostile_armed',
                 'retreating': 'tgt_retreating', 'disabled': 'tgt_disabled'}
IDENTITY_WORD = {'unknown': 'enc.identity.unknown', 'neutral': 'enc.identity.neutral', 'hostile': 'enc.identity.hostile', 'hostile_armed': 'enc.identity.hostile',
                 'retreating': 'enc.identity.hostile', 'disabled': 'enc.identity.hostile'}
THREAT = {'contact': ('accent_bar', 'accent.teal', 'enc.threat.contact'), 'hostile': ('T_GP009_ThreatHatch', 'state.warn', 'enc.threat.hostile'),
          'threatening': ('T_GP009_ThreatHatch', 'state.error', 'enc.threat.threatening'), 'retreating': ('accent_bar', 'text.secondary', 'enc.threat.retreating'),
          'disabled': ('accent_bar', 'text.secondary', 'enc.threat.disabled'), 'lost': ('T_GP009_LostDash', 'text.secondary', 'enc.threat.lost'),
          'escaped': ('accent_bar', 'state.ok', 'enc.threat.escaped')}
ESCAPE = {'available': ('route', 'accent.teal', 'enc.intent.available', 'empty'), 'inProgress': ('progress', 'accent.teal', 'enc.intent.escaping', 'fill'),
          'blocked': ('error', 'state.warn', 'enc.intent.blocked', 'hatch')}
CSTATE = {'degraded': 'enc.cstate.degraded', 'failed': 'enc.cstate.failed', 'isolated': 'enc.cstate.isolated', 'normal': 'enc.cstate.normal'}
OUTCOME = {'escaped': 'enc.outcome.escaped', 'retreated': 'enc.outcome.retreated', 'disabled': 'enc.outcome.disabled', 'unconfirmed': 'enc.outcome.unconfirmed'}
HOLD_ROW = {'save_failed': 'enc.card.hold_save_failed', 'read_only': 'enc.card.hold_read_only', 'unknown': 'enc.card.hold_unknown'}
NAME_MAX = 8
L = SPEC['layout']
INST = L['installed']


# ------------------------------------------------------------------ state construction (fixtures only; the runtime fills the same paths)
def merge(a, b):
    out = _copy.deepcopy(a)
    for k, v in b.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else _copy.deepcopy(v)
    return out


def derive_holds(s):
    """What the planned IF-32 gate reports for the installed gates of a fixture (the runtime is the authority; fixtures stay consistent)."""
    sv = s['save']
    if sv['readOnly']:                                                   # P1-fix: MAIN242 order read_only > save_failed > pause > modal > terminal
        r = 'read_only'
    elif sv['flight'] or sv['engineer'] or sv['exit']:
        r = 'save_failed'
    elif s['paused']:
        r = 'pause'
    elif s['modal']:
        r = 'modal'
    elif s['view'] == 'terminal':
        r = 'terminal'
    else:
        r = 'none'
    retry = RETRY_OF.get(failure_context(s))                             # P1-fix: MAIN242 Context priority exit > engineer > flight; read-only none
    return {'heldByPause': s['paused'] or r in ('pause', 'modal'), 'heldByTerminal': s['view'] == 'terminal', 'holdReason': r, 'retryCommandId': retry}


RETRY_OF = {'exit': 'quit', 'engineer': 'crew:retry', 'flight': 'travel'}


def retry_of(s):
    """The retry entry for the actual failure: the runtime's IF-32 retryCommandId when given, else the installed context (same priority)."""
    if failure_context(s) == 'read_only':
        return None
    r = s['enc']['holds'].get('retryCommandId') if s['enc']['available'] else None
    return r if r in RETRY else RETRY_OF.get(failure_context(s))


def state(sid, **over):
    st = next(x for x in SPEC['states'] if x['id'] == sid)
    s = merge(SPEC['base'], {k: v for k, v in st.items() if k in SPEC['base']})
    s['id'] = sid
    for k, v in over.items():
        s[k] = merge(s[k], v) if isinstance(v, dict) and isinstance(s.get(k), dict) else v
    return finish(s)


def finish(s):
    s['terminal'] = s['view'] == 'terminal'                              # the terminal is a view of its own (installed IsScreen(Panel))
    e = s['enc']
    if e['available'] and isinstance(e['snapshot']['active'], bool):     # P1-fix2: fixtures stand for runtime output, ended ones too
        h = derive_holds(s)
        for k, v in h.items():
            if e['holds'].get(k) is None:
                e['holds'][k] = v
    return s


def fmt(cid, **f):
    t = COPY[cid]
    for k, v in f.items():
        t = t.replace('{%s}' % k, str(v))
    return t


def short_name(n):
    """Display truncation only; the full value stays in the Tab title (layoutDecision.text)."""
    return None if n is None else n if len(n) <= NAME_MAX else n[:NAME_MAX - 1] + '…'


def finite01(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and 0.0 <= v <= 1.0


# ------------------------------------------------------------------ gates
def hud_on(s):
    return not s['paused'] and s['modal'] is None


def live(s):
    e = s['enc']
    return hud_on(s) and e['available'] is True and e['snapshot']['active'] is True


def known_threat(s):
    return s['enc']['snapshot']['threat'] in THREATS


def engaged(s):
    return s['enc']['snapshot']['threat'] in ('hostile', 'threatening', 'lost')


def hold(s):
    """IF-32 holdReason; unknown (None) counts as a hold - nothing is shown as executing without an explicit 'none'.
    P1-fix: as MAIN242 Read, an installed gate of the fixture context comes first, then the runtime value."""
    c = derive_holds(s)['holdReason']
    if c != 'none':
        return c
    if not known(s):                                                     # P1-fix2: MAIN242 Read: not Known -> 'unknown'
        return 'unknown'
    r = s['enc']['holds'].get('holdReason')
    return 'unknown' if r is None else r


def known(s):
    """P1-fix2: MAIN242 Read 'Known' - available, active a boolean, and an active encounter has a threat and a current epoch"""
    e = s['enc']; sn = e['snapshot']
    if e['available'] is not True or not isinstance(sn.get('active'), bool):
        return False
    return not sn['active'] or (sn.get('threat') is not None and isinstance(sn.get('epoch'), str) and sn['epoch'] != '')


def current_epoch(s):
    """P1-fix2: the known current batch, or None (unavailable source or null epoch) - never taken from an event"""
    e = s['enc']; ep = e['snapshot'].get('epoch')
    return ep if e['available'] is True and isinstance(ep, str) and ep else None


def failure_context(s):
    """P1-fix: same priority as MAIN242 WFEncounterUI::Context - read-only, then exit, engineer, flight."""
    sv = s['save']
    return 'read_only' if sv['readOnly'] else 'exit' if sv['exit'] else 'engineer' if sv['engineer'] else 'flight' if sv['flight'] else None


def presentation_held(s):
    """P1-fix: events and cues are consumed without presentation whenever a hold applies - also after the encounter ended (active = false).
    As MAIN242 Read: an installed gate (read-only, save failure, pause, modal, terminal) always holds; otherwise the runtime's holdReason
    decides, and without one an active encounter counts as held (unknown) while an ended one is free."""
    e = s['enc']
    if e['available'] is not True:                                       # P1-fix2: an unavailable source presents nothing
        return True
    if derive_holds(s)['holdReason'] != 'none':
        return True
    if not known(s):                                                     # P1-fix2: active / threat / epoch unknown
        return True
    return e['holds'].get('holdReason') != 'none'                        # P1-fix2: null hold is unknown, never 'none'


# ------------------------------------------------------------------ surfaces
def strip(s):
    if not live(s):
        return None
    sn = s['enc']['snapshot']
    if sn['threat'] is None:                                             # active, state unknown: say so, nothing else
        return {'phrase': 'enc.threat.unknown', 'icon': 'tgt_unknown', 'iconAlpha': 1.0, 'stripe': 'accent_bar', 'tint': 'text.secondary', 'name': None}
    if sn['threat'] == 'none':
        return None
    stripe, tint, phrase = THREAT[sn['threat']]
    icon = IDENTITY_ICON.get(sn['identity'], 'tgt_unknown')
    return {'phrase': phrase, 'icon': icon, 'iconAlpha': 0.5 if sn['threat'] == 'lost' else 1.0, 'stripe': stripe, 'tint': tint,
            'name': short_name(sn['targetName'])}


def target(s):
    """Frame / arrow in pilot views only. Needs a known threat, a known track and a finite projection; track=None never draws clear."""
    e = s['enc']; sn, tg = e['snapshot'], e['target']
    if not live(s) or s['view'] not in PILOT or s['terminal'] or sn['threat'] in (None, 'none', 'escaped') or sn['track'] not in ('clear', 'weak', 'lost'):
        return None
    if tg['screen'] not in ('on', 'off', 'behind'):
        return None
    c = tg['projectedCentre']
    if not (isinstance(c, dict) and all(isinstance(c.get(k), (int, float)) and math.isfinite(c[k]) for k in ('x', 'y'))):
        return None                                                      # lost without a last known point: no direction
    sensor = (e['components'] or {}).get('sensor')
    style = 'lost' if sn['track'] == 'lost' else 'weak' if sn['track'] == 'weak' or sensor in ('degraded', 'failed', 'isolated') else 'clear'
    dist = COPY['enc.tag.lost_distance'] if style == 'lost' else tg['distanceText']
    tag = {'icon': IDENTITY_ICON.get(sn['identity'], 'tgt_unknown'), 'distance': dist} if dist else None
    return {'kind': 'frame' if tg['screen'] == 'on' else 'arrow', 'style': style, 'tag': tag, 'centre': [c['x'], c['y']],
            'size': tg['projectedSize'], 'behind': tg['screen'] == 'behind' or tg['behind'] is True}


def comp_dock(s):
    """Shown while at least one component is KNOWN abnormal. Unknown components are empty slots, never the normal icon."""
    e = s['enc']; comps = e['components']
    after = hud_on(s) and e['available'] is True and e['result']['ended'] is True       # IF-33: remaining damage outlives the threat strip
    if not (live(s) or after) or s['terminal'] or not isinstance(comps, dict):
        return None
    states = {c: comps.get(c) if comps.get(c) in CSTATES else None for c in COMPONENTS}
    return states if any(v in ('degraded', 'failed', 'isolated') for v in states.values()) else None


def intent_dock(s):
    e = s['enc']
    if not live(s) or s['terminal'] or not engaged(s):
        return None
    intent, esc = e['response']['intent'], e['escape']['escapeState']
    prog = e['escape']['escapeProgress'] if finite01(e['escape']['escapeProgress']) else None
    if hold(s) != 'none':                                                # one hold: no executable hint, progress only as a still value
        if intent in ('escape', 'defend') or esc in ESCAPE:
            still = intent == 'escape' and esc == 'inProgress' and prog is not None
            return {'label': 'enc.intent.held', 'icon': 'pause', 'tint': 'state.warn', 'track': 'still' if still else None,
                    'progress': prog if still else None, 'executing': False}
        return None
    if intent == 'defend':
        return {'label': 'enc.intent.defending', 'icon': 'enc_intent_defend', 'tint': 'accent.teal', 'track': None, 'progress': None, 'executing': True}
    if intent == 'escape' and esc == 'inProgress':
        return {'label': 'enc.intent.escaping', 'icon': 'progress', 'tint': 'accent.teal', 'track': 'fill', 'progress': prog, 'executing': True}
    if esc in ('available', 'blocked'):
        icon, tint, label, track = ESCAPE[esc]
        return {'label': label, 'icon': icon, 'tint': tint, 'track': track, 'progress': None, 'executing': False}
    return None                                                          # escaped (strip says it), inProgress without an accepted escape, or unknown


def card_next(s):
    """HUD next line. ('installed', None) = the installed rule decides; None = nothing; otherwise (copy id, fields)."""
    e = s['enc']
    if not hud_on(s) or s['terminal']:
        return None                                                      # installed: the terminal suppresses the next step
    if live(s) and not known_threat(s):
        return None                                                      # E241-01: no ordinary advice while the encounter is unknown
    if not live(s) or hold(s) != 'none':
        return ('installed', None)                                       # installed safety line / installed cold-chain repair line
    if s['view'] == 'walking' and engaged(s) and e['response']['intent'] in (None, 'none'):
        return ('hud.next.sit', {})
    m = e['repair']
    if m and m.get('component') in COMPONENTS and m.get('action') and m.get('station') and (e['components'] or {}).get(m['component']) in ('degraded', 'failed', 'isolated'):
        return ('hud.next.repair', {'action': m['action'], 'station': m['station']})
    return ('installed', None)


def text_lines(text, width, pt):
    """Wrapped line count with the real font when loaded (ui_dl), otherwise an em estimate."""
    try:
        import ui_dl as D
        if D.FONT_FILES:
            n, cur = 1, ''
            for ch in text:
                if D.text_w(cur + ch, 'regular', pt * 4 / 3) > width and cur:
                    n += 1; cur = ch
                else:
                    cur += ch
            return n
    except Exception:
        pass
    w = sum(1.0 if ord(ch) > 0x2E80 else 0.55 for ch in text) * pt * 4 / 3
    return max(1, int(math.ceil(w / width)))


def line_h(pt):
    try:
        import ui_dl as D
        if D.FONT_FILES:
            a, d = D.font('regular', pt * 4 / 3 * 4).getmetrics()
            return (a + d) / 4.0
    except Exception:
        pass
    return pt * 4 / 3 * 1.3


def alert_h(text):
    return 10 + text_lines(text, L['measure']['alertTextWidth'], 17) * line_h(17) + 10


def toast_h(text):
    return 10 + text_lines(text, L['measure']['toastTextWidth'], 17) * line_h(17) + 10


def toast_w(text):
    """Installed toast sizes to its content up to MaxDesiredWidth 560 (+ border): icon 48 + text + 'J 日志' and padding."""
    if text_lines(text, L['measure']['toastTextWidth'], 17) > 1:
        return 600
    try:
        import ui_dl as D
        if D.FONT_FILES:
            return min(600, 48 + D.text_w(text, 'regular', 17 * 4 / 3) + 96)
    except Exception:
        pass
    return 600


def hud_visible(s):
    """IF-34: the threat strip is really drawn this frame (after the gates)."""
    return strip(s) is not None


def alert(s):
    if not hud_on(s) or not s['alert']:
        return None
    return {'text': s['alert'], 'y': 92 if hud_visible(s) else 32, 'h': alert_h(s['alert'])}


def toast(s, consumed=None):
    """Installed notice, or the encounter end notice from a NEW committed ended event (once)."""
    if not hud_on(s):
        return None
    consumed = consumed if consumed is not None else consume(s)
    txt = consumed['toasts'][-1] if consumed['toasts'] else s['toast']
    if not txt:
        return None
    return {'text': txt, 'seated': s['view'] == 'seated', 'h': toast_h(txt)}


def page(s):
    """Route page (pilot views): installed primary with the encounter gates, plus the 应对 group (click only, keys None)."""
    e = s['enc']
    if not hud_on(s) or s['terminal'] or s['view'] not in PILOT:
        return None
    ctx = failure_context(s)
    rt = retry_of(s) if live(s) else None                                # P1-fix: during an encounter one retry entry by context priority, never a default C
    if ctx == 'read_only':
        primary = ('page.route.btn_takeover', None, False)
    elif rt == 'travel' or (not live(s) and s['save']['flight']):
        primary = ('page.route.btn_retry', 'C', True)                    # installed retry of the actual flight failure context
    elif s['flight']['navRunning']:
        primary = ('page.route.btn_cruise', 'C', False)
    else:
        primary = ('page.route.btn_takeover', 'C', bool(s['flight']['canTravel']))
    reason = None
    if live(s) and not known_threat(s):                                 # E241-01: unknown encounter, no executable navigation
        primary = (primary[0], primary[1], False); reason = 'enc.page.reason_unknown'
    elif live(s) and rt in ('crew:retry', 'quit'):
        primary = (primary[0], primary[1], False); reason = RETRY[rt][1]
    elif not live(s) and e['available'] and e['result']['ended'] and ctx is None and s['flight']['mode'] != 'docked':
        nr = e['result']['navResume']
        if nr == 'resumed_by_player':
            primary = ('page.route.btn_cruise', 'C', False)
        elif nr != 'await_player':
            primary = ('page.route.btn_takeover', 'C', False)             # blocked or unknown: not executable
    group = None
    if live(s) and known_threat(s) and engaged(s) and hold(s) == 'none' and isinstance(e['response']['options'], dict):
        btns = []
        for k, cid in (('escape', 'enc.page.btn_escape'), ('defend', 'enc.page.btn_defend')):
            o = e['response']['options'].get(k) or {}
            av = o.get('available')
            if av is None:
                continue                                                 # available = null: option hidden
            st = 'active' if e['response']['intent'] == k else 'available' if av else 'unavailable'
            btns.append({'id': cid, 'state': st, 'key': None, 'command': 'encounter:' + k, 'reason': o.get('reasonText') if st == 'unavailable' else None})
        if btns:
            group = {'header': 'enc.page.header', 'buttons': btns}
    return {'primary': primary, 'group': group, 'reason': reason}


def tab(s):
    """Tab detail: the encounter card on top while active (and its result after the end); the independent installed cold-chain repair card
    (WFUI231) stays below whenever it exists - enc.repair = null does not remove it; the flight card is hidden while the encounter shows."""
    e = s['enc']; sn = e['snapshot']; rs = e['result']
    if not s['tab'] or not hud_on(s) or s['terminal']:
        return None
    cold = bool((s['coldChain'] or {}).get('card'))
    if not e['available'] or not (sn['active'] or rs['ended']):
        return {'rows': None, 'coldCard': cold}
    name = sn['targetName']
    rows = [('enc.card.title', {'targetName': name}) if name else ('enc.card.title_unnamed', {})]
    if sn['active'] and sn['identity'] in IDENTITIES:
        rows.append(('enc.card.identity', {'identity': COPY[IDENTITY_WORD[sn['identity']]]}))
    if sn['active'] and engaged(s):
        h = hold(s)
        if h in HOLD_ROW:
            rows.append((HOLD_ROW[h], {}))
        else:
            d = intent_dock(s)
            rows.append(('enc.card.intent', {'intent': COPY[d['label']] if d else COPY['enc.card.intent_none']}))
            for k in ('escape', 'defend'):
                o = (e['response']['options'] or {}).get(k) or {}
                if o.get('available') is False and o.get('reasonText'):
                    rows.append(('enc.card.reason', {'reasonText': o['reasonText']}))
            if e['response']['continuesWhenAway'] is True and e['response']['intent'] in ('escape', 'defend'):
                rows.append(('enc.card.away', {}))
    m = e['repair'] or {}
    for c in COMPONENTS:
        v = (e['components'] or {}).get(c)
        if v in ('degraded', 'failed', 'isolated'):
            f = {'component': COPY['enc.comp.' + c], 'cstate': COPY[CSTATE[v]]}
            ok = m.get('component') == c and m.get('station')
            rows.append(('enc.card.damage_at', dict(f, station=m['station'])) if ok else ('enc.card.damage', f))
    if rs['cargoImpactText']:
        rows.append(('enc.card.cargo', {'cargoImpact': rs['cargoImpactText']}))
    if rs['contractImpactText']:
        rows.append(('enc.card.contract', {'contractImpact': rs['contractImpactText']}))
    if rs['ended']:
        rows.append(('enc.card.outcome', {'outcome': COPY[OUTCOME[rs['outcome'] if rs['outcome'] in OUTCOMES else 'unconfirmed']]}))
    return {'rows': rows, 'coldCard': cold}


# ------------------------------------------------------------------ IF-31 / IF-35 event consumer (watermark per epoch)
PAYLOAD = {'contact': [], 'identified': ['identity'], 'threat': [], 'intent': ['intent', 'commandId', 'result'], 'component': ['component', 'state'],
           'lost': [], 'ended': ['outcome'], 'resumed': ['destination', 'actor', 'commandId']}


def _valid(ev):
    if not isinstance(ev, dict) or not isinstance(ev.get('id'), dict):
        return 'id'
    i = ev['id']
    if not isinstance(i.get('epoch'), str) or not i['epoch'] or not isinstance(i.get('sequence'), int) or isinstance(i.get('sequence'), bool) or i['sequence'] < 0:
        return 'id'
    k = ev.get('kind')
    if k not in PAYLOAD:
        return 'kind'
    a = ev.get('args')
    if not isinstance(a, dict) or any(a.get(f) in (None, '') for f in PAYLOAD[k]):
        return 'args'
    if k == 'component' and (a['component'] not in COMPONENTS or a['state'] not in CSTATES):
        return 'args'
    if k == 'identified' and a['identity'] not in IDENTITIES:
        return 'args'
    if k == 'intent' and (a['intent'] not in ('escape', 'defend') or a['result'] != 'accepted'):
        return 'args'
    if k == 'ended' and a['outcome'] not in OUTCOMES:
        return 'args'
    if k == 'resumed' and (a['actor'] != 'player' or a['commandId'] != 'travel'):
        return 'args'
    return None


def entry(ev):
    k, a = ev['kind'], ev['args']
    if k == 'contact':
        return fmt('enc.log.contact', targetName=a['targetName']) if a.get('targetName') else COPY['enc.log.contact_unnamed']
    if k == 'identified':
        return fmt('enc.log.identified', identity=COPY[IDENTITY_WORD[a['identity']]])
    if k == 'threat':
        return COPY['enc.log.threat']
    if k == 'intent':
        return fmt('enc.log.intent', command=COPY['enc.page.btn_escape' if a['intent'] == 'escape' else 'enc.page.btn_defend'])
    if k == 'component':
        return fmt('enc.log.component', component=COPY['enc.comp.' + a['component']], cstate=COPY[CSTATE[a['state']]])
    if k == 'lost':
        return COPY['enc.log.lost']
    if k == 'ended':
        return fmt('enc.log.ended', outcome=COPY[OUTCOME[a['outcome']]])
    return None                                                          # resumed: the installed takeover notice already logs it


FX_OF = {'targetFired': ['GP008 muzzle', 'GP008 tracer'], 'ownHit': ['GP008 metal_hit'], 'targetDisabled': ['GP008 fault_spark']}
FX_VECTOR = {'targetFired': 'directionUE', 'ownHit': 'normalUE', 'targetDisabled': None}   # IF-35 eventPayload: the vector each cue needs


def _vec3(v, nonzero=False):
    ok = isinstance(v, (list, tuple)) and len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)
    return ok and (not nonzero or math.sqrt(sum(x * x for x in v)) > 1e-6)


def _valid_fx(kind, ev):
    """P1-fix: IF-35 payload {eventId, sourceActorId, positionCm, directionUE? / normalUE?, effectId}; a cue needs all it uses."""
    if not isinstance(ev.get('sourceActorId'), str) or not ev['sourceActorId'] or not isinstance(ev.get('effectId'), str) or not ev['effectId']:
        return False
    if not _vec3(ev.get('positionCm')):
        return False
    need = FX_VECTOR[kind]
    return need is None or _vec3(ev.get(need), nonzero=True)


def consume(s, watermark=None):
    """Consume the IF-31 events and IF-35 fx events delivered with this state against a watermark {epoch: last sequence}.
    Duplicates and anything at or below the watermark (load / restore / view switch baseline) are skipped; malformed events are skipped
    with a diagnostic and never become history; fx are dropped while held; an ended event yields the end notice once."""
    wm = dict(watermark if watermark is not None else s.get('watermark') or {})
    out = {'journal': [], 'toasts': [], 'fx': [], 'diagnostics': [], 'watermark': None, 'cursorReady': True}
    held = presentation_held(s)                                          # P1-fix: also after the end (active = false)
    cur = current_epoch(s)
    fwm = dict(s.get('fxWatermark') or {})
    fx = s['enc'].get('fx') or {}
    FXK = ('targetFired', 'ownHit', 'targetDisabled')
    if cur is None:                                                      # P1-fix2: no known current batch: consume nothing, adopt no epoch
        why = 'unavailable' if s['enc']['available'] is not True else 'epoch-unknown'
        out['diagnostics'] += [[why, repr(ev.get('id') if isinstance(ev, dict) else ev)[:60]] for ev in s.get('events') or []]
        out['diagnostics'] += [['fx-unknown', k] for k in FXK for _ in fx.get(k) or []]
        out.update(watermark=wm, fxWatermark=fwm, cursorReady=False)
        return out
    if s.get('cursorReady', True) is False:                              # P1-fix2: first known frame after that: explicit baseline, no replay
        for ev in s.get('events') or []:
            if _valid(ev) == 'id':
                out['diagnostics'].append(['id', repr(ev)[:80]]); continue
            ep, sq = ev['id']['epoch'], ev['id']['sequence']
            if ep != cur:
                out['diagnostics'].append(['epoch', '%s/%d' % (ep, sq)]); continue
            wm[cur] = max(wm.get(cur, -1), sq); out['diagnostics'].append(['baseline', '%s/%d' % (ep, sq)])
        for kind in FXK:
            for ev in fx.get(kind) or []:
                i = ev.get('eventId') if isinstance(ev, dict) else None
                if isinstance(i, dict) and i.get('epoch') == cur and isinstance(i.get('sequence'), int) and not isinstance(i.get('sequence'), bool):
                    key = cur + '/' + kind; fwm[key] = max(fwm.get(key, -1), i['sequence']); out['diagnostics'].append(['fx-baseline', '%s/%d' % (key, i['sequence'])])
                else:
                    out['diagnostics'].append(['fx-id', kind])
        out.update(watermark=wm, fxWatermark=fwm, cursorReady=True)
        return out
    for ev in s.get('events') or []:
        bad = _valid(ev)
        if bad == 'id':
            out['diagnostics'].append(['id', repr(ev)[:80]]); continue
        ep, sq = ev['id']['epoch'], ev['id']['sequence']
        if cur and ep != cur:                                            # P1-fix: a foreign / past epoch never reaches this encounter
            out['diagnostics'].append(['epoch', '%s/%d' % (ep, sq)]); continue
        if sq <= wm.get(ep, -1):
            out['diagnostics'].append(['duplicate', '%s/%d' % (ep, sq)]); continue  # also a stale lower batch: never rewinds
        wm[ep] = sq
        if bad:
            out['diagnostics'].append([bad, '%s/%d' % (ep, sq)]); continue
        if held:                                                         # MAIN242 cursor: held events are consumed without presentation, no catch-up
            out['diagnostics'].append(['held', '%s/%d' % (ep, sq)]); continue
        t = entry(ev)
        if t:
            out['journal'].append(t)
        if ev['kind'] == 'ended':
            out['toasts'].append(fmt('enc.toast.ended', outcome=COPY[OUTCOME[ev['args']['outcome']]]))
    for kind in FXK:
        for ev in fx.get(kind) or []:
            i = ev.get('eventId') if isinstance(ev, dict) else None
            i = i if isinstance(i, dict) else {}
            if not isinstance(i.get('epoch'), str) or not isinstance(i.get('sequence'), int) or isinstance(i.get('sequence'), bool):
                out['diagnostics'].append(['fx-id', kind]); continue
            if cur and i['epoch'] != cur:
                out['diagnostics'].append(['fx-epoch', '%s/%s' % (i['epoch'], kind)]); continue
            key = i['epoch'] + '/' + kind
            if i['sequence'] <= fwm.get(key, -1):
                out['diagnostics'].append(['fx-duplicate', '%s/%d' % (key, i['sequence'])]); continue
            fwm[key] = i['sequence']
            if not _valid_fx(kind, ev):                                  # P1-fix: no actor / effect / position / direction or normal -> no cue
                out['diagnostics'].append(['fx-args', '%s/%d' % (key, i['sequence'])]); continue
            if held:
                out['diagnostics'].append(['fx-held', '%s/%d' % (key, i['sequence'])]); continue
            out['fx'] += FX_OF[kind]
    out['watermark'] = wm
    out['fxWatermark'] = fwm
    return out


def journal(s, consumed=None):
    consumed = consumed if consumed is not None else consume(s)
    return ' / '.join(consumed['journal']) or None


def world(s, consumed=None):
    """IF-35: persistent target model / thrust loop on the simulation clock (frozen while held) + cues only for NEW fx events."""
    e = s['enc']
    if not e['available'] or not e['snapshot']['active'] or e['snapshot']['threat'] in (None, 'none'):
        return []
    consumed = consumed if consumed is not None else consume(s)
    held = hold(s) != 'none'
    out = ['GP007-P2 目标模型（世界中，按跟踪）', 'GP008 thrust 循环（%s）' % ('随模拟时钟冻结' if held else '随模拟时钟')]
    return out + consumed['fx']


def report(s):
    rs = s['enc']['result']
    if s['flight']['mode'] == 'docked' and s['enc']['available'] and rs['ended']:
        rows = [fmt('enc.report.encounter', outcome=COPY[OUTCOME[rs['outcome'] if rs['outcome'] in OUTCOMES else 'unconfirmed']])]
        if rs['cargoImpactText']:
            rows.append(fmt('enc.card.cargo', cargoImpact=rs['cargoImpactText']))
        if rs['contractImpactText']:
            rows.append(fmt('enc.card.contract', contractImpact=rs['contractImpactText']))
        return rows
    return None


def suppressed(s):
    r = []
    if s['paused']:
        r.append('暂停：随现装 HUD 折叠')
    if s['modal']:
        r.append('模态：全部隐藏')
    if s['terminal']:
        r.append('终端：只留威胁条与警示')
    h = hold(s) if live(s) else None
    if h in ('save_failed', 'read_only', 'unknown'):
        r.append({'save_failed': '保存失败：应对暂缓，只留实际重试', 'read_only': '只读：应对暂缓，无重试', 'unknown': '暂缓原因未知：不显示执行中'}[h])
    if live(s) and not known_threat(s):
        r.append('状态未知：不给建议、不可航行')
    return r


def surfaces(s):
    c = consume(s)
    return {'strip': strip(s), 'target': target(s), 'compDock': comp_dock(s), 'intentDock': intent_dock(s), 'cardNext': card_next(s), 'alert': alert(s),
            'toast': toast(s, c), 'page': page(s), 'tab': tab(s), 'journal': journal(s, c), 'diagnostics': c['diagnostics'],
            'watermark': c['watermark'], 'report': report(s), 'world': world(s, c), 'keys': 'installed', 'instrument': 'installed',
            'hudVisible': hud_visible(s), 'hold': hold(s) if live(s) else None, 'suppressed': suppressed(s)}


# ------------------------------------------------------------------ layout (Slate units, 1920 x 1080; heights measured)
def layout(s, gp009=False):
    v = s['view']; R = {}
    st = strip(s)
    if st:
        R['threat_strip'] = [700, 32, 1220, 80]
    al = alert(s)
    if al:
        y = 32 if gp009 else al['y']
        R['alert'] = [680, y, 1240, y + (48 if gp009 else al['h'])]
    to = toast(s)
    if to:
        h = to['h']
        w = toast_w(to['text'])
        if to['seated']:
            if gp009:
                y = 32 if not al else 92
            elif al:
                y = R['alert'][3] + 12
            else:
                y = 92 if st else 32
            R['toast'] = [960 - w / 2, y, 960 + w / 2, y + h]
        else:
            R['toast'] = [960 - w / 2, 1080 - 100 - h, 960 + w / 2, 1080 - 100]
    cd, idk = comp_dock(s), intent_dock(s)
    if gp009 and live(s) and known_threat(s) and s['enc']['snapshot']['threat'] != 'none':
        cd, idk = True, True                                             # GP009 shownWhen: both docks for the whole encounter
    if cd or idk:
        if gp009:
            bottom = 1080 - L['gp009']['docksBottomOffset']
        elif v == 'seated':
            bottom = L['seat']['dashTopSlate'] - 12
        else:
            bottom = 1080 - L['proposal']['docks']['external']['bottomOffset']
        if cd:
            R['component_dock'] = [606, bottom - 56, 862, bottom]
        if idk:
            R['intent_dock'] = [874, bottom - 56, 1314, bottom]
    tg = target(s)
    if tg:
        if gp009:
            R['field'] = [496, 96, 1484, 852]
        else:
            tops = [r[3] for k, r in R.items() if k in ('threat_strip', 'alert', 'toast') and r[1] < 400]
            top = max(tops) + 16 if tops else 96
            left = 536 if s['tab'] else 416
            docks = [R[k] for k in ('component_dock', 'intent_dock') if k in R]
            bottom = (min(r[1] for r in docks) - 16) if docks else 852
            if v == 'seated':
                bottom = min(bottom, L['seat']['dashTopSlate'] - 12 - 56 - 16)
            R['field'] = [left, top, 1484, bottom]
        R.update(place_target(tg, R['field']))
    return R


def place_target(tg, field):
    """GP009 placement within the measured field: frame at the projection, tag below / above / dropped; frame that does not fit -> arrow."""
    fx0, fy0, fx1, fy1 = field
    cx, cy = tg['centre']
    sz = tg['size'] or {'x': 56, 'y': 56}
    size = min(360, max(56, max(sz.get('x', 56), sz.get('y', 56)) * 1.15))
    out = {}
    fits = tg['kind'] == 'frame' and not tg['behind'] and fx0 <= cx - size / 2 and cx + size / 2 <= fx1 and fy0 <= cy - size / 2 and cy + size / 2 <= fy1
    if fits:
        out['target_frame'] = [cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2]
        if tg['tag']:
            w = 120 if len(tg['tag']['distance']) <= 6 else 150
            for y0 in (cy + size / 2 + 6, cy - size / 2 - 6 - 32):
                r = [cx - w / 2, y0, cx + w / 2, y0 + 32]
                if fx0 <= r[0] and r[2] <= fx1 and fy0 <= r[1] and r[3] <= fy1:
                    out['target_tag'] = r; break
        return out
    tx0, ty0, tx1, ty1 = fx0 + 28, fy0 + 28, fx1 - 28, fy1 - 28
    mx, my = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    dx, dy = cx - mx, cy - my
    if tg['behind']:
        dx, dy = -dx, -dy
    n = math.hypot(dx, dy)
    if not math.isfinite(n) or n < 1e-6 or tx1 <= tx0 or ty1 <= ty0:   # P1-fix: no determinable direction -> no arrow, no invented direction
        return {'directionUnknown': True}
    dx, dy = dx / n, dy / n
    ts = [t for t in ((tx1 - mx) / dx if dx > 1e-9 else None, (tx0 - mx) / dx if dx < -1e-9 else None,
                      (ty1 - my) / dy if dy > 1e-9 else None, (ty0 - my) / dy if dy < -1e-9 else None) if t is not None and t >= 0]
    if not ts:
        return {'directionUnknown': True}
    t = min(ts); px, py = mx + dx * t, my + dy * t
    out['offscreen_arrow'] = [px - 24, py - 24, px + 24, py + 24]
    if tg['tag']:
        w = 104 if len(tg['tag']['distance']) <= 6 else 130
        side = abs(px - tx0) < 1 or abs(px - tx1) < 1
        x = (px - 24 - 8 - w if px > mx else px + 24 + 8) if side else px - w / 2
        y = py - 14 if side else (py + 24 + 6 if py < my else py - 24 - 6 - 28)
        x = min(max(x, fx0), fx1 - w); y = min(max(y, fy0), fy1 - 28)
        r = [x, y, x + w, y + 28]
        a = out['offscreen_arrow']
        if not (r[0] < a[2] and a[0] < r[2] and r[1] < a[3] and a[1] < r[3]):
            out['distance_pill'] = r
    out['arrowAngle'] = math.degrees(math.atan2(dy, dx))
    return out


def protected(s):
    v = s['view']; P = {}
    if not hud_on(s):
        return P
    P['card'] = INST['card']['rect']
    if s['tab'] and not s['terminal']:
        P['detail'] = INST['detail']['rect']
    if v in PILOT and not s['terminal']:
        P['page'] = INST['page']['rect']
    if v == 'seated':
        P['keys'] = INST['keysSeated']['rect']
        P['instrument_band'] = [383, L['seat']['instrumentTopSlate'], 1537, 1080]
        P['dashboard'] = [330, L['seat']['dashTopSlate'], 1590, L['seat']['instrumentTopSlate']]
    else:
        P['keys'] = INST['keysBottom']['rect']
    if s['terminal']:
        P['terminal_hint'] = INST['terminalHint']['rect']
        P['terminal_device'] = INST['terminalDevice']['rect']
    if v == 'walking':
        P['walking_hint'] = INST['walkingHint']['rect']
        P['crosshair'] = INST['crosshair']['rect']
    return P


# ------------------------------------------------------------------ rules (E9 layout is checked on rectangles by the checker)
BANNED = COPYD['banned']
CUE = ('muzzle', 'tracer', 'metal_hit', 'fault_spark')


def texts_of(o):
    out = []
    if o['strip']:
        out.append(COPY[o['strip']['phrase']])
    if o['intentDock']:
        out.append(COPY[o['intentDock']['label']])
    if o['toast']:
        out.append(o['toast']['text'])
    if o['tab'] and o['tab']['rows']:
        out += [fmt(c, **f) for c, f in o['tab']['rows']]
    if o['page'] and o['page']['group']:
        out += [COPY[b['id']] for b in o['page']['group']['buttons']] + [b['reason'] for b in o['page']['group']['buttons'] if b['reason']]
    if o['journal']:
        out.append(o['journal'])
    return out


def rule_problems(states, model=None):
    model = model or surfaces
    P = []
    for s in states:
        o = model(s); e = s['enc']; sid = s.get('id', '?'); h = hold(s) if live(s) else None
        sn = e['snapshot']; rs = e['result']
        # E1 one owner per item and view
        if o['strip'] and o['strip']['phrase'] == 'enc.threat.escaped' and o['intentDock']:
            P.append(('E1', sid, 'escaped said twice'))
        if o['target'] and o['target']['tag'] and 'name' in o['target']['tag']:
            P.append(('E1', sid, 'target name in the tag'))
        if o['toast'] and o['strip'] and o['toast']['text'] == COPY[o['strip']['phrase']]:
            P.append(('E1', sid, 'toast repeats the strip'))
        # E2 short HUD lines without numbers of their own; display names truncated
        for t in ([COPY[o['strip']['phrase']]] if o['strip'] else []) + ([COPY[o['intentDock']['label']]] if o['intentDock'] else []):
            if len(t) > 4 or any(ch.isdigit() for ch in t):
                P.append(('E2', sid, t))
        if o['strip'] and o['strip']['name'] and len(o['strip']['name']) > NAME_MAX:
            P.append(('E2', sid, 'long name not truncated'))
        # E3 commands: route page only, click only, no key
        if o['page'] and o['page']['group'] and any(b['key'] for b in o['page']['group']['buttons']):
            P.append(('E3', sid, 'key on an intent button'))
        # E4 = E241-01 unknown stays unknown
        if o['compDock'] and any(o['compDock'][c] == 'normal' and (e['components'] or {}).get(c) not in CSTATES for c in COMPONENTS):
            P.append(('E4', sid, 'unknown component shown as normal'))
        if o['target'] and sn['track'] not in ('clear', 'weak', 'lost'):
            P.append(('E4', sid, 'target drawn without a known track'))
        if o['target'] and o['target']['style'] == 'clear' and sn['track'] != 'clear':
            P.append(('E4', sid, 'clear frame without track = clear'))
        if o['target'] and o['target']['tag'] and e['target']['distanceText'] is None and o['target']['style'] != 'lost':
            P.append(('E4', sid, 'distance without a runtime value'))
        if o['intentDock'] and o['intentDock']['progress'] is not None and not finite01(e['escape']['escapeProgress']):
            P.append(('E4', sid, 'progress without a valid runtime value'))
        if live(s) and sn['threat'] is None:
            if o['target'] or o['intentDock'] or (o['cardNext'] is not None) or (o['page'] and (o['page']['group'] or o['page']['primary'][2])):
                P.append(('E4', sid, 'advice / target / executable navigation while the encounter is unknown'))
        # E5 = E241-02 one hold for HUD, commands and world
        if not hud_on(s) and any(o[k] for k in ('strip', 'target', 'compDock', 'intentDock', 'alert', 'toast', 'page')):
            P.append(('E5', sid, 'encounter HUD visible while paused / modal'))
        if s['terminal'] and (o['target'] or o['compDock'] or o['intentDock'] or o['cardNext'] or o['page']):
            P.append(('E5', sid, 'terminal shows docks / target / advice / page'))
        if h not in (None, 'none'):
            if o['intentDock'] and (o['intentDock']['executing'] or o['intentDock']['label'] in ('enc.intent.escaping', 'enc.intent.defending', 'enc.intent.available')):
                P.append(('E5', sid, 'executing / executable caption under hold %s' % h))
            if o['page'] and o['page']['group']:
                P.append(('E5', sid, 'intent commands under hold'))
            if any(c in w for w in o['world'] for c in CUE):
                P.append(('E5', sid, 'new fire / hit cue under hold'))
        if o['page'] and o['page']['primary'][0] == 'page.route.btn_retry' and (retry_of(s) != 'travel' if live(s) else not s['save']['flight']):
            P.append(('E5', sid, 'C retry offered for another failure context'))
        if live(s) and failure_context(s) and failure_context(s) != 'read_only' and s['enc']['holds'].get('retryCommandId') not in (None, RETRY_OF[failure_context(s)]):
            P.append(('E5', sid, 'retry does not follow exit > engineer > flight'))
        if live(s) and not any((e.get('fx') or {}).get(k) for k in ('targetFired', 'ownHit', 'targetDisabled')) and any(c in w for w in o['world'] for c in CUE):
            P.append(('E5', sid, 'fire / hit cue without a new event'))
        # E6 away from the seat after an accepted order: no seat advice
        if s['view'] == 'walking' and e['response']['intent'] in ('escape', 'defend') and o['cardNext'] and o['cardNext'][0] == 'hud.next.sit':
            P.append(('E6', sid, 'seat advice although the order runs'))
        # E7 no claims the runtime did not make
        if o['strip'] and o['strip']['phrase'] == 'enc.threat.escaped' and sn['threat'] != 'escaped':
            P.append(('E7', sid, 'escaped without the runtime'))
        if o['tab'] and o['tab']['rows'] and any(c == 'enc.card.away' for c, _ in o['tab']['rows']) and (e['response']['continuesWhenAway'] is not True or h != 'none'):
            P.append(('E7', sid, 'away row without the flag or under hold'))
        if o['cardNext'] and o['cardNext'][0] in ('hud.next.repair', 'hud.next.crew_working') and not (e['repair'] or {}).get('station'):
            P.append(('E7', sid, 'repair advice without a mapping'))
        # E8 recovery is the player's installed C; no automatic resume
        if e['available'] and rs['ended'] and o['page'] and not s['flight']['navRunning'] and failure_context(s) is None and s['flight']['mode'] != 'docked' \
                and o['page']['primary'][0] != 'page.route.btn_takeover':
            P.append(('E8', sid, 'recovery is not the installed takeover'))
        if rs['navResume'] == 'await_player' and s['flight']['navRunning']:
            P.append(('E8', sid, 'navigation running before the player took over'))
        # E9 the independent cold-chain card is never displaced
        if o['tab'] and s['coldChain'] and s['coldChain'].get('card') and not o['tab']['coldCard']:
            P.append(('E9', sid, 'cold-chain card dropped'))
        # E10 banned words
        for t in texts_of(o):
            for b in BANNED:
                if b in t:
                    P.append(('E10', sid, b))
    return P


def from_p0(p):
    """Adapter for P0-shaped inputs (Codex's MAIN241 counterexamples): the same facts in the MAIN241 binding layout. Nothing is inferred
    that P0 did not state: missing components stay missing; a component event without eventArgs becomes an event with empty args."""
    pe = p['enc']
    s = merge(SPEC['base'], {'view': p['view'], 'tab': p['tab'], 'paused': p['paused'], 'modal': p['modal'], 'alert': p.get('alert'), 'toast': p.get('toast'),
                             'save': {'flight': bool(p.get('saveFailed'))},
                             'flight': dict(p['flight'], canTravel=not p['flight']['navRunning'])})
    tgt = {'screen': pe.get('screen'), 'distanceText': pe.get('distanceText')}
    if pe.get('screen'):
        tgt.update(projectedCentre={'x': 960, 'y': 420}, projectedSize={'x': 130, 'y': 60}, behind=False)
    s['enc'] = merge(s['enc'], {'snapshot': {k: pe.get(k) for k in ('active', 'threat', 'identity', 'targetName', 'track')}, 'target': tgt,
                                'response': {'intent': pe.get('intent'), 'options': pe.get('options'), 'continuesWhenAway': pe.get('continuesWhenAway')},
                                'escape': {'escapeState': pe.get('escapeState'), 'escapeProgress': pe.get('escapeProgress')},
                                'components': pe.get('components'), 'repair': None,
                                'result': {'ended': bool(pe.get('ended')), 'outcome': pe.get('outcome'),
                                           'navResume': ('resumed_by_player' if pe.get('resumed') else 'await_player') if pe.get('ended') else None,
                                           'cargoImpactText': pe.get('cargoImpactText')}})
    k = pe.get('event')
    if k:
        args = pe.get('eventArgs') if k == 'component' else {'identified': {'identity': pe.get('identity')}, 'intent': {'intent': pe.get('intent'), 'commandId': 'encounter:%s' % pe.get('intent'), 'result': 'accepted'},
                                                             'contact': {'targetName': pe.get('targetName')}, 'ended': {'outcome': pe.get('outcome')}}.get(k, {})
        s['events'] = [{'id': {'epoch': 'E1', 'sequence': 0}, 'kind': k, 'args': args or {}, 'time': 0.0}]
    s['id'] = p.get('id', 'p0')
    return finish(s)


def run_sequence(seq):
    """Feed an IF-31 / IF-35 event sequence frame by frame, carrying the watermarks like the runtime consumer would."""
    base = merge(SPEC['base'], {'enc': {'snapshot': {'active': True, 'epoch': 'E1', 'threat': 'threatening', 'identity': 'hostile_armed', 'targetName': '截击艇', 'track': 'clear'},
                                        'escape': {'escapeState': 'inProgress', 'escapeProgress': 0.4}, 'response': {'intent': 'escape'}}})
    wm, fwm, ready = {}, {}, True
    out = {'journal': [], 'toasts': [], 'fx': [], 'diagnostics': []}
    for f in seq['frames']:
        s = _copy.deepcopy(base)
        if 'view' in f:
            s['view'] = f['view']
        if 'epoch' in f:
            s['enc']['snapshot']['epoch'] = f['epoch']                   # the snapshot's current encounter (None: unknown)
        if f.get('ended'):                                               # P1-fix: an ended encounter (active = false) still obeys the hold
            s['enc']['snapshot'].update(active=False, threat='none')
            s['enc']['result'].update(ended=True, outcome='escaped', navResume='await_player')
        if 'available' in f:
            s['enc']['available'] = f['available']                       # P1-fix2: unavailable source
        if f.get('activeUnknown'):
            s['enc']['snapshot']['active'] = None                        # P1-fix2: active not a boolean
        if 'components' in f:
            s['enc']['components'] = f['components']
        if 'reload' in f:
            wm = dict(f['reload'])                                      # load / restore: baseline from the committed checkpoint
        s['enc']['fx']['targetFired'] = f.get('fx', [])
        s['events'] = f.get('events', [])
        s['watermark'], s['fxWatermark'], s['cursorReady'] = wm, fwm, ready
        s = finish(s)
        s['enc']['holds']['holdReason'] = f.get('hold', 'none')         # P1-fix2: after finish, so an explicit null stays unknown
        c = consume(s)
        wm, fwm, ready = c['watermark'], c['fxWatermark'], c['cursorReady']
        out['watermark'], out['fxWatermark'] = dict(wm), dict(fwm)          # P1-fix2: final cursor, to show it never rewinds
        for k in ('journal', 'toasts', 'fx'):
            out[k] += c[k]
        out['diagnostics'] += [d[0] for d in c['diagnostics']]
    return out


def enumerate_states():
    """Installed gates x encounter fields (including None and partial snapshots) the rules run over."""
    import itertools
    out = []
    escprog = [(None, None), ('available', None), ('blocked', None), ('inProgress', None), ('inProgress', 0.4), ('inProgress', float('nan'))]
    combos = list(itertools.product(['external', 'seated', 'walking', 'terminal'], [None, 'flight', 'engineer', 'exit', 'readOnly'],
                                    [None, 'none', 'contact', 'hostile', 'threatening', 'lost', 'escaped'], [None, 'clear', 'lost'], [None, 'none', 'escape', 'defend'],
                                    escprog, [None, {'propulsion': 'degraded'}, {'cooling': 'failed', 'propulsion': 'normal'}]))
    combos += [(v, sc, 'none', None, None, (None, None), c, True) for v in ('external', 'seated', 'walking') for sc in (None, 'flight', 'readOnly')
               for c in (None, {'propulsion': 'isolated'})]
    for n, cb in enumerate(combos):
        view, savectx, th, track, intent, (esc, prog), comps = cb[:7]
        ended = len(cb) > 7
        paused, modal = n % 11 == 0, ('report' if n % 13 == 0 and n % 11 else None)
        tabo, cold = n % 3 == 0, n % 5 == 0
        sv = {'flight': savectx == 'flight', 'engineer': savectx == 'engineer', 'exit': savectx == 'exit', 'readOnly': savectx == 'readOnly'}
        s = merge(SPEC['base'], {'view': view, 'paused': paused, 'modal': modal, 'tab': tabo, 'save': sv, 'alert': '保存失败 · 航行已暂停' if savectx else None,
                                 'coldChain': {'card': True, 'next': '轮机员负责 · 诊断'} if cold else None,
                                 'enc': {'available': True,
                                         'snapshot': {'active': not ended, 'epoch': 'E1', 'threat': th, 'identity': 'hostile' if th else None, 'targetName': '截击艇' if th else None, 'track': track},
                                         'target': {'screen': 'on', 'projectedCentre': {'x': 1000, 'y': 300}, 'projectedSize': {'x': 120, 'y': 60}, 'behind': False, 'distanceText': '1.1 km'},
                                         'response': {'intent': intent, 'options': {'escape': {'available': esc != 'blocked', 'reasonText': None}, 'defend': {'available': True}} if th else None,
                                                      'continuesWhenAway': True if intent in ('escape', 'defend') else None},
                                         'escape': {'escapeState': esc, 'escapeProgress': prog}, 'components': comps,
                                         'result': {'ended': ended, 'outcome': 'unconfirmed' if ended else None, 'navResume': 'await_player' if ended else None},
                                         'fx': {'targetFired': [], 'ownHit': [], 'targetDisabled': []}}})
        if ended:
            s['flight'] = {'mode': 'manual_idle', 'destination': '远望站', 'navRunning': False, 'canTravel': True}
        s['id'] = 'enum'
        out.append(finish(s))
    return out
