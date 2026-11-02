# ART-UI-02-P2 (Claude): reference presentation model for the repair and engineer interface (contract
# Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-02-repair-crew-main228.json, IF-15..IF-20). Design and fixture aid only:
# the runtime keeps Session.Allowed, the Gameplay access gates and EngineerCommandAllowed as the only authority.
# Input: one state made of existing fields, grouped as in the contract (session, voyage, engineer, pawn telemetry, gameplay).
# Output: the IF snapshots (plan, actions, engineer, next cue / alert, card) and what each surface shows.
# Mirrors (read only): FWayfarerSession::Allowed / Act, WFCold::Allowed / Active / Broken / Advance targets, WFEngineer::Action /
# Station / Duration / Advance waits / PlayerTakeover, FWayfarerGameplay::EngineerCommandAllowed / RemoteServices / Act access /
# TickEngineer gate, WFUI226::Device, WFView::Actions order. Nothing here is a new rule of play.
import math

STATION_HUD = {'engineering': '系统诊断台', 'pump': '冷却泵组', 'equipment': '备件柜', 'cargo': '装卸与冷藏', 'crew': '船员管理'}
STATION_TITLE = {'engineering': '系统诊断台', 'pump': '冷却泵组 C-02', 'equipment': '备件柜', 'cargo': '装卸与冷藏'}
ACTION = {'diagnose': '诊断', 'isolate': '隔离回路', 'spare': '领取泵芯', 'replace': '更换泵芯', 'retest': '复测', 'restart_fan': '复位风机',
          'cold_bypass': '临时旁路', 'defer_cooling': '暂缓维修', 'backup': '开启应急保冷'}
TAKEOVER = ('diagnose', 'restart_fan', 'isolate', 'replace', 'retest', 'cold_bypass', 'defer_cooling')    # WFEngineer::PlayerTakeover
ORDER = ['backup', 'diagnose', 'isolate', 'replace', 'retest', 'restart_fan', 'cold_bypass', 'defer_cooling', 'spare']   # WFView::Actions
STATION_ACTIONS = {'engineering': ['diagnose', 'isolate', 'retest', 'restart_fan', 'cold_bypass', 'defer_cooling'],
                   'pump': ['replace'], 'equipment': ['spare'], 'cargo': ['backup']}          # FWayfarerGameplay::StationAction (repair subset)
WAITS = ('permission', 'budget', 'funds', 'materials', 'blocked')
WAIT_REASON = {'permission': 'permission', 'budget': 'material_budget', 'funds': 'funds', 'materials': 'missing_part', 'blocked': 'blocked'}
WAIT_STATUS = {'permission': 'wait_auth', 'budget': 'limit', 'funds': 'no_cash', 'materials': 'no_part', 'blocked': 'blocked'}
PUMP_BUDGET = 120
WAGE = 80
FORBIDDEN = ['kPa', '流量', '压力', '功率', '电压', '储能', '转速', '剩余距离', '预计到达']          # readings the game does not simulate
COMMANDS = ['hire', 'assist', 'standby', 'parts', 'no_parts', 'retry', 'dismiss']


def duration(a):
    """WFEngineer Duration(); null for no action (IF-16 durationSeconds)."""
    return None if not a else 4.0 if a == 'replace' else 1.0 if a == 'spare' else 2.0


def base(**kw):
    s = {# session (State)
         'stage': 'available', 'dock': '', 'credits': 640, 'legacy': False, 'fault_step': 0, 'spare': False, 'spare_issued': False,
         'has_cargo': True, 'read_only': False, 'aboard': True, 'quality': 100.0,
         # voyage
         'event': 'pump', 'step': 0, 'resolved': False, 'response': None, 'temperature': 5.3, 'backup_on': False, 'backup_left': 90.0,
         'warm_rate': 0.18,                                              # WFCold::WarmRate(insulation level 0)
         # engineer (State.engineer and its job)
         'employed': False, 'assist': False, 'parts': False, 'budget': 0, 'spent': 0, 'escrow': None, 'held': False, 'phase': 'idle',
         'job_action': '', 'progress': 0.0,
         # pawn telemetry (FAttendance as sampled in this session); None = the usual case for the phase
         'att_known': None, 'at_station': None, 'att_station': None, 'route_blocked': False,
         # gameplay (memory only)
         'panel': '', 'seated': False, 'external': False, 'blocked': None, 'cargo_busy': False,
         'engineer_save_failed': False, 'exit_save_failed': False, 'flight_save_failed': False,
         'failure_context': None,                                        # IF-16 failureContext: locked at the failure {actor, actionId, kind}
         # view
         'tab': False, 'view': 'walking'}
    s.update(kw)
    if s['legacy']:
        s['has_cargo'] = False                                           # WFCold::HasCargo is false for legacy voyages
    if s['escrow'] is None:
        s['escrow'] = WAGE if s['employed'] and not s['dock'] else 0     # WFEngineer::Valid: in flight escrow == Wage
    s['seated'] = s['seated'] or s['view'] == 'seated'
    s['external'] = s['external'] or s['view'] == 'external'
    if s['phase'] in ('travelling', 'working') + WAITS and not s['job_action']:
        s['job_action'] = canonical(s) or ''                             # Advance sets job.action before any wait
    if s['employed'] and s['att_known'] is None:
        s['att_known'] = True
    if s['att_known'] and s['at_station'] is None:
        s['at_station'] = s['phase'] == 'working'
    if s['at_station'] and s['att_station'] is None:
        s['att_station'] = station_of(s['job_action'] or canonical(s))
    return s


# ------------------------------------------------------------------ domain predicates (read only mirrors)
def docked(s):
    return bool(s['dock'])


def broken(s):
    """WFCold::Broken: modern voyages only."""
    return not s['legacy'] and s['event'] != 'none' and not s['resolved']


def legacy_fault(s):
    return s['legacy'] and s['stage'] == 'fault'


def fault_active(s):
    return broken(s) or legacy_fault(s)


def journey(s):
    return s['stage'] in ('available', 'rendezvous')


def active(s):
    """WFCold::Active: cold cargo, journey stage and not docked."""
    return s['has_cargo'] and journey(s) and not docked(s)


def bypassed(s):
    return broken(s) and s['response'] == 'bypass'


def deferred(s):
    return broken(s) and s['response'] == 'defer'


def step_index(s):
    return s['fault_step'] if legacy_fault(s) else s['step'] if broken(s) else None


def event_id(s):
    return 'legacy_pump' if legacy_fault(s) else s['event'] if broken(s) else 'none'


def canonical(s):
    """IF-15 canonicalActionId (WFEngineer::Action; fault_step for the legacy flow)."""
    if not fault_active(s):
        return None
    st = step_index(s)
    if st == 0:
        return 'diagnose'
    if event_id(s) == 'fan':
        return 'restart_fan'
    if st == 1:
        return 'isolate'
    if st == 2:
        return 'replace' if s['spare'] else 'spare'
    return 'retest'


def station_of(a):
    """WFEngineer::Station."""
    return None if not a else 'equipment' if a == 'spare' else 'pump' if a == 'replace' else 'engineering'


def cold_allowed(s, a):
    """WFCold::Allowed."""
    if s['legacy']:
        return False
    st, ev, b = s['step'], s['event'], broken(s)
    if a == 'backup':
        return active(s) and (b or s['temperature'] > 8) and not s['backup_on'] and s['backup_left'] > 0
    if a == 'cold_bypass':
        return active(s) and b and ev == 'pump' and 1 <= st < 3 and not bypassed(s)
    if a == 'defer_cooling':
        return active(s) and b and st < 3 and s['response'] != 'defer'
    j = journey(s) and b
    return {'diagnose': j and st == 0, 'restart_fan': j and ev == 'fan' and st == 1, 'isolate': j and ev == 'pump' and st == 1,
            'replace': j and ev == 'pump' and st == 2 and s['spare'], 'retest': j and ev == 'pump' and st == 3}.get(a, False)


def session_allowed(s, a):
    """FWayfarerSession::Allowed for the repair actions."""
    if a is None or s['read_only']:
        return False
    if a == 'replace' and s['stage'] == 'available' and s['credits'] < PUMP_BUDGET:
        return False
    if cold_allowed(s, a):
        return True
    stg = s['stage']
    if a == 'spare':
        return (stg in ('loading', 'checks', 'fault', 'ready', 'rendezvous') or (stg == 'available' and not docked(s))) and not s['spare_issued']
    if stg != 'fault':
        return False
    fs = s['fault_step']
    return {'diagnose': fs == 0, 'isolate': fs == 1, 'replace': fs == 2 and s['spare'], 'retest': fs == 3}.get(a, False)


def blocked_ui(s):
    return s['blocked'] is not None                                       # G.Blocked(): pause menu / report form


def remote_services(s):
    """FWayfarerGameplay::RemoteServices."""
    return not blocked_ui(s) and not s['panel'] and docked(s) and (s['external'] or s['seated'])


def crew_access(s):
    """The access half of EngineerCommandAllowed (StationInRange is implied by the open crew terminal)."""
    return remote_services(s) or (not blocked_ui(s) and s['panel'] == 'crew' and not s['external'] and not s['seated'])


def command_allowed(s, cmd):
    """FWayfarerGameplay::EngineerCommandAllowed."""
    if not crew_access(s) or s['read_only'] or s['cargo_busy'] or s['exit_save_failed']:
        return False
    if cmd == 'hire':
        return not s['employed'] and s['dock'] == 'haven' and not s['legacy']
    if not s['employed']:
        return False
    if cmd == 'dismiss':
        return docked(s) and s['escrow'] == 0
    if cmd == 'retry':
        return s['engineer_save_failed']
    if s['engineer_save_failed']:
        return False
    return {'assist': not s['assist'] or s['held'], 'standby': s['assist'] and not s['held'],
            'parts': not s['parts'] or s['budget'] != PUMP_BUDGET, 'no_parts': s['parts']}.get(cmd, False)


def owner(s):
    if not fault_active(s):
        return 'none'
    return 'engineer' if s['employed'] and s['assist'] and not s['held'] and not s['legacy'] else 'player'


# ------------------------------------------------------------------ IF-19 actions
def reason_for(s, a):
    """A real failed precondition, from existing values only; 'conditions' when nothing more specific is known."""
    if s['read_only']:
        return 'readonly'
    if a in ('cold_bypass', 'defer_cooling', 'backup'):
        if not s['has_cargo']:
            return 'no_cargo'
        if docked(s) or not journey(s):
            return 'docked'
        if a == 'backup':
            return 'backup_on' if s['backup_on'] else 'backup_empty' if s['backup_left'] <= 0 else 'no_need'
        if not broken(s):
            return 'no_fault'
        if a == 'cold_bypass':
            return 'pump_only' if s['event'] != 'pump' else 'needs_diagnosis' if s['step'] == 0 else 'bypass_on' if bypassed(s) else 'after_replace'
        return 'deferred' if deferred(s) else 'after_replace'
    if a == 'replace' and fault_active(s) and step_index(s) == 2:
        if not s['spare']:
            return 'spare_used' if s['spare_issued'] else 'need_spare'
        if s['stage'] == 'available' and s['credits'] < PUMP_BUDGET:
            return 'funds'
    if a == 'spare' and s['spare_issued']:
        return 'spare_used'
    return 'conditions'


def payment(s, a):
    if a != 'replace':
        return None, 'none'
    if s['legacy']:
        return PUMP_BUDGET, 'at_settlement'                              # WFEconomy::Invoice bills 120 for legacy voyages
    return PUMP_BUDGET, 'on_success' if s['stage'] == 'available' else 'at_settlement'


def action(s, a, station, key=None):
    """FRepairAction (IF-19). accessAllowed only for the terminal the player has open; a world screen gives null."""
    rule = session_allowed(s, a)
    acc = None
    if s['panel'] == station:
        acc = not blocked_ui(s) and not s['cargo_busy'] and not s['seated'] and not s['external']
    enabled = rule and acc is not False and not s['cargo_busy'] and not blocked_ui(s)
    act = bypassed(s) if a == 'cold_bypass' else deferred(s) if a == 'defer_cooling' else s['backup_on'] if a == 'backup' else None
    takes = s['employed'] and s['assist'] and not s['held'] and fault_active(s) and a in TAKEOVER and not s['legacy']
    cost, mode = payment(s, a)
    return {'id': a, 'commandId': 'act:' + a, 'key': key, 'stationId': station, 'ruleAllowed': rule, 'accessAllowed': acc, 'enabled': enabled,
            'active': act, 'reasonId': None if rule else reason_for(s, a), 'takesOverOnSuccess': takes, 'takeoverTagVisible': enabled and takes,
            'costCr': cost, 'paymentMode': mode,
            'effectCopyId': {'cold_bypass': 'detail.repair.alt.available.bypass', 'defer_cooling': defer_effect(s), 'backup': 'detail.repair.alt.available.backup'}.get(a)}


def station_actions(s, station):
    """WFView::Actions order and keys, then WFUI226 supplementary disabled items (no key)."""
    out, k = [], 0
    for a in ORDER:
        if a in STATION_ACTIONS[station] and session_allowed(s, a):
            k += 1
            out.append(action(s, a, station, k))
    if station == 'pump' and fault_active(s) and step_index(s) == 2 and event_id(s) != 'fan' and not session_allowed(s, 'replace'):
        out.append(action(s, 'replace', station, None))                 # need_spare (installed); funds / spare_used (P2)
    return out


def alternatives(s):
    if s['legacy'] or not broken(s):
        return []
    alts = (['cold_bypass'] if s['event'] == 'pump' else []) + ['defer_cooling', 'backup']
    return [action(s, a, 'cargo' if a == 'backup' else 'engineering') for a in alts]


# ------------------------------------------------------------------ IF-16 engineer
def suspend_reason(s):
    """The TickEngineer / pawn gate that stops him now (display order; the gate itself is unchanged)."""
    if s['read_only']:
        return 'readonly'
    if s['exit_save_failed']:
        return 'exit_save'
    if s['engineer_save_failed']:
        return 'engineer_save'
    if blocked_ui(s):
        return s['blocked']                                              # 'pause' / 'report'
    if s['panel']:
        return 'terminal'
    return None


def engineer(s):
    if not s['employed']:
        return {'employed': False, 'commands': [{'id': c, 'commandId': 'crew:' + c, 'enabled': command_allowed(s, c), 'isPrimary': False} for c in COMMANDS]}
    a = s['job_action'] or None
    dur = duration(a)
    sr = suspend_reason(s)
    known = bool(s['att_known'])
    own = owner(s)
    anim = sr is None and s['phase'] == 'working' and known and bool(s['at_station']) and not s['route_blocked'] and a is not None and s['att_station'] == station_of(a)
    cmds = []
    for c in COMMANDS:
        en = command_allowed(s, c)
        prim = en and ((c == 'retry' and s['engineer_save_failed']) or (c == 'parts' and own == 'engineer' and s['phase'] in ('permission', 'budget')))
        cmds.append({'id': c, 'commandId': 'crew:' + c, 'enabled': en, 'isPrimary': prim})
    return {'employed': True, 'assist': s['assist'], 'partsAuthorized': s['parts'], 'budgetCr': s['budget'], 'spentCr': s['spent'],
            'budgetRemainingCr': max(0, s['budget'] - s['spent']), 'escrowCr': s['escrow'], 'wageCr': WAGE, 'held': s['held'], 'phaseId': s['phase'],
            'actionId': a, 'plannedActionId': canonical(s) if own == 'engineer' else None, 'targetStationId': station_of(canonical(s)) if own == 'engineer' else None,
            'progressSeconds': s['progress'] if a else None, 'durationSeconds': dur,
            'progress01': None if not a or not dur else max(0.0, min(1.0, s['progress'] / dur)),
            'attendanceKnown': known, 'atStation': s['at_station'] if known else None, 'attendanceStationId': s['att_station'] if known else None,
            'routeBlocked': s['route_blocked'] if known else None, 'saveFailed': s['engineer_save_failed'], 'suspended': sr is not None,
            'suspendReasonId': sr, 'canAnimateProgress': anim, 'commands': cmds}


# ------------------------------------------------------------------ IF-15 plan
def plan(s):
    fa = fault_active(s)
    can = canonical(s)
    own = owner(s)
    prompt, rec, why = 'none', None, None
    if fa and own == 'player':
        prompt = 'deferred' if deferred(s) else 'choose' if (not s['legacy'] and s['event'] == 'pump' and s['step'] == 1 and s['response'] != 'bypass') else 'action'
        if session_allowed(s, can):
            rec = can
        else:
            why = reason_for(s, can if not (can == 'spare' and s['spare_issued']) else 'replace')
            prompt = 'blocked' if prompt == 'action' else prompt
            rec = next((x['id'] for x in alternatives(s) if x['ruleAllowed'] and x['id'] != 'defer_cooling'), None)
    elif fa and own == 'engineer':
        prompt = 'action'
        if s['engineer_save_failed']:
            why = 'save'
        elif s['phase'] in WAITS:
            why = WAIT_REASON[s['phase']]
            prompt = 'blocked'
            if s['phase'] in ('permission', 'budget') and command_allowed(dict(s, panel='crew', blocked=None, seated=False, external=False), 'parts'):
                rec = 'crew:parts'
            elif s['phase'] in ('funds', 'materials'):
                rec = next((x['id'] for x in alternatives(s) if x['ruleAllowed'] and x['id'] != 'defer_cooling'), None)
    return {'valid': True, 'faultActive': fa, 'legacy': s['legacy'], 'eventId': event_id(s), 'stepIndex': step_index(s),
            'responseId': (s['response'] or 'none') if not s['legacy'] else 'none', 'canonicalActionId': can, 'targetStationId': station_of(can),
            'promptKind': prompt, 'owner': own, 'recommendedActionId': rec, 'blockedReasonId': why, 'alternatives': alternatives(s)}


# ------------------------------------------------------------------ IF-18 next cue and alert
def crew_place(s):
    """Where crew commands really work now: the page while RemoteServices allows it, otherwise the crew terminal."""
    return '船员页' if remote_services(s) else '船员管理'


def loss_in(s):
    if not active(s) or not broken(s) or bypassed(s) or s['backup_on'] or s['temperature'] > 8:
        return None
    return max(1, math.ceil((8 - s['temperature']) / s['warm_rate']))


def next_cue(s, copy):
    """IF-18 precedence: visible, owner, text, key cap, target station."""
    vis = not s['panel'] and not blocked_ui(s)
    pl = plan(s)

    def out(own, txt, key=None, tgt=None):
        return {'visible': vis and txt is not None, 'owner': own, 'text': txt if vis else None, 'key': key if vis and txt else None, 'targetStationId': tgt}
    if s['read_only'] or s['exit_save_failed'] or s['flight_save_failed']:
        return out('safety', None)                                       # b1 safety lines keep their place
    if not s['aboard']:
        return out('boarding', copy['hud.next.board'])
    if s['cargo_busy']:
        return out('cargo', copy['hud.next.wait_cargo'])
    if s['employed'] and s['engineer_save_failed']:
        return out('engineer', copy['hud.next.crew_stopped'].format(station=crew_place(s)), tgt='crew')
    if not pl['faultActive']:
        return out('voyage', None)
    a = pl['canonicalActionId']
    if pl['owner'] == 'engineer':
        ph = s['phase']
        if ph in ('permission', 'budget'):
            if pl['recommendedActionId'] == 'crew:parts':
                return out('engineer', copy['hud.next.crew_wait_auth' if ph == 'permission' else 'hud.next.crew_limit'].format(station=crew_place(s)), tgt='crew')
            return out('engineer', copy['hud.next.blocked'].format(reason=copy['hud.next.reason.material_budget'], alt=copy['hud.next.alt.none']), 'Tab')
        if ph in ('funds', 'materials'):
            return blocked_cue(s, copy, pl, out)
        if ph == 'blocked':
            return out('engineer', copy['hud.next.crew_blocked'])
        if not s['att_known']:
            return out('engineer', copy['hud.next.crew_unknown'].format(action=ACTION[a]), tgt=station_of(a))
        if ph == 'working' and s['at_station']:
            return out('engineer', copy['hud.next.crew_working'].format(action=ACTION[a]), tgt=station_of(a))
        return out('engineer', copy['hud.next.crew_moving'].format(station=STATION_HUD[station_of(a)]), tgt=station_of(a))
    if pl['promptKind'] == 'blocked':
        return blocked_cue(s, copy, pl, out)
    if pl['promptKind'] == 'deferred':
        return out('player', copy['hud.next.repair_deferred'].format(station=STATION_HUD['engineering']), tgt='engineering')
    if pl['promptKind'] == 'choose':
        return out('player', copy['hud.next.repair_choose'].format(station=STATION_HUD['engineering']), tgt='engineering')
    st = station_of(a)
    return out('player', copy['hud.next.repair'].format(action=ACTION[a], station=STATION_HUD[st]), tgt=st)


def blocked_cue(s, copy, pl, out):
    why = pl['blockedReasonId']
    reason = copy.get('hud.next.reason.' + why, copy['hud.next.reason.conditions'])
    rec = pl['recommendedActionId']
    if rec == 'cold_bypass':
        return out(pl['owner'], copy['hud.next.blocked'].format(reason=reason, alt=copy['hud.next.alt.bypass']), tgt='engineering')
    if rec == 'backup':
        return out(pl['owner'], copy['hud.next.blocked'].format(reason=reason, alt=copy['hud.next.alt.backup']), tgt='cargo')
    return out(pl['owner'], copy['hud.next.blocked'].format(reason=reason, alt=copy['hud.next.alt.none']), 'Tab')


def alert(s, copy):
    """Cold-chain alert after the b1 save alert. Over 8 °C wins over the backup countdown; no key, no place (R9)."""
    if s['flight_save_failed']:
        return {'id': 'save_failed', 'style': 'fault', 'text': copy['hud.alert.save_failed'], 'seconds': None, 'temperatureC': None}
    if not s['has_cargo']:
        return None
    t = s['temperature']
    if t > 8:
        return {'id': 'cold_overtemp', 'style': 'fault', 'text': copy['hud.alert.cold_overtemp'].format(temperature='%.1f °C' % t), 'seconds': None, 'temperatureC': t}
    if s['backup_on'] and s['backup_left'] > 0:
        sec = math.ceil(s['backup_left'])
        return {'id': 'cold_backup', 'style': 'caution', 'text': copy['hud.alert.cold_backup'].format(seconds=sec), 'seconds': sec, 'temperatureC': t}
    li = loss_in(s)
    if li is not None:
        return {'id': 'cold_fault', 'style': 'caution', 'text': copy['hud.alert.cold_fault'].format(seconds=li), 'seconds': li, 'temperatureC': t}
    return None


def keys(s, copy):
    tab = copy['hud.keys.repair_card'] if fault_active(s) and not (s['flight_save_failed'] or s['exit_save_failed']) else '详情'
    return ([('M', '导览')] if s['view'] == 'walking' else []) + [('Tab', tab)]


def hud(s, copy):
    return {'next': next_cue(s, copy), 'alert': alert(s, copy), 'keys': keys(s, copy)}


# ------------------------------------------------------------------ device screens (WFUI226 widget, 1024 x 512)
def cause(s):
    st = step_index(s)
    if st is None:
        return None
    return '待诊断' if st == 0 else '风机保护跳脱' if event_id(s) == 'fan' else '泵芯卡滞'


def row(label, text, style='normal', progress=None, paused=False):
    return {'label': label, 'text': text, 'style': style, 'progress': progress, 'paused': paused}


def crew_row(s, station, copy):
    """The engineer row of a repair screen (replaces the next row while he is responsible or stopped by a save failure)."""
    e = engineer(s)
    a = e['plannedActionId'] or canonical(s)
    here = station_of(a) == station
    lab = copy['device.row.crew']
    if s['engineer_save_failed']:
        return row(lab, copy['device.crew.' + failure_key(s)], 'fault')
    ph = s['phase']
    if ph in WAITS:
        key = {'permission': 'wait_auth', 'budget': 'wait_limit', 'funds': 'wait_cash', 'materials': 'wait_part', 'blocked': 'blocked'}[ph]
        return row(lab, copy['device.crew.' + key] + ('' if here else ' · ' + STATION_HUD[station_of(a)]), 'caution')
    prog = (e['progressSeconds'], e['durationSeconds']) if e['actionId'] and ph == 'working' else None
    if e['suspended']:
        if here:
            return row(lab, copy['device.crew.paused'].format(action=ACTION[a], reason=copy['device.crew.suspend.' + e['suspendReasonId']]), 'caution', prog, True)
        return row(lab, copy['device.crew.elsewhere_paused'].format(action=ACTION[a], station=STATION_HUD[station_of(a)]), 'caution')
    if not e['attendanceKnown'] and here:
        return row(lab, copy['device.crew.unknown'].format(action=ACTION[a]), 'normal', prog, True)
    if here and ph == 'working' and e['atStation']:
        return row(lab, copy['device.crew.working'].format(action=ACTION[a]), 'normal', prog, not e['canAnimateProgress'])
    if here:
        return row(lab, copy['device.crew.moving'].format(action=ACTION[a]))
    return row(lab, copy['device.crew.elsewhere'].format(action=ACTION[a], station=STATION_HUD[station_of(a)]))


def failure_key(s):
    """MAIN229 item 6: the save-failure wording comes from the failure context locked at the failure, never from the current next step."""
    fc = s['failure_context'] or {}
    if fc.get('kind') == 'progress_commit':
        return 'stopped_progress'
    if fc.get('kind') == 'action_commit' and fc.get('actionId') in ACTION:
        return 'stopped'
    return 'stopped_unknown'


def defer_effect(s):
    """IF-19 effectCopyId of defer_cooling (MAIN229 item 5), from Bypassed / backup / temperature only."""
    if s['backup_on'] and s['backup_left'] > 0:
        return 'effect.defer.bypass_backup' if bypassed(s) else 'effect.defer.backup'
    if s['temperature'] >= 21.95:
        return 'effect.defer.bypass_at_limit' if bypassed(s) else 'effect.defer.at_limit'
    return 'effect.defer.bypassed' if bypassed(s) else 'device.tag.defer_unbypassed'


def action_tag(s, x, copy):
    """Right-hand text of a device action: cost / effect, plus 由你接管; or why a supplementary item is disabled."""
    a = x['id']
    if x['key'] is None:
        if x['reasonId'] == 'funds':
            return copy['device.reason.funds'].format(credits=s['credits'])
        return copy.get('device.reason.' + x['reasonId'], copy['device.reason.conditions'])
    if a == 'defer_cooling':
        tag = copy[x['effectCopyId']]
    else:
        tag = {'replace': copy.get('device.tag.cost_pay.' + x['paymentMode'], ''), 'cold_bypass': copy['effect.bypass.short'],
               'spare': copy['device.tag.spare'], 'restart_fan': copy['detail.repair.cost.free']}.get(a, '')
    if x['takeoverTagVisible'] or (x['takesOverOnSuccess'] and x['accessAllowed'] is None and x['ruleAllowed']):
        tag = (tag + ' · ' if tag else '') + copy['device.tag.takeover']
    return tag


def trend_of(s):
    """Direction of the cabinet temperature from the WFCold::Advance targets (only while Active)."""
    if not active(s):
        return None
    t = s['temperature']
    target = 6 if s['backup_on'] and s['backup_left'] > 0 else 8 if bypassed(s) else 22 if broken(s) else 4
    if abs(t - target) < 0.05:
        return None
    return 'cooling' if t > target else 'warming'


def device(s, station, copy):
    d = {'station': station, 'title': STATION_TITLE[station], 'steps': None, 'cause': None, 'row': None, 'rows': [], 'actions': [], 'open': s['panel'] == station}
    fa = fault_active(s)
    if station in ('engineering', 'pump'):
        if fa:
            d['status'] = ('caution', '旁路运行') if bypassed(s) else ('caution', '暂缓维修') if deferred(s) else ('fault', '冷却故障' if station == 'engineering' else '故障')
            d['steps'] = (['诊断', '复位风机'], min(step_index(s), 1)) if event_id(s) == 'fan' else (['诊断', '隔离', '换泵芯', '复测'], step_index(s))
            d['cause'] = cause(s)
        else:
            d['status'] = ('ok', '冷却正常' if station == 'engineering' else '正常')
            d['rows'] = [('供电检查', '已完成')] if station == 'engineering' else [('泵组', '运行正常')]
    elif station == 'equipment':
        k = 'taken' if s['spare'] else 'used' if s['spare_issued'] else 'in_cabinet'
        d['status'] = ('plain', copy['device.equipment.status.' + k])
        d['rows'] = [('备用泵芯', copy['device.equipment.' + k]), ('费用', copy['device.equipment.free'])]
    else:
        t = s['temperature']
        if not s['has_cargo']:
            d['status'] = ('plain', '无冷货')
        else:
            d['status'] = ('fault', '超温 · 货损中') if t > 8 else ('caution', '保冷 %d 秒' % math.ceil(s['backup_left'])) if s['backup_on'] else \
                ('caution', '冷却泵异常') if broken(s) else ('ok', '冷却正常')
            tr = trend_of(s)
            d['rows'] = [('柜温', '%.1f °C' % t + (' · ' + copy['device.cargo.trend.' + tr] if tr else '')), ('品质', '%.1f%%' % s['quality'])]
    if fa and station != 'cargo':
        if (owner(s) == 'engineer' or (s['employed'] and s['engineer_save_failed'])) and not s['legacy']:
            d['row'] = crew_row(s, station, copy)
        elif station in ('engineering', 'pump'):
            pl = plan(s); a = pl['canonicalActionId']; st = station_of(a)
            if pl['promptKind'] == 'deferred':
                d['row'] = row(copy['device.row.next'], copy['device.next.deferred'], 'caution')
            elif pl['promptKind'] == 'choose':
                d['row'] = row(copy['device.row.next'], copy['device.next.choose'])
            elif pl['promptKind'] == 'blocked' and (st == station or (a == 'spare' and station == 'pump')):
                pass                                                     # the disabled item says why
            elif st != station:
                d['row'] = row(copy['device.row.next'], '%s · %s' % (ACTION[a], STATION_HUD[st]))
    for x in station_actions(s, station):
        d['actions'].append({'id': x['id'], 'name': ACTION[x['id']], 'key': x['key'], 'tag': action_tag(s, x, copy),
                             'enabled': x['enabled'] and x['key'] is not None, 'takeover': 'takeover' if copy['device.tag.takeover'] in action_tag(s, x, copy) else None})
    return d


# ------------------------------------------------------------------ crew page (IF-16 on the existing b2 page)
def crew(s, copy, b2):
    st = lambda k: b2['page.crew.status.' + k]
    e = engineer(s)
    btns = {c['id']: c for c in e['commands']}
    if not s['employed']:
        return {'status': ('plain', st('none')), 'duty': None, 'job': None, 'progress': None, 'reason': None, 'note': None, 'tip': None,
                'wage': None, 'parts': None, 'buttons': [(b2['page.crew.hire'], 'hire', btns['hire']['enabled'], False)]}
    a = e['plannedActionId'] or canonical(s)
    own = owner(s)
    duty = copy['page.crew.duty_on'] if s['assist'] and not s['held'] else copy['page.crew.duty_taken'] if s['assist'] and s['held'] else copy['page.crew.duty_off']
    reason, job, prog = None, None, None
    ph = s['phase']
    if s['engineer_save_failed']:
        status = ('fault', b2['page.crew.save_failed'])
        fk = failure_key(s)
        reason = copy['page.crew.reason.stopped'].format(action=ACTION[s['failure_context']['actionId']]) if fk == 'stopped' else copy['page.crew.reason.' + fk]
    elif not fault_active(s):
        status = ('ok', st('done')) if ph == 'complete' else ('plain', st('idle'))
    elif own != 'engineer':
        status = ('plain', st('player'))
    elif ph in WAITS:
        status = ('caution', st(WAIT_STATUS[ph]))
        if ph == 'permission':
            reason = copy['page.crew.reason.wait_auth'].format(action=ACTION[a])
        elif ph == 'budget':
            reason = copy['page.crew.reason.limit'] if command_allowed(dict(s, panel='crew', blocked=None, seated=False, external=False), 'parts') \
                else copy['page.crew.reason.limit_spent']
        elif ph == 'funds':
            reason = copy['page.crew.reason.no_cash'].format(credits=s['credits'])
        elif ph == 'materials':
            reason = copy['page.crew.reason.no_part']
        else:
            reason = copy['page.crew.reason.blocked'].format(station=STATION_HUD[station_of(a)])
    else:
        job_id = 'page.crew.job.working' if ph == 'working' else 'page.crew.job.moving'
        if e['suspended']:                                               # the same status row: 暂缓 · 关闭界面后继续, never 正在检修
            status = ('paused', copy['page.crew.status.paused.' + e['suspendReasonId']])
            job_id = 'page.crew.job.planned'
        elif not e['attendanceKnown']:
            status = ('active', copy['page.crew.status.unknown'])
            job_id = 'page.crew.job.planned'
        elif ph == 'working' and e['atStation']:
            status = ('active', st('working'))
        else:
            status = ('active', st('moving'))
            job_id = 'page.crew.job.moving'
        job = copy[job_id].format(action=ACTION[a], station=STATION_HUD[station_of(a)])
        if e['actionId'] and ph == 'working' and e['attendanceKnown']:
            prog = (e['progressSeconds'] or 0.0, e['durationSeconds'], not e['canAnimateProgress'])   # committed value; frozen while paused
    wage = b2['page.crew.wage'].format(reserved=s['escrow'])
    if not s['parts']:
        parts = copy['page.crew.parts_off_line']
    elif s['spent']:
        parts = copy['page.crew.parts_spent'].format(remaining=e['budgetRemainingCr'])
    else:
        parts = b2['page.crew.parts'].format(state=b2['page.crew.parts_on'], limit=s['budget'])
    btn = []
    if s['engineer_save_failed']:
        btn.append((b2['page.crew.retry'], 'retry', btns['retry']['enabled'], btns['retry']['isPrimary']))
    btn += [(b2['page.crew.assist'], 'assist', btns['assist']['enabled'], False), (b2['page.crew.standby'], 'standby', btns['standby']['enabled'], False)]
    if not s['parts'] or s['budget'] != PUMP_BUDGET:
        btn.append((b2['page.crew.authorize'], 'parts', btns['parts']['enabled'], btns['parts']['isPrimary']))
    else:
        btn.append((b2['page.crew.revoke'], 'no_parts', btns['no_parts']['enabled'], False))
    btn.append((b2['page.crew.dismiss'], 'dismiss', btns['dismiss']['enabled'], False))
    tip = copy['page.crew.tip_preauth'] if docked(s) and s['assist'] and not s['parts'] else None
    if job == status[1]:
        job = None
    return {'status': status, 'duty': duty, 'job': job, 'progress': prog, 'reason': reason, 'note': None, 'tip': tip, 'wage': wage, 'parts': parts, 'buttons': btn}


# ------------------------------------------------------------------ IF-20 Tab card
def card(s, copy):
    if not fault_active(s):
        return None
    ev = event_id(s)
    chain = [('diagnose', 'engineering'), ('restart_fan', 'engineering')] if ev == 'fan' else \
        [('diagnose', 'engineering'), ('isolate', 'engineering'), ('spare', 'equipment'), ('replace', 'pump'), ('retest', 'engineering')]
    st = step_index(s)
    cur = canonical(s)
    if cur == 'spare' and s['spare_issued']:
        cur = 'replace'                                                  # spare used this voyage: the replace is what is stuck
    steps = []
    for a, stn in chain:
        if a == 'spare':
            done = s['spare_issued'] or st >= 3                          # taken early counts; the replace does not undo it
        elif ev == 'fan':
            done = a == 'diagnose' and st >= 1
        else:
            done = {'diagnose': st >= 1, 'isolate': st >= 2, 'replace': st >= 3, 'retest': False}[a]
        state = 'done' if done else 'current' if a == cur else 'todo'
        reason = None
        if state == 'current' and not session_allowed(s, a):
            state, reason = 'blocked', reason_for(s, a)
        cost, mode = payment(s, a)
        steps.append({'actionId': a, 'stationId': stn, 'state': state, 'costCr': cost if a == 'replace' else 0 if a in ('spare', 'restart_fan') else None,
                      'paymentMode': mode, 'reasonId': reason})
    alts = [x for x in alternatives(s) if not (x['id'] == 'cold_bypass' and x['reasonId'] == 'pump_only')]
    if s['legacy']:
        crewline = None
    elif not s['employed']:
        crewline = copy['detail.repair.crew_unhired']
    elif s['engineer_save_failed']:
        crewline = copy['detail.repair.crew_stopped']
    elif owner(s) == 'engineer':
        crewline = copy['detail.repair.crew_paused'] if engineer(s)['suspended'] and s['phase'] not in WAITS else \
            copy['detail.repair.crew_on'].format(parts=copy['detail.repair.parts.' + ('on' if s['parts'] else 'off')])
    elif s['assist'] and s['held']:
        crewline = copy['detail.repair.crew_taken']
    else:
        crewline = copy['detail.repair.crew_off']
    title = copy['detail.repair.title'].format(event=copy['detail.repair.event.' + ('pump' if ev == 'legacy_pump' else ev)])
    return {'available': True, 'title': title, 'steps': steps, 'alternatives': alts, 'crewSummary': crewline,
            'backupSeconds': math.ceil(s['backup_left']) if s['has_cargo'] else None,
            'footer': copy['detail.repair.quality'] if s['has_cargo'] else None,
            'tip': copy['detail.repair.spare_early'] if ev == 'pump' and st < 2 and not s['spare_issued'] else None,
            'keyLabel': copy['hud.keys.repair_card']}


def step_text(s, x, copy):
    """Right-hand text of a card step: cost and when it is paid, or why it cannot be done now."""
    if x['state'] == 'blocked':
        if x['reasonId'] == 'funds':
            return copy['detail.repair.blocked.funds'].format(credits=s['credits'])
        return copy.get('detail.repair.blocked.' + x['reasonId'], copy['detail.repair.blocked.conditions'])
    if x['actionId'] == 'replace':
        return copy['detail.repair.cost.pay.' + x['paymentMode']]
    return copy['detail.repair.cost.free'] if x['costCr'] == 0 else ''


def alt_text(s, x, copy):
    a = {'cold_bypass': 'bypass', 'defer_cooling': 'defer', 'backup': 'backup'}[x['id']]
    sec = math.ceil(s['backup_left'])
    if x['active']:
        return copy['detail.repair.alt.active.' + a].format(seconds=sec)
    if x['ruleAllowed']:
        return copy['detail.repair.alt.available.' + a].format(seconds=sec, effect=copy[x['effectCopyId']] if a == 'defer' else '')
    return copy.get('detail.repair.alt.reason.' + x['reasonId'], copy['detail.repair.alt.reason.conditions'])


# ------------------------------------------------------------------ IF-17 events: memory keys, episodes, commit boundaries
class Notices:
    """Session memory only (no save fields). sessionEpoch per load, voyageEpoch per committed ResetVoyage / departure,
    faultOrdinal per real fault edge, episode per wait entry, failureEpisode per failed commit."""

    def __init__(self):
        self.session = 0; self.voyage = 0; self.fault = 0; self.episodes = {}; self.seen = set(); self.failure = {}

    def key(self, s):
        return (self.session, self.voyage, self.fault, s['legacy'], event_id(s))

    def load(self, s):
        """Opening a save: the current state is the baseline; no start / step / completion toast is replayed."""
        self.session += 1; self.voyage = 0; self.fault = 1 if fault_active(s) else 0
        if fault_active(s):
            k = self.key(s)
            self.seen.add(('fault_started',) + k)
            if s['phase'] in WAITS:
                self.episodes[k + (s['phase'],)] = 1
                self.seen.add(('crew_wait',) + k + (s['phase'], 1))
        return []

    def step(self, prev, cur, ctx, copy):
        """One real edge prev -> cur. ctx: actor (player / engineer / system), action, commit (True; False = nothing applied;
        None = an unpersisted AdvanceVoyage tick), subsystem of a failure, voyage_reset for a committed ResetVoyage / departure."""
        out = []
        actor, a, commit = ctx.get('actor', 'system'), ctx.get('action'), ctx.get('commit')

        def emit(eid, result, copy_id, toast, journal, reason=None, policy='none', dedupe=None, fk=None, persist=True, context=None):
            if toast and dedupe is not None:
                if dedupe in self.seen:
                    toast = None
                else:
                    self.seen.add(dedupe)
            out.append({'eventId': eid, 'actor': actor, 'actionId': a, 'reasonId': reason, 'result': result, 'copyId': copy_id, 'faultKey': fk,
                        'toastPolicy': policy, 'toast': toast, 'journalText': journal, 'persistJournal': persist, 'failureContext': context})
        if ctx.get('voyage_reset') and commit:
            self.voyage += 1
        if ctx.get('command') == 'retry' and prev['engineer_save_failed'] and not cur['engineer_save_failed']:
            emit('repair.retry_requested', 'transition', 'journal.crew.retry', None, copy['journal.crew.retry'], persist=False)
            return out                                                   # only a request: no success toast, nothing saved yet
        if commit is False:                                              # nothing applied: no step / takeover / spend / completion event
            sub = ctx.get('subsystem', 'session')                        # failure journal is a session record only (persist = False)
            kind = ctx.get('kind', 'unknown')
            fc = {'actor': actor, 'actionId': a, 'commandId': ctx.get('command'), 'kind': kind}
            if actor == 'engineer':
                if not prev['engineer_save_failed']:
                    self.failure[sub] = self.failure.get(sub, 0) + 1
                fkey = failure_key(dict(cur, failure_context=fc))
                cid = {'stopped': 'notice.crew.unsaved', 'stopped_progress': 'notice.crew.unsaved_progress', 'stopped_unknown': 'notice.crew.unsaved'}[fkey]
                jt = copy['journal.crew.unsaved'].format(action=ACTION[a]) if fkey == 'stopped' else copy['journal.crew.unsaved_progress' if fkey == 'stopped_progress' else 'journal.crew.unsaved_unknown']
                emit('repair.save_failed', 'failure', cid, copy[cid], jt, 'save', 'once_per_episode', ('save_failed', sub, self.failure[sub]), persist=False, context=fc)
            else:                                                        # the player's own action or crew command: shown every time (R4 exception)
                self.failure[sub] = self.failure.get(sub, 0) + 1
                cid = 'notice.crew.cmd_save_failed' if sub == 'crew_command' else 'notice.repair.unsaved'
                jt = '系统 · ' + copy[cid] if sub == 'crew_command' else copy['journal.player.unsaved'].format(action=ACTION[a]) if a in ACTION else '系统 · ' + copy[cid]
                emit('repair.save_failed', 'failure', cid, copy[cid], jt, 'save', 'once_per_episode', ('save_failed', sub, self.failure[sub]), persist=False, context=fc)
            return out
        if fault_active(cur) and not fault_active(prev):
            self.fault += 1
            ev = 'pump' if event_id(cur) == 'legacy_pump' else event_id(cur)
            emit('repair.fault_started', 'transition', 'notice.cold.' + ev, copy['notice.cold.' + ev], '系统 · ' + copy['notice.cold.' + ev],
                 policy='once_per_fault', dedupe=('fault_started',) + self.key(cur), fk=list(self.key(cur)))
        if actor == 'player' and a in TAKEOVER and owner(prev) == 'engineer' and commit:
            emit('repair.takeover', 'success', 'journal.crew.takeover', None, copy['journal.crew.takeover'], fk=list(self.key(prev)))
        resolved = fault_active(prev) and not fault_active(cur)
        if actor in ('player', 'engineer') and a in ('diagnose', 'isolate', 'spare', 'replace', 'retest', 'restart_fan') and commit:
            who = '你' if actor == 'player' else '轮机员'
            if resolved and actor == 'engineer':
                emit('repair.crew_completed', 'success', 'notice.crew.done', copy['notice.crew.done'], copy['journal.repair.recovered'].format(who=who, action=ACTION[a]),
                     policy='once_per_fault', dedupe=('crew_completed',) + self.key(prev), fk=list(self.key(prev)))
            elif resolved:
                emit('repair.step_completed', 'success', 'journal.repair.recovered', None, copy['journal.repair.recovered'].format(who=who, action=ACTION[a]), fk=list(self.key(prev)))
            else:
                cid = 'journal.player.step' if actor == 'player' else 'journal.crew.step'
                emit('repair.step_completed', 'success', cid, None, copy[cid].format(action=ACTION[a]), fk=list(self.key(prev)))
        if cur['employed'] and owner(cur) == 'engineer' and cur['phase'] in WAITS and (prev['phase'] != cur['phase'] or not fault_active(prev)):
            k = self.key(cur) + (cur['phase'],)
            self.episodes[k] = self.episodes.get(k, 0) + 1
            nk = {'permission': 'need_auth', 'budget': 'need_limit', 'funds': 'need_cash', 'materials': 'need_part', 'blocked': 'blocked'}[cur['phase']]
            emit('repair.crew_wait', 'transition', 'notice.crew.' + nk, copy['notice.crew.' + nk], '轮机员 · ' + copy['page.crew.status.' + WAIT_STATUS[cur['phase']]],
                 WAIT_REASON[cur['phase']], 'once_per_episode', ('crew_wait',) + k + (self.episodes[k],), fk=list(self.key(cur)))
        if prev['backup_on'] and not cur['backup_on'] and cur['backup_left'] <= 0:
            emit('repair.backup_exhausted', 'transition', 'notice.cold.backup_out', copy['notice.cold.backup_out'], '系统 · ' + copy['notice.cold.backup_out'],
                 policy='once_per_fault', dedupe=('backup_out',) + self.key(cur), fk=list(self.key(cur)))
        if prev['temperature'] <= 8 < cur['temperature']:
            emit('repair.overtemperature', 'transition', 'notice.cold.over8', None, '系统 · ' + copy['notice.cold.over8'], fk=list(self.key(cur)))
        return out
