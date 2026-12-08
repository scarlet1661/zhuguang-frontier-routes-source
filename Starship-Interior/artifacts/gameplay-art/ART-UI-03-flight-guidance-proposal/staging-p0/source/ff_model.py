# ART-UI-03-P0 (Claude): reference presentation model for the first-flight and approach / docking guide.
# Input: one flight state made of existing runtime fields (FWayfarerFlight local flight, WFTransit stellar transfer, WFGuide sample,
# WFApproach sample, gameplay view / panel / save flags). Output: what the HUD, the main cockpit screen (instrument0), the pilot
# navigation page and the Tab 驾驶要点 card show. Mirrors WFUI225::Read (installed B1) and marks the proposed changes (G5..G10).
# Nothing here adds an operation, a key, a reading or a save field.
import math, re

# installed B1 / runtime text (WayfarerInterfaceCopy225.inl "after" column, or the runtime fallback string)
SIT = {'docked': '{port} · 已停靠', 'landed': '{port} · 已着陆', 'manual': '手动驾驶 · {destination}', 'manual_idle': '手动待命 · {destination}', 'braking': '制动中',
       'cruise': '导航接管 · {destination}', 'depart': '自动离站 · {destination}', 'arrive': '进港 · {destination}', 'docking': '自动停靠 · {destination}',
       'landing': '自动着陆 · {destination}', 'takeoff': '自动起飞', 'surface_exit': '地表离场', 'surface_align': '对位进近 · {destination}',
       'quantum_charge': '量子充能 · {destination}', 'quantum_cruise': '量子航行 · {destination}', 'quantum_exit': '量子退出 · {destination}',
       'orbital_depart': '离港爬升', 'orbital_approach': '轨道进近 · {destination}', 'local_ready': '当地进近 · 未停靠', 'rejoin': '返回航路 · 偏离 {offset}',
       'terminal_hold': '航行暂缓 · 终端操作中', 'save_failed': '保存失败 · 航行暂停', 'paused': '航行暂停 · {destination}', 'loading': '{port} · 装卸中'}
NEXT_B1 = {'sit': '入座驾驶', 'can_leave': '可离座', 'takeover': '导航接管', 'depart': '启航', 'deliver': '卸货结算', 'wait_cargo': '等待装卸完成'}
ALERT_B1 = {'save_failed': '保存失败 · 航行已暂停', 'stellar_save_failed': '保存失败 · 已停在最后确认位置', 'collision_stellar': '前方净空不足 · 已停车',
            'collision_local': '防撞停车', 'surface_blocked': '起降通道受阻 · 已停车', 'ramp': '舷梯收拢中 · 推进锁定'}
NOTICE_B1 = {'takeover': '导航接管', 'manual_back': '已切回手动 · C 接管', 'stop': '已制动 · C 继续', 'departing': '已启航 · 到站自动停靠', 'arrived_align': '已抵达 · 自动对位',
             'docked': '已停靠 · 可卸货结算'}
GUIDE = {'climb': '爬升点', 'exit': '离场点', 'align': '对准点', 'berth': '停靠点', 'approach': '进近点', 'rejoin': '返回点', 'quantum_entry': '量子入口',
         'quantum_turn': '转向点', 'quantum_exit': '量子出口'}
INSTR_MODE = {'docked': 'docked', 'landed': 'landed', 'manual': 'manual', 'manual_idle': 'manual_idle', 'braking': 'braking', 'idle': 'idle', 'cruise': 'cruise',
              'depart': 'depart', 'arrive': 'arrive', 'docking': 'docking', 'landing': 'landing', 'takeoff': 'takeoff', 'surface_exit': 'depart', 'surface_align': 'arrive',
              'quantum_charge': 'charge', 'quantum_cruise': 'quantum', 'quantum_exit': 'exit', 'orbital_depart': 'orbital_depart', 'orbital_approach': 'orbital_approach',
              'local_ready': 'local_ready', 'rejoin': 'rejoin', 'terminal_hold': 'terminal_hold', 'save_failed': 'save', 'paused': 'paused'}
STELLAR_RUNNING = ('orbital_depart', 'charge', 'cruise', 'exit', 'orbital_arrive')          # navigation flies; WFTransit sets Speed = 0
ADVICE = {'ramp': '舷梯收拢中 · 推进暂锁定', 'brake_vertical': '先按 X 减速，再垂直升降', 'brake': '接近引导点 · 建议 X 减速', 'turn': '引导点在后方 · 先转向',
          'surface_descend': '尚未着陆 · C 自动下降', 'surface_align': '对准坪心后再降 · C 可接管', 'autodock': '尚未停靠 · C 自动对位', 'takeover': 'C 可接管进近或离场'}
HUD_ADVICE = ('brake', 'brake_vertical', 'turn', 'surface_align')                           # G5: instructions no page button carries
FORBIDDEN = ['燃料', '推力 %', 'kPa', '功率', '油量', '预计到达', 'ETA']


def base(**kw):
    s = {'view': 'seated', 'panel': '', 'tab': False, 'aboard': True, 'paused': False, 'cargoBusy': False, 'block': '',
         'dock': '', 'surfaceDock': False, 'originSurface': False, 'port': '', 'destination': '远望站', 'destSurface': False, 'distance': '直线 15.53 百万 km', 'canTravel': True,
         # local flight (FWayfarerFlight); scene = SceneContext is the origin or the destination port
         'cruise': False, 'docking': False, 'leg': 'transit', 'scene': 'origin', 'speed': 0.0, 'manualThrust': False, 'surfacePhase': '',
         # stellar transfer (WFTransit), None = not in a stellar transfer
         'phase': None, 'running': False, 'eta': None, 'progress': 0.0, 'offset': 0.0,
         # samples: guide = (kind, distance text, right deg, up deg); near = (port 'origin' / 'destination', (height m, lateral m), berth distance m)
         'guide': None, 'near': None, 'approach': None,
         'stopReason': '', 'rampLocked': False, 'saveFailed': False, 'quantumSeconds': 77, 'pitch': 0}
    s.update(kw)
    if s['approach'] is None and approach_valid(s):
        v = s['speed']; n = s['near']
        a = {'brake': v * v / 40., 'nearPort': n is not None, 'port': n[0] if n else '', 'berth': n[1] if n else None, 'berthDist': n[2] if n else None}
        a['adviceId'] = advice(s, a)
        s['approach'] = a
    return s


def fmt_m(x):
    """WFUI225::Metres (WayfarerInterface225.cpp:19)."""
    return '%.1f km' % (x / 1000.) if x >= 10000 else '%.0f m' % x


def metres(t):
    m = re.search(r'([\d.]+)\s*(km|m)\b', t)
    return float(m.group(1)) * (1000. if m.group(2) == 'km' else 1.)


def approach_valid(s):
    """WFApproach::Read returns a valid sample only for undocked local flight that navigation is not flying."""
    return not s['dock'] and s['phase'] is None and not s['cruise'] and not s['docking'] and not s['saveFailed'] and s['guide'] is not None


def advice(s, a):
    """WFApproach::Read advice order (WayfarerApproachFeedback.cpp:27-33), as an ID (IF-21)."""
    kind, dist, right, up = s['guide']; v = s['speed']; dest = a['nearPort'] and a['port'] == 'destination'
    if s['rampLocked']:
        return 'ramp'
    if v > 1 and abs(up) > 60:
        return 'brake_vertical'
    if v > 1 and math.cos(math.radians(right)) * math.cos(math.radians(up)) > .5 and a['brake'] >= metres(dist):
        return 'brake'
    if abs(right) > 90 and abs(up) < 60:
        return 'turn'
    if dest and s['destSurface']:
        return 'surface_descend' if kind == 'berth' else 'surface_align'
    if dest and a['berthDist'] < 132:
        return 'autodock'
    return 'takeover'


def docked(s):
    return bool(s['dock'])


def stellar(s):
    return s['phase'] is not None


def auto(s):
    return (stellar(s) and s['running']) or (not stellar(s) and (s['cruise'] or s['docking']))


def pilot(s):
    return s['view'] in ('seated', 'external')


def mode(s):
    """WFUI225::Read ModeId (installed)."""
    if s['saveFailed']:
        return 'save_failed'
    if docked(s):
        return 'landed' if s['surfaceDock'] else 'docked'
    if s['paused']:                                                      # G.Blocked(): pause menu or report (WayfarerInterface225.cpp:41)
        return 'paused'
    if s['panel']:
        return 'terminal_hold'
    if stellar(s):
        if not s['running']:
            return 'manual' if s['speed'] > .01 else 'manual_idle'
        return {'cruise': 'quantum_cruise', 'charge': 'quantum_charge', 'exit': 'quantum_exit', 'orbital_arrive': 'orbital_approach',
                'local_approach_ready': 'local_ready'}.get(s['phase'], s['phase'])
    if s['cruise'] and s['surfacePhase']:
        return {'climb': 'takeoff', 'exit': 'surface_exit', 'descend': 'landing'}.get(s['surfacePhase'], 'surface_align')
    if s['docking']:
        return 'docking'
    if s['cruise']:
        return {'depart': 'depart', 'arrive': 'arrive'}.get(s['leg'], 'cruise')
    return 'manual' if s['manualThrust'] else 'braking' if s['speed'] > .5 else 'idle'


def page_button(s, proposed=True):
    """WFUI225::Read TravelCaption (WayfarerInterface225.cpp:79, installed) + G8: a surface destination says 自动着陆."""
    if s['saveFailed']:
        return 'retry'
    if s['docking']:
        return 'docking'
    if auto(s):
        return 'cruise'
    if docked(s):
        return 'depart'
    a = s['approach']
    if a and a.get('nearPort') and a.get('port') == 'destination':
        return 'autoland' if s['destSurface'] and proposed else 'autodock'
    return 'takeover'


PAGE_CAPTION = {'depart': '启航', 'retry': '重试保存', 'docking': '自动停靠中', 'cruise': '导航接管中', 'autodock': '自动停靠', 'autoland': '自动着陆', 'takeover': '导航接管'}


def hud_next_installed(s):
    """Installed next line: WayfarerClientHUD.cpp:222 hides it in the pilot view while the page is on 航行; otherwise the WFUI225 NextId
    chain (WayfarerInterface225.cpp:66, flight part; stage steps such as 装货 / 卸货结算 come first and are not modelled here)."""
    if pilot(s) or s['panel'] or s['paused']:
        return None
    if s['saveFailed']:
        return ('重试保存', None)
    if s['cargoBusy']:
        return (NEXT_B1['wait_cargo'], None)
    if auto(s):
        return (NEXT_B1['can_leave'], None)
    if not docked(s):
        return (NEXT_B1['takeover'], None)
    return (NEXT_B1['sit'], None) if s['canTravel'] else None


NEXT_G5 = {'brake': ('减速 · 快到引导点', 'X'), 'brake_vertical': ('先减速 · 再升降', 'X'), 'turn': ('先转向 · 引导点在后方', None),
           'surface_align': ('先对准坪心 · 再下降', None)}


def hud(s):
    """Situation, next (label, key), alert, key strip. G1: the pilot view keeps the installed empty next line except G5 advice."""
    m = mode(s)
    sid = 'loading' if s['cargoBusy'] else 'manual_idle' if m == 'idle' else m          # SituationId (WayfarerInterface225.cpp:46-47)
    sit = SIT.get(sid, '{destination}').format(port=s['port'], destination=s['destination'], offset=fmt_m(s['offset']))
    nxt = hud_next_installed(s)
    a = s['approach']
    if not pilot(s) and not s['panel'] and not s['paused'] and not s['saveFailed'] and not docked(s):
        nxt = None if auto(s) else (NEXT_B1['sit'], None)                # G7: C needs the seat or the external view; 可离座 is already done
    elif pilot(s) and not s['paused'] and s['stopReason'] == 'collision_stellar':
        nxt = ('先手动避让', None)                                       # the short alert dropped the remedy of the runtime message
    elif pilot(s) and not s['paused'] and a and a.get('adviceId') in HUD_ADVICE:   # G5: the runtime advice, as an ID with a short text
        nxt = NEXT_G5[a['adviceId']]
    alert = None
    if s['saveFailed']:
        alert = ('fault', ALERT_B1['stellar_save_failed' if stellar(s) else 'save_failed'])
    elif s['stopReason']:
        alert = ('fault' if s['stopReason'] != 'surface_blocked' else 'caution', ALERT_B1[s['stopReason']])
    elif s['rampLocked'] and not docked(s):
        alert = ('caution', ALERT_B1['ramp'])
    if not pilot(s):                                                     # WayfarerClientHUD.cpp:242, unchanged
        keys = [('M', '导览'), ('Tab', '详情')]
    elif docked(s):
        keys = [('Tab', '详情')]
    else:
        keys = [('C', '接管'), ('X', '制动'), ('Tab', '详情')]
    return {'mode': m, 'situation': sit, 'next': nxt, 'alert': alert, 'keys': keys}


SEGMENT = {'orbital_depart': 0, 'charge': 1, 'cruise': 1, 'exit': 1, 'orbital_arrive': 2, 'local_approach_ready': 2}


def legs(s, proposed=True):
    """Instrument leg 离港 / 量子 / 进近. Installed rule (WayfarerInstrument225): InDepart ? 0 : (Quantum || Phase == transit ? 1 : 2), so a
    manual, rejoin or terminal-held transfer shows 进近 wherever it is, and local flight on Leg transit shows 量子. Proposed (IF-22): the
    segment of the transfer's elapsed time; local flight by SceneContext (origin port 离港, destination port 进近)."""
    if not stellar(s):
        if proposed:
            return 0 if s['scene'] == 'origin' else 2
        return 0 if s['leg'] == 'depart' or mode(s) in ('takeoff', 'surface_exit') else 1 if s['leg'] == 'transit' else 2
    if proposed:
        return SEGMENT.get(s['phase'], s.get('segment', 1))
    quantum = s['running'] and s['phase'] in ('charge', 'cruise', 'exit') and not s['panel'] and not s['paused']
    return 0 if s['phase'] == 'orbital_depart' else 1 if quantum else 2


def instrument(s, proposed=True):
    """instrument0 in the B1 widget format. proposed=False draws what is installed now (G6 comparison)."""
    m = mode(s)
    d = {'mode': INSTR_MODE.get(m, 'manual'), 'destination': s['destination'], 'destType': '地表港' if s['destSurface'] else '空间站', 'distance': s['distance'],
         'leg': ['离港', '量子', '进近'], 'legIndex': legs(s, proposed), 'limit': 180, 'pitch': s['pitch'], 'landed': s['surfaceDock']}
    if docked(s):
        d['mode'] = 'landed' if s['surfaceDock'] else 'docked'
        return d
    held = stellar(s) and s['running'] and bool(s['panel'] or s['paused'])   # Eta is not assigned while blocked or a terminal is open
    running = stellar(s) and s['running'] and s['phase'] in STELLAR_RUNNING and not held
    rejoin = proposed and stellar(s) and s['running'] and s['phase'] == 'rejoin' and not held
    if running and (proposed or s['phase'] in ('charge', 'cruise', 'exit')):
        d['eta'] = s['eta']; d['progress'] = s['progress']; d['etaLabel'] = '全程' if proposed else '量子段'
    elif rejoin:                                                         # G6: WFTransit flies back with Speed 0 (WayfarerStellarTransit.cpp:66)
        d['bigOffset'] = fmt_m(s['offset'])
    elif held and proposed:                                              # G10: navigation holds the ship, no real reading - show —, not 0 m/s
        d['speed'] = None
    else:
        d['speed'] = round(s['speed'])
    if s['guide']:
        k, dist, r, u = s['guide']
        d['guide'] = [GUIDE.get(k, '引导点'), dist, r, u]
    a = s['approach']
    if a and not auto(s):
        d['brake'] = fmt_m(a['brake'])
        if a.get('nearPort'):
            dy, dx = a['berth']
            d['berth'] = ['%+d m' % dy, '%d m' % abs(dx), 0, 0]
    if s['offset'] > .01 and not rejoin:
        d['offset'] = fmt_m(s['offset'])
    return d


def page(s):
    """Pilot navigation page (B1 page_route format) - commands only."""
    return {'mode': None if docked(s) else 'pilot', 'destination': s['destination'], 'button': page_button(s), 'caption': PAGE_CAPTION[page_button(s)],
            'buttonEnabled': page_button(s) not in ('docking', 'cruise') and not (docked(s) and (s['cargoBusy'] or not s['canTravel'])), 'stop': not docked(s), 'view': 'pilot_external' if s['view'] == 'external' else 'pilot_seated',
            'visible': pilot(s)}


def card(s):
    """Tab 驾驶要点 (G2, IF-24): the chain of this trip, what to press, and one fact; no buttons."""
    li = legs(s) if not docked(s) else -1
    if not docked(s) and mode(s) in ('docking', 'landing', 'local_ready') or (s['approach'] or {}).get('adviceId') in ('autodock', 'surface_descend'):
        li = 3
    surface_origin = s['surfaceDock'] or s['originSurface']
    steps = [('离港', 'C 自动离站；或手动飞离 350 m' if not surface_origin else 'C 自动起飞；或手动升 120 m、离 350 m'), ('量子', '充能 · 航行 · 退出，可离座'),
             ('进近', '导航进港；或手动减速接近'), ('停靠' if not s['destSurface'] else '着陆', '按 C 自动进港、对位停靠' if not s['destSurface'] else '按 C 自动对准坪心、下降')]
    rows = [(n, t, 'done' if i < li else 'current' if i == li else 'todo') for i, (n, t) in enumerate(steps)]
    return {'title': '驾驶要点 · %s' % s['destination'], 'rows': rows, 'recommend': '首航建议：按 C，导航全程接管',
            'keys': ['C 导航接管 · X 制动', 'W S 推力 · A D 转向 · ↑ ↓ 俯仰', '空格 / Ctrl 升降 · V 切换视角'],
            'note': '推力或转向即切回手动；再按 C 从当前位置继续',
            'fact': '本程量子约 %d 秒 · 离港与进近另计' % s['quantumSeconds'] if s['quantumSeconds'] else None}


TOAST = {'depart': NOTICE_B1['departing'], 'takeover': NOTICE_B1['takeover'], 'manual_back': NOTICE_B1['manual_back'], 'braked': NOTICE_B1['stop'],
         'arrived_align': NOTICE_B1['arrived_align'], 'docked': NOTICE_B1['docked'], 'cargo_busy': '装卸中 · 稍候', 'loaded': '已载入 · {situation}'}


def toast(key, s):
    """Notice text; notice.loaded carries the real situation after loading (WayfarerGameplay.cpp:29)."""
    return TOAST[key].format(situation=hud(s)['situation']) if key else None
