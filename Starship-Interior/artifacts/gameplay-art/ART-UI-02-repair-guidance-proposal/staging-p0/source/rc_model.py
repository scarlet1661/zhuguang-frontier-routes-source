# ART-UI-02-P0 (Claude): reference presentation model for repair guidance and engineer collaboration (contract
# ART-UI-02-repair-guidance-proposal; extends the author draft P1). P0 adds the save-failure / retry / success transitions.
# Input: a state made only of existing runtime fields (voyage, spare flags, engineer job, terminal / crew page open).
# Output: what each surface shows (HUD next / alert / keys, toast for a transition, device screens, crew page, Tab card,
# journal). The rules R1-R10 of rc_flow.json are implemented here once; boards and checks call the same functions.
# Mirrors: WFCold::Allowed / Act, WFEngineer::Action / Station / Status / PlayerTakeover, FWayfarerSession::Allowed('spare'),
# FWayfarerGameplay::EngineerCommandAllowed, WFUI225 alert logic. Nothing here is a new rule of play.

STATION_HUD = {'engineering': '系统诊断台', 'pump': '冷却泵组', 'equipment': '备件柜', 'cargo': '装卸与冷藏'}
STATION_TITLE = {'engineering': '系统诊断台', 'pump': '冷却泵组 C-02', 'equipment': '备件柜', 'cargo': '装卸与冷藏'}
ACTION = {'diagnose': '诊断', 'isolate': '隔离回路', 'spare': '领取泵芯', 'replace': '更换泵芯', 'retest': '复测', 'restart_fan': '复位风机',
          'cold_bypass': '临时旁路', 'defer_cooling': '暂缓维修', 'backup': '开启应急保冷'}
DURATION = {'diagnose': 2, 'restart_fan': 2, 'isolate': 2, 'spare': 1, 'replace': 4, 'retest': 2}      # WFEngineer Duration()
TAKEOVER = {'diagnose', 'restart_fan', 'isolate', 'replace', 'retest', 'cold_bypass', 'defer_cooling'}    # WFEngineer::PlayerTakeover
CREW_WAIT = {'permission': 'wait_auth', 'budget': 'limit', 'funds': 'no_cash', 'materials': 'no_part', 'blocked': 'blocked'}
FORBIDDEN = ['kPa', '流量', '压力', '功率', '电压', '储能', '转速', '剩余距离', '预计到达']                  # readings the game does not simulate


def base(**kw):
    s = {'event': 'pump', 'step': 0, 'resolved': False, 'response': None, 'spare': False, 'spare_issued': False, 'cold': True,
         'temperature': 5.3, 'lossIn': 37, 'backup_on': False, 'backup_left': 90, 'docked': False, 'credits': 640, 'free_voyage': False,
         'employed': False, 'assist': False, 'parts': False, 'budget': None, 'held': False, 'phase': 'idle', 'progress': 0.0, 'save_failed': False,
         'terminal': None, 'crew_page': False, 'tab': False}
    s.update(kw)
    if s['budget'] is None:
        s['budget'] = 120 if s['parts'] else 0                           # Configure: parts -> 120, no_parts -> 0
    return s


def broken(s):
    return s['event'] != 'none' and not s['resolved']


def crew_on(s):
    """The engineer is responsible for this fault (C.assist && !J.held)."""
    return s['employed'] and s['assist'] and not s['held']


def crew_action(s):
    """WFEngineer::Action."""
    if not broken(s):
        return None
    if s['step'] == 0:
        return 'diagnose'
    if s['event'] == 'fan':
        return 'restart_fan'
    if s['step'] == 1:
        return 'isolate'
    if s['step'] == 2:
        return 'replace' if s['spare'] else 'spare'
    return 'retest'


def crew_station(a):
    """WFEngineer::Station."""
    return None if a is None else 'equipment' if a == 'spare' else 'pump' if a == 'replace' else 'engineering'


def player_next(s):
    """IF-15: the one next step for the player (action id or 'choose' / 'deferred') and its station."""
    if not broken(s):
        return None, None
    if s['response'] == 'defer':
        return 'deferred', 'engineering'
    if s['step'] == 0:
        return 'diagnose', 'engineering'
    if s['event'] == 'fan':
        return 'restart_fan', 'engineering'
    if s['step'] == 1:
        return ('isolate', 'engineering') if s['response'] == 'bypass' else ('choose', 'engineering')
    if s['step'] == 2:
        return ('replace', 'pump') if s['spare'] else ('spare', 'equipment')
    return 'retest', 'engineering'


def bypassed(s):
    return broken(s) and s['response'] == 'bypass'


def allowed(s, a):
    """WFCold::Allowed (journey) and FWayfarerSession::Allowed('spare') for an in-flight fault."""
    st, ev = s['step'], s['event']
    if s['docked']:
        return False
    if a == 'backup':
        return s['cold'] and (broken(s) or s['temperature'] > 8) and not s['backup_on'] and s['backup_left'] > 0
    if a == 'spare':
        return not s['spare_issued']
    if not broken(s):
        return False
    return {'diagnose': st == 0, 'restart_fan': ev == 'fan' and st == 1, 'isolate': ev == 'pump' and st == 1,
            'replace': ev == 'pump' and st == 2 and s['spare'], 'retest': ev == 'pump' and st == 3,
            'cold_bypass': s['cold'] and ev == 'pump' and 1 <= st < 3 and not bypassed(s),
            'defer_cooling': s['cold'] and st < 3 and s['response'] != 'defer'}.get(a, False)


STATION_ACTIONS = {'engineering': ['diagnose', 'isolate', 'retest', 'restart_fan', 'cold_bypass', 'defer_cooling'],   # WFView::Actions order
                   'pump': ['replace'], 'equipment': ['spare'], 'cargo': ['backup']}


def crew_wait(s):
    return CREW_WAIT.get(s['phase']) if crew_on(s) and broken(s) else None


def hud(s, copy):
    """HUD next line, alert and keys (R1, R2, R5, R6, R8, R9)."""
    out = {'next': None, 'alert': None, 'keys': [('M', '导览'), ('Tab', '详情')]}
    panel_open = s['terminal'] is not None or s['crew_page']
    crew_place = '船员页' if s['docked'] else '船员管理'
    if broken(s):
        out['keys'] = [('M', '导览'), ('Tab', copy['hud.keys.repair_card'])]
    if not panel_open:                                                   # R1: an open screen owns the next step
        if s['employed'] and s['save_failed']:
            out['next'] = copy['hud.next.crew_stopped'].format(station=crew_place)
        elif broken(s) and crew_on(s):
            w = crew_wait(s)
            if w == 'wait_auth':
                out['next'] = copy['hud.next.crew_wait_auth'].format(station=crew_place)
            elif w == 'limit':
                out['next'] = copy['hud.next.crew_limit'].format(station=crew_place)
            elif w:
                out['next'] = copy['hud.next.crew_' + w]
            else:
                out['next'] = copy['hud.next.crew_working'].format(action=ACTION[crew_action(s)])
        elif broken(s):
            a, st = player_next(s)
            if a == 'deferred':
                out['next'] = copy['hud.next.repair_deferred'].format(station=STATION_HUD[st])
            elif a == 'choose':
                out['next'] = copy['hud.next.repair_choose'].format(station=STATION_HUD[st])
            else:
                out['next'] = copy['hud.next.repair'].format(action=ACTION[a], station=STATION_HUD[st])
    if s['cold'] and broken(s) or s['cold'] and s['temperature'] > 8:     # R2: time pressure only here; no key, no place (R9)
        if s['temperature'] > 8:
            out['alert'] = ('fault', copy['hud.alert.cold_overtemp'].format(temperature='%.1f °C' % s['temperature']))
        elif s['backup_on']:
            out['alert'] = ('caution', copy['hud.alert.cold_backup'].format(seconds=int(s['backup_left'])))
        elif not bypassed(s) and s['lossIn'] is not None:
            out['alert'] = ('caution', copy['hud.alert.cold_fault'].format(seconds=s['lossIn']))
    return out


def toast(s, transition, copy):
    """R3 / R4: a toast only for events the player did not cause and must know; returns (toast or None, journal line)."""
    kind = transition['kind']
    if kind == 'fault_start':
        return copy['notice.cold.' + s['event']], '系统 · ' + copy['notice.cold.' + s['event']]
    if kind == 'crew_wait':
        key = {'wait_auth': 'need_auth', 'no_cash': 'need_cash', 'no_part': 'need_part', 'limit': 'need_limit', 'blocked': 'blocked'}[transition['wait']]
        return copy['notice.crew.' + key], '轮机员 · ' + copy['page.crew.status.' + transition['wait']]
    if kind == 'crew_done':                                              # success only after the state was saved
        return copy['notice.crew.done'], copy['journal.repair.recovered'].format(who='轮机员', action=ACTION[transition['action']])
    if kind == 'player_success':                                         # the screen in front of you already changed (R4)
        return None, copy['journal.repair.recovered'].format(who='你', action=ACTION[transition['action']])
    if kind == 'player_unsaved':                                         # SF1: the step did not apply; never shown as done
        return copy['notice.repair.unsaved'], copy['journal.player.unsaved'].format(action=ACTION[transition['action']])
    if kind == 'cmd_unsaved':                                            # SF3
        return copy['notice.crew.cmd_save_failed'], '系统 · ' + copy['notice.crew.cmd_save_failed']
    if kind == 'retry':                                                  # RT
        return copy['notice.crew.retry_later'], '轮机员 · ' + copy['notice.crew.retry_later']
    if kind == 'crew_step':
        if transition['action'] == 'diagnose':
            return None, copy['journal.crew.diagnosed'].format(cause=cause(s))
        return None, copy['journal.crew.step'].format(action=ACTION[transition['action']])
    if kind == 'player_step':
        return None, copy['journal.player.step'].format(action=ACTION[transition['action']])
    if kind == 'takeover':
        return None, copy['journal.crew.takeover']
    if kind == 'backup_out':
        return copy['notice.cold.backup_out'], '系统 · ' + copy['notice.cold.backup_out']
    if kind == 'overtemp_start':
        return None, '系统 · ' + copy['notice.cold.over8']                # the alert already turned into 超温 (R2)
    if kind == 'crew_save_failed':                                       # C9: his step did not apply; he stops until 重试保存
        return copy['notice.crew.unsaved'], copy['journal.crew.unsaved'].format(action=ACTION[transition['action']])
    raise ValueError(kind)


def cause(s):
    if not broken(s):
        return None
    return '待诊断' if s['step'] == 0 else '风机保护跳脱' if s['event'] == 'fan' else '泵芯卡滞'


def row(label, text, style='normal', progress=None):
    return {'label': label, 'text': text, 'style': style, 'progress': progress}


def device(s, station, copy):
    """One device screen: status, steps, cause, next row OR engineer row, actions with cost / takeover tags (R5, R7)."""
    d = {'station': station, 'title': STATION_TITLE[station], 'steps': None, 'cause': None, 'row': None, 'actions': []}
    if station in ('engineering', 'pump'):
        if broken(s):
            d['status'] = ('caution', '旁路运行') if bypassed(s) else ('caution', '暂缓维修') if s['response'] == 'defer' else ('fault', '冷却故障' if station == 'engineering' else '故障')
            d['steps'] = (['诊断', '复位风机'], min(s['step'], 1)) if s['event'] == 'fan' else (['诊断', '隔离', '换泵芯', '复测'], s['step'])
            d['cause'] = cause(s)
        else:                                                            # as installed (WayfarerInterface226 Device)
            d['status'] = ('ok', '冷却正常' if station == 'engineering' else '正常')
            d['rows'] = [('供电检查', '已完成')] if station == 'engineering' else [('泵组', '运行正常')]
    elif station == 'equipment':
        d['status'] = ('plain', '泵芯已领取' if s['spare_issued'] else '泵芯在柜')
        d['rows'] = [('备用泵芯', '已领取' if s['spare_issued'] else '1 件')]
    else:
        st = '超温 · 货损中' if s['temperature'] > 8 else '应急保冷' if s['backup_on'] else '冷却泵异常' if broken(s) else '冷却正常'
        d['status'] = ('fault' if s['temperature'] > 8 else 'caution' if s['backup_on'] or broken(s) else 'ok', st)
        d['rows'] = [('柜温', '%.1f °C' % s['temperature'])]
    if broken(s) and station != 'cargo':
        if crew_on(s) or (s['employed'] and s['save_failed']):           # R6: the engineer row replaces the next row
            a = crew_action(s); here = crew_station(a) == station; w = crew_wait(s)
            if s['save_failed']:
                d['row'] = row(copy['device.row.crew'], copy['device.crew.stopped'], 'fault')
            elif w:
                d['row'] = row(copy['device.row.crew'], copy['device.crew.' + {'wait_auth': 'wait_auth', 'no_cash': 'wait_cash', 'no_part': 'wait_part', 'limit': 'wait_limit', 'blocked': 'blocked'}[w]]
                               + ('' if here else ' · ' + STATION_HUD[crew_station(a)]), 'caution')
            elif here and s['phase'] == 'working':
                d['row'] = row(copy['device.row.crew'], copy['device.crew.working'].format(action=ACTION[a]), 'normal', (s['progress'], DURATION[a]))
            elif here:
                d['row'] = row(copy['device.row.crew'], copy['device.crew.moving'].format(action=ACTION[a]))
            else:
                d['row'] = row(copy['device.row.crew'], copy['device.crew.elsewhere'].format(action=ACTION[a], station=STATION_HUD[crew_station(a)]))
        elif station in ('engineering', 'pump'):
            a, st = player_next(s)
            if a == 'deferred':
                d['row'] = row(copy['device.row.next'], copy['device.next.deferred'], 'caution')
            elif a == 'choose':
                d['row'] = row(copy['device.row.next'], copy['device.next.choose'])
            elif st != station:                                          # here: the highlighted step and action 1 already say it
                d['row'] = row(copy['device.row.next'], '%s · %s' % (ACTION[a], STATION_HUD[st]))
    tag_cost = {'replace': '120 CR', 'cold_bypass': '免费 · 限速 100', 'defer_cooling': '关闭旁路 · 继续升温' if bypassed(s) else copy['device.tag.defer_unbypassed'],
                'spare': '免费领用', 'restart_fan': '免费'}
    for a in STATION_ACTIONS[station]:
        if allowed(s, a):
            tag = tag_cost.get(a, '')
            if crew_on(s) and broken(s) and a in TAKEOVER:               # R7: cost stays, the takeover is added
                tag = copy['device.tag.replace_takeover'] if a == 'replace' else (tag + ' · ' if tag else '') + copy['device.tag.takeover']
            d['actions'].append([ACTION[a], tag])
    if station == 'pump' and broken(s) and s['event'] == 'pump' and s['step'] == 2 and not s['spare']:
        d['actions'].append([ACTION['replace'], '', '需先领泵芯（备件柜）'])
    return d


def crew(s, copy, b2):
    """Crew page (R6, R10): duty, current job with real progress, why he waits and the resolving button as primary."""
    st = lambda k: b2['page.crew.status.' + k]                          # b2 status words (IF-12, already in WayfarerInterface226)
    if not s['employed']:
        return {'status': ('plain', st('none')), 'duty': None, 'job': None, 'progress': None, 'reason': None, 'tip': None, 'parts': False, 'reserved': 0,
                'buttons': [(b2['page.crew.hire'], 'hire', s['docked'], False)]}
    a = crew_action(s); w = crew_wait(s)
    duty = copy['page.crew.duty_on'] if crew_on(s) else copy['page.crew.duty_taken'] if s['assist'] and s['held'] else copy['page.crew.duty_off']
    if s['save_failed']:
        status, job = ('fault', b2['page.crew.save_failed']), None
    elif not broken(s):
        status, job = (('ok', st('done')) if s['phase'] == 'complete' else ('plain', st('idle'))), (copy['page.crew.job.done'] if s['phase'] == 'complete' else copy['page.crew.job.idle'])
    elif not crew_on(s):
        status, job = ('plain', st('player')), copy['page.crew.job.idle']
    elif w:
        status = ('caution', st(w)); job = None
    elif s['phase'] == 'working':
        status, job = ('active', st('working')), copy['page.crew.job.working'].format(action=ACTION[a], station=STATION_HUD[crew_station(a)])
    else:
        status, job = ('active', st('moving')), copy['page.crew.job.moving'].format(station=STATION_HUD[crew_station(a)], action=ACTION[a])
    if job == status[1]:                                                 # 待命 / 冷却已恢复: the status chip already says it
        job = None
    reason = None
    if s['save_failed']:                                                 # C9: never reads like a finished repair
        reason = copy['page.crew.reason.stopped'].format(action=ACTION[a] if a else '上一步')
    elif w == 'wait_auth':
        reason = copy['page.crew.reason.wait_auth'].format(action=ACTION[a])
    elif w == 'no_cash':
        reason = copy['page.crew.reason.no_cash'].format(credits=s['credits'])
    elif w == 'no_part':
        reason = copy['page.crew.reason.no_part']
    elif w == 'limit':
        reason = copy['page.crew.reason.limit']
    elif w == 'blocked':
        reason = copy['page.crew.reason.blocked'].format(station=STATION_HUD[crew_station(a)])
    # EngineerCommandAllowed (access assumed: crew page open at the 船员管理 terminal, or docked)
    sf = s['save_failed']
    btn = [(b2['page.crew.assist'], 'assist', (not s['assist'] or s['held']) and not sf, False),
           (b2['page.crew.standby'], 'standby', s['assist'] and not s['held'] and not sf, False),
           # 'parts' is allowed when !parts || budget != 120 (it also restores the budget); otherwise the slot offers 'no_parts'
           ((b2['page.crew.authorize'], 'parts', not sf, w in ('wait_auth', 'limit')) if not s['parts'] or s['budget'] != 120 else
            (b2['page.crew.revoke'], 'no_parts', not sf, False)),
           (b2['page.crew.dismiss'], 'dismiss', s['docked'], False)]
    if sf:
        btn.insert(0, (b2['page.crew.retry'], 'retry', True, True))
    tip = copy['page.crew.tip_preauth'] if s['docked'] and s['assist'] and not s['parts'] else None
    return {'status': status, 'duty': duty, 'job': job, 'progress': (s['progress'], DURATION[a]) if crew_on(s) and s['phase'] == 'working' and a else None,
            'reason': reason, 'tip': tip, 'buttons': btn, 'parts': s['parts'], 'reserved': 0 if s['docked'] else 80}


def card(s, copy):
    """Tab 维修步骤 card (R8): steps with place, state and cost; options and consequences; the engineer option."""
    if not broken(s):
        return None
    ev = s['event']
    if ev == 'fan':
        steps = [('diagnose', 'engineering', copy['detail.repair.cost.free']), ('restart_fan', 'engineering', copy['detail.repair.cost.free'])]
        cur = min(s['step'], 1)
    else:
        steps = [('diagnose', 'engineering', ''), ('isolate', 'engineering', ''), ('spare', 'equipment', copy['detail.repair.cost.free']),
                 ('replace', 'pump', copy['detail.repair.cost.pump']), ('retest', 'engineering', '')]
        cur = [0, 1, 3 if s['spare'] else 2, 4][s['step']]                 # a spare taken early is marked done below
    rows = []
    for i, (a, st, cost) in enumerate(steps):
        done = i < cur or (a == 'spare' and s['spare'])
        rows.append((('done' if done else 'now' if i == cur else 'todo'), ACTION[a], STATION_HUD[st], cost))
    opts = []
    if ev == 'pump':
        opts = [copy['detail.repair.bypass'], copy['detail.repair.defer']]
    if s['cold'] and s['backup_left'] > 0:
        opts.append(copy['detail.repair.backup'].format(seconds=int(s['backup_left'])))
    if not s['employed']:
        crewline = copy['detail.repair.crew_unhired']
    elif crew_on(s):
        crewline = copy['detail.repair.crew_on'].format(parts='已授权' if s['parts'] else '未授权')
    else:
        crewline = copy['detail.repair.crew_off']
    return {'title': copy['detail.repair.title'].format(event=copy['detail.repair.event.' + ev]), 'steps': rows,
            'optionsTitle': copy['detail.repair.options'], 'options': opts, 'crew': crewline, 'footer': copy['detail.repair.quality'],
            'tip': copy['detail.repair.spare_early'] if ev == 'pump' and s['step'] < 2 and not s['spare_issued'] else None}
