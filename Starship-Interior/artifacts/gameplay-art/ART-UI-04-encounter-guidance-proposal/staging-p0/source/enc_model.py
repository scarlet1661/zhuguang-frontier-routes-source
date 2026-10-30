# ART-UI-04-P0 (Claude): reference presentation model for the first self-defence encounter.
# Input: one state = installed fields (view, pause, terminal, Tab, save failure, alert, toast, flight) + the encounter fields this plan
# requests (IF-25..IF-35); a missing runtime field is None. Output: what every surface shows. The build draws the boards and writes the
# tables from it; the checker runs the rules E1..E10 over an enumeration of states and four broken variants of it.
# Nothing here invents gameplay: no numbers, no new keys, no outcome the runtime did not give.
import json, os, copy as _copy

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, 'enc_spec.json'), encoding='utf-8'))
COPYD = json.load(open(os.path.join(HERE, 'enc_copy.json'), encoding='utf-8'))
COPY = {r['id']: r['new'] for r in COPYD['rows']}
COPY.update({r['id']: r['text'] for r in COPYD['installed']})
COMPONENTS = ['propulsion', 'sensor', 'power', 'cooling', 'weapon']
PILOT = ('external', 'seated')
IDENTITY_ICON = {'unknown': 'tgt_unknown', 'neutral': 'tgt_neutral', 'hostile': 'tgt_hostile', 'hostile_armed': 'tgt_hostile_armed',
                 'retreating': 'tgt_retreating', 'disabled': 'tgt_disabled'}
IDENTITY_WORD = {'unknown': 'enc.identity.unknown', 'neutral': 'enc.identity.neutral', 'hostile': 'enc.identity.hostile', 'hostile_armed': 'enc.identity.hostile',
                 'retreating': 'enc.identity.hostile', 'disabled': 'enc.identity.hostile'}
# GP009 states.threat (frozen spec) -> stripe brush, tint token, phrase id
THREAT = {'contact': ('accent_bar', 'accent.teal', 'enc.threat.contact'), 'hostile': ('T_GP009_ThreatHatch', 'state.warn', 'enc.threat.hostile'),
          'threatening': ('T_GP009_ThreatHatch', 'state.error', 'enc.threat.threatening'), 'retreating': ('accent_bar', 'text.secondary', 'enc.threat.retreating'),
          'disabled': ('accent_bar', 'text.secondary', 'enc.threat.disabled'), 'lost': ('T_GP009_LostDash', 'text.secondary', 'enc.threat.lost'),
          'escaped': ('accent_bar', 'state.ok', 'enc.threat.escaped')}
ESCAPE = {'available': ('route', 'accent.teal', 'enc.intent.available', 'empty'), 'inProgress': ('progress', 'accent.teal', 'enc.intent.escaping', 'fill'),
          'blocked': ('error', 'state.warn', 'enc.intent.blocked', 'hatch')}
CSTATE = {'degraded': 'enc.cstate.degraded', 'failed': 'enc.cstate.failed', 'isolated': 'enc.cstate.isolated', 'normal': 'enc.cstate.normal'}
OUTCOME = {'escaped': 'enc.outcome.escaped', 'retreated': 'enc.outcome.retreated', 'disabled': 'enc.outcome.disabled', 'unconfirmed': 'enc.outcome.unconfirmed'}
L = SPEC['layout']
INST = L['installed']


def merge(a, b):
    out = _copy.deepcopy(a)
    for k, v in b.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else _copy.deepcopy(v)
    return out


def state(sid, **over):
    st = next(x for x in SPEC['states'] if x['id'] == sid)
    s = merge(SPEC['base'], {k: v for k, v in st.items() if k in SPEC['base']})
    s['id'] = sid
    for k, v in over.items():
        s[k] = merge(s[k], v) if isinstance(v, dict) and isinstance(s.get(k), dict) else v
    s['terminal'] = s['view'] == 'terminal'                             # the terminal is a view of its own (installed IsScreen(Panel))
    return s


def fmt(cid, **f):
    t = COPY[cid]
    for k, v in f.items():
        t = t.replace('{%s}' % k, str(v))
    return t


# ------------------------------------------------------------------ gates
def hud_on(s):
    """Installed rule: the whole HUD collapses while paused; modals (map / report) cover it."""
    return not s['paused'] and s['modal'] is None


def live(s):
    e = s['enc']
    return hud_on(s) and e['active'] is True


def engaged(s):
    return s['enc']['threat'] in ('hostile', 'threatening', 'lost')


# ------------------------------------------------------------------ surfaces
def strip(s):
    """GP009 threat strip: owner of threat state, identity and the target name (E1)."""
    if not live(s):
        return None
    e = s['enc']
    if e['threat'] is None:                                              # active but no state: say so, nothing else (E4 / E5)
        return {'phrase': 'enc.threat.unknown', 'icon': 'tgt_unknown', 'iconAlpha': 1.0, 'stripe': 'accent_bar', 'tint': 'text.secondary', 'name': None}
    if e['threat'] == 'none':
        return None
    stripe, tint, phrase = THREAT[e['threat']]
    icon = IDENTITY_ICON.get(e['identity'] or 'unknown', 'tgt_unknown')
    return {'phrase': phrase, 'icon': icon, 'iconAlpha': 0.5 if e['threat'] == 'lost' else 1.0, 'stripe': stripe, 'tint': tint, 'name': e['targetName']}


def target(s):
    """GP009 frame / arrow, pilot views only. The tag carries the identity icon and the distance; the name stays in the strip."""
    e = s['enc']
    if not live(s) or s['view'] not in PILOT or s['terminal'] or e['threat'] in (None, 'none', 'escaped') or e['screen'] is None:
        return None
    comps = e['components'] or {}
    style = 'lost' if e['track'] == 'lost' else 'weak' if e['track'] == 'weak' or comps.get('sensor') not in (None, 'normal') else 'clear'
    dist = COPY['enc.tag.lost_distance'] if style == 'lost' else e['distanceText']
    tag = {'icon': IDENTITY_ICON.get(e['identity'] or 'unknown', 'tgt_unknown'), 'distance': dist} if dist else None
    return {'kind': 'frame' if e['screen'] == 'on' else 'arrow', 'style': style, 'tag': tag, 'frozen': style == 'lost'}


def comp_dock(s):
    e = s['enc']
    if not live(s) or s['terminal'] or e['components'] is None or e['threat'] is None:
        return None
    states = {c: e['components'].get(c, 'normal') for c in COMPONENTS}
    return states if any(v != 'normal' for v in states.values()) else None


def intent_dock(s):
    e = s['enc']
    if not live(s) or s['terminal'] or not engaged(s):
        return None
    if e['intent'] == 'defend':
        return {'label': 'enc.intent.defending', 'icon': None, 'tint': 'accent.teal', 'track': None, 'progress': None}
    if e['escapeState'] in ESCAPE:
        icon, tint, label, track = ESCAPE[e['escapeState']]
        prog = e['escapeProgress'] if track == 'fill' else None
        return {'label': label, 'icon': icon, 'tint': tint, 'track': track, 'progress': prog}
    return None                                                          # escaped (strip says it) or nothing from the runtime


def card_next(s):
    """HUD next line. ('installed', None) = the installed rule decides; otherwise (copy id, fields)."""
    e = s['enc']
    if not hud_on(s) or s['terminal']:
        return None                                                      # installed: the terminal suppresses the next step
    if s['saveFailed'] or not e['active'] or e['threat'] is None:
        return ('installed', None)
    if s['view'] == 'walking' and engaged(s) and e['intent'] in (None, 'none'):
        return ('hud.next.sit', {})
    for c in COMPONENTS:
        m = (e['repair'] or {}).get(c)
        if m and (e['components'] or {}).get(c, 'normal') != 'normal':
            if m.get('crewWorking'):
                return ('hud.next.crew_working', {'action': m['action']})
            return ('hud.next.repair', {'action': m['action'], 'station': m['station']})
    return ('installed', None)


def alert(s):
    """Installed alert (repair / cold chain / save) keeps its text; it moves below the threat strip (IF-34)."""
    if not hud_on(s) or not s['alert']:
        return None
    return {'text': s['alert'], 'y': 92 if strip(s) else 32}


def toast(s):
    e = s['enc']
    if not hud_on(s):
        return None
    if e['event'] == 'ended' and e['outcome']:
        txt = fmt('enc.toast.ended', outcome=COPY[OUTCOME[e['outcome']]])
    elif s['toast']:
        txt = s['toast']
    else:
        return None
    return {'text': txt, 'seated': s['view'] == 'seated'}


def page(s):
    """Route page (pilot views): the installed buttons plus the proposed 应对 group. Keys of the group stay None (IF-27)."""
    e = s['enc']
    if not hud_on(s) or s['terminal'] or s['view'] not in PILOT:
        return None
    if s['saveFailed']:
        return {'primary': ('page.route.btn_retry', 'C', True), 'group': None}
    nav = s['flight']['navRunning']
    primary = ('page.route.btn_cruise', None, False) if nav else ('page.route.btn_takeover', 'C', True)
    group = None
    if live(s) and engaged(s) and e['options'] is not None:
        btns = []
        for k, cid in (('escape', 'enc.page.btn_escape'), ('defend', 'enc.page.btn_defend')):
            o = e['options'].get(k) or {}
            st = 'active' if e['intent'] == k else 'available' if o.get('available') else 'unavailable' if o.get('available') is False else 'hidden'
            btns.append({'id': cid, 'state': st, 'key': None, 'reason': o.get('reasonText') if st == 'unavailable' else None})
        group = {'header': 'enc.page.header', 'buttons': [b for b in btns if b['state'] != 'hidden']}
    return {'primary': primary, 'group': group}


def tab(s):
    """Tab detail: the encounter card heads it while the encounter is active (and shows the outcome after it ends); the installed repair
    card follows when a damaged component is mapped to it; the flight card is hidden meanwhile."""
    e = s['enc']
    if not s['tab'] or not hud_on(s) or s['terminal']:
        return None
    if not e['active'] and not (e['ended'] and e['outcome']):
        return {'rows': None, 'repairCard': False}
    rows = [('enc.card.title', {'targetName': e['targetName']}) if e['targetName'] else ('enc.card.title_unnamed', {})]
    if e['active'] and e['identity']:
        rows.append(('enc.card.identity', {'identity': COPY[IDENTITY_WORD[e['identity']]]}))
    if e['active'] and engaged(s):
        d = intent_dock(s)
        rows.append(('enc.card.intent', {'intent': COPY[d['label']] if d else COPY['enc.card.intent_none']}))
        for k in ('escape', 'defend'):
            o = (e['options'] or {}).get(k) or {}
            if o.get('available') is False and o.get('reasonText'):
                rows.append(('enc.card.reason', {'reasonText': o['reasonText']}))
        if e['continuesWhenAway'] is True and e['intent'] in ('escape', 'defend'):
            rows.append(('enc.card.away', {}))
    for c in COMPONENTS:
        v = (e['components'] or {}).get(c)
        if v and v != 'normal':
            m = (e['repair'] or {}).get(c)
            f = {'component': COPY['enc.comp.' + c], 'cstate': COPY[CSTATE[v]]}
            rows.append(('enc.card.damage_at', dict(f, station=m['station'])) if m else ('enc.card.damage', f))
    if e['cargoImpactText']:
        rows.append(('enc.card.cargo', {'cargoImpact': e['cargoImpactText']}))
    if e['ended'] and e['outcome']:
        rows.append(('enc.card.outcome', {'outcome': COPY[OUTCOME[e['outcome']]]}))
    mapped = any((e['repair'] or {}).get(c) and (e['components'] or {}).get(c, 'normal') != 'normal' for c in COMPONENTS)
    return {'rows': rows, 'repairCard': mapped}


def journal(s):
    """The entry appended when this state was entered (IF-31); the installed history adds the time."""
    e = s['enc']; ev = e['event']
    if ev == 'contact':
        return fmt('enc.log.contact', targetName=e['targetName']) if e['targetName'] else COPY['enc.log.contact_unnamed']
    if ev == 'identified':
        return fmt('enc.log.identified', identity=COPY[IDENTITY_WORD[e['identity']]])
    if ev == 'threat':
        return COPY['enc.log.threat']
    if ev == 'intent':
        return fmt('enc.log.intent', command=COPY['enc.page.btn_escape' if e['intent'] == 'escape' else 'enc.page.btn_defend'])
    if ev == 'component':
        c, v = next((c, v) for c, v in (e['components'] or {}).items() if v)
        return fmt('enc.log.component', component=COPY['enc.comp.' + c], cstate=COPY[CSTATE[v]])
    if ev == 'lost':
        return COPY['enc.log.lost']
    if ev == 'ended':
        out = [fmt('enc.log.ended', outcome=COPY[OUTCOME[e['outcome']]])]
        if e['resumed']:
            out.append(fmt('enc.log.resumed', destination=s['flight']['destination']))
        return ' / '.join(out)
    return None


def report(s):
    e = s['enc']
    if s['flight']['mode'] == 'docked' and e['ended'] and e['outcome']:
        rows = [fmt('enc.report.encounter', outcome=COPY[OUTCOME[e['outcome']]])]
        if e['cargoImpactText']:
            rows.append(fmt('enc.card.cargo', cargoImpact=e['cargoImpactText']))
        return rows
    return None


def world(s):
    """Suggested GP007 / GP008 presentation (IF-35); nothing is enabled by this plan."""
    e = s['enc']
    if not e['active'] or e['threat'] in (None, 'none'):
        return []
    out = ['GP007-P2 SM_GP007_* LOD0-2（目标模型）', 'GP008 thrust（目标推进尾焰）']
    if e['threat'] == 'threatening':
        out += ['GP008 muzzle + tracer（IF-35 targetFired）']
    if e['event'] == 'component':
        out += ['GP008 metal_hit（IF-35 ownHit，本船外壳）']
    if e['threat'] == 'disabled':
        out += ['GP008 fault_spark（IF-35 targetDisabled，目标）']
    return out


def keys(s):
    return 'installed'                                                   # no key is added (IF-27 binding null)


def suppressed(s):
    r = []
    if s['paused']:
        r.append('暂停：随现装 HUD 折叠')
    if s['modal']:
        r.append('模态：全部隐藏')
    if s['terminal']:
        r.append('终端：只留威胁条与警示')
    if s['saveFailed']:
        r.append('保存失败：应对组让位')
    if s['enc']['active'] and s['enc']['threat'] is None:
        r.append('状态未知：不给建议')
    return r


# ------------------------------------------------------------------ layout (Slate units, 1920 x 1080)
def text_rows_toast(txt):
    return 2 if len(txt) > 16 else 1                                     # installed toast wraps after about 16 Han characters at 17 pt


def layout(s, gp009=False):
    """Rectangles of every visible element for a state. gp009=True places the GP009 elements at their frozen positions (negative test)."""
    v = s['view']; R = {}
    st = strip(s)
    if st:
        w = 520
        R['threat_strip'] = [960 - w / 2, 32, 960 + w / 2, 80]
    al = alert(s)
    if al:
        y = 32 if gp009 else al['y']
        R['alert'] = [960 - 280, y, 960 + 280, y + 48]
    to = toast(s)
    if to:
        h = 48 if text_rows_toast(to['text']) == 1 else 72
        if to['seated']:
            y = 32 if gp009 else (32 if not st else 92) if not al else (92 if gp009 or not st else 152)
            R['toast'] = [960 - 300, y, 960 + 300, y + h]
        else:
            R['toast'] = [960 - 300, 1080 - 100 - (74 if h == 72 else 48), 960 + 300, 1080 - 100]
    cd, idk = comp_dock(s), intent_dock(s)
    if gp009 and live(s) and s['enc']['threat'] not in (None, 'none'):   # GP009 shownWhen: both docks for the whole encounter, terminal included
        cd, idk = True, True
    if cd or idk:
        if gp009:
            bottom = 1080 - L['gp009']['docksBottomOffset']
        elif v == 'seated':
            bottom = L['seat']['dashTopSlate'] - 12
        else:
            bottom = 1080 - L['proposal']['docks']['external']['bottomOffset']
        if cd:
            R['component_dock'] = [960 - 354, bottom - 56, 960 - 354 + 256, bottom]
        if idk:
            R['intent_dock'] = [960 - 86, bottom - 56, 960 - 86 + 440, bottom]
    tg = target(s)
    if tg:
        if gp009:
            R['field'] = [496, 96, 1920 - 436, 1080 - 228]
        else:
            top = max(r[3] for k, r in R.items() if k in ('threat_strip', 'alert', 'toast') and r[1] < 300) + 16 if any(k in R for k in ('threat_strip',)) else 96
            left = 536 if s['tab'] else 416
            docks = [R[k] for k in ('component_dock', 'intent_dock') if k in R]
            bottom = (min(r[1] for r in docks) - 16) if docks else 1080 - 228
            if v == 'seated':
                bottom = min(bottom, L['seat']['dashTopSlate'] - 12 - 56 - 16)
            R['field'] = [left, top, 1484, bottom]
    return R


def protected(s):
    """Installed elements that stay where they are (Slate rects) for the state's view."""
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


def surfaces(s):
    return {'strip': strip(s), 'target': target(s), 'compDock': comp_dock(s), 'intentDock': intent_dock(s), 'cardNext': card_next(s), 'alert': alert(s),
            'toast': toast(s), 'page': page(s), 'tab': tab(s), 'journal': journal(s), 'report': report(s), 'world': world(s), 'keys': keys(s),
            'instrument': 'installed', 'suppressed': suppressed(s)}


# ------------------------------------------------------------------ rules E1..E8, E10 (E9 layout is checked on rectangles by the checker)
BANNED = COPYD['banned']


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
        o = model(s); e = s['enc']; sid = s.get('id', '?')
        # E1 one owner per item and view
        if o['strip'] and o['strip']['phrase'] == 'enc.threat.escaped' and o['intentDock']:
            P.append(('E1', sid, 'escaped said twice (strip and intent dock)'))
        if o['target'] and o['target']['tag'] and 'name' in o['target']['tag']:
            P.append(('E1', sid, 'target name repeated in the tag'))
        if o['toast'] and o['strip'] and o['toast']['text'] == COPY[o['strip']['phrase']]:
            P.append(('E1', sid, 'toast repeats the strip'))
        # E2 HUD lines are short and carry no numbers of their own
        for t in ([COPY[o['strip']['phrase']]] if o['strip'] else []) + ([COPY[o['intentDock']['label']]] if o['intentDock'] else []):
            if len(t) > 4 or any(ch.isdigit() for ch in t):
                P.append(('E2', sid, t))
        # E3 commands live on the route page only and carry no invented key
        if o['intentDock'] and o['intentDock'].get('key'):
            P.append(('E3', sid, 'key on the HUD dock'))
        if o['page'] and o['page']['group'] and any(b['key'] for b in o['page']['group']['buttons']):
            P.append(('E3', sid, 'key on an intent button'))
        # E4 unknown values are hidden, never shown as a number or a demo value
        if o['target'] and o['target']['tag'] and e['distanceText'] is None and o['target']['style'] != 'lost':
            P.append(('E4', sid, 'distance shown without a runtime value'))
        if o['intentDock'] and o['intentDock']['progress'] is not None and e['escapeProgress'] is None:
            P.append(('E4', sid, 'progress without a runtime value'))
        if e['active'] and e['threat'] is None and (o['target'] or o['intentDock'] or o['compDock'] or (o['cardNext'] and o['cardNext'][0] != 'installed')):
            P.append(('E4', sid, 'advice or target while the state is unknown'))
        if e['components'] is None and o['compDock']:
            P.append(('E4', sid, 'component dock without runtime states'))
        # E5 suppression
        if not hud_on(s) and any(o[k] for k in ('strip', 'target', 'compDock', 'intentDock', 'alert', 'toast', 'page')):
            P.append(('E5', sid, 'encounter HUD visible while paused / modal'))
        if s['terminal'] and (o['target'] or o['compDock'] or o['intentDock'] or o['cardNext'] or o['page']):
            P.append(('E5', sid, 'terminal view shows docks / target / advice / page'))
        if s['saveFailed'] and ((o['page'] and o['page']['group']) or (o['cardNext'] and o['cardNext'][0] != 'installed')):
            P.append(('E5', sid, 'encounter advice over a save failure'))
        # E6 the captain away from the seat is not pushed back once an order runs
        if s['view'] == 'walking' and e['intent'] in ('escape', 'defend') and o['cardNext'] and o['cardNext'][0] == 'hud.next.sit':
            P.append(('E6', sid, 'seat advice although the order runs'))
        # E7 no claims the runtime did not make
        if o['strip'] and o['strip']['phrase'] == 'enc.threat.escaped' and e['threat'] != 'escaped' and e['escapeState'] != 'escaped':
            P.append(('E7', sid, 'escaped without the runtime saying so'))
        if o['toast'] and '遭遇结束' in o['toast']['text'] and not (e['ended'] and e['outcome']):
            P.append(('E7', sid, 'ended toast without an outcome'))
        if o['tab'] and o['tab']['rows'] and any(c == 'enc.card.away' for c, _ in o['tab']['rows']) and e['continuesWhenAway'] is not True:
            P.append(('E7', sid, 'away row without the runtime flag'))
        # E8 recovery uses the installed takeover
        if e['ended'] and o['page'] and not s['flight']['navRunning'] and o['page']['primary'][0] != 'page.route.btn_takeover' and not s['saveFailed']:
            P.append(('E8', sid, 'recovery is not the installed takeover'))
        # E10 banned words
        for t in texts_of(o):
            for b in BANNED:
                if b in t:
                    P.append(('E10', sid, b))
    return P


def enumerate_states():
    """Combinations of the installed gates and the encounter fields (including None) the rules run over."""
    import itertools
    out = []
    threats = [None, 'none', 'contact', 'hostile', 'threatening', 'retreating', 'disabled', 'lost', 'escaped']
    for view, paused, modal, terminal, save, tabo, th, intent, esc, dist, comps, ended in itertools.product(
            ['external', 'seated', 'walking', 'terminal'], [False, True], [None, 'report'], [False, True], [False, True], [False, True], threats,
            [None, 'none', 'escape', 'defend'], [None, 'available', 'inProgress', 'blocked', 'escaped'], [None, '1.1 km'], [None, {'propulsion': 'degraded'}], [False, True]):
        if terminal != (view == 'terminal') or (modal and paused):
            continue
        if ended and th not in ('none',):
            continue
        prog = 0.4 if esc == 'inProgress' else None
        s = merge(SPEC['base'], {'view': view, 'paused': paused, 'modal': modal, 'terminal': terminal, 'saveFailed': save, 'tab': tabo,
                                 'alert': '保存失败 · 航行已暂停' if save else None,
                                 'enc': {'active': not ended, 'threat': th, 'identity': 'hostile' if th else None, 'targetName': '截击艇' if th else None,
                                         'track': 'lost' if th == 'lost' else 'clear', 'screen': 'on', 'distanceText': dist, 'intent': intent,
                                         'options': {'escape': {'available': esc != 'blocked', 'reasonText': None}, 'defend': {'available': True}} if th else None,
                                         'escapeState': esc, 'escapeProgress': prog, 'components': comps, 'continuesWhenAway': True if intent in ('escape', 'defend') else None,
                                         'ended': ended, 'outcome': 'unconfirmed' if ended else None, 'event': 'ended' if ended else None}})
        if ended:
            s['flight'] = {'mode': 'manual_idle', 'destination': '远望站', 'navRunning': False}
        s['id'] = 'enum'
        out.append(s)
    return out
