# ART-UI-03 (Claude): reference presentation model for the first-flight and approach / docking guide (P0 plan -> P1 formal kit).
# Input: one flight state made of existing runtime fields (FWayfarerFlight local flight, WFTransit stellar transfer, WFGuide sample,
# WFApproach sample, gameplay view / panel / save flags). Output: what the HUD, the main cockpit screen (instrument0), the pilot
# navigation page and the Tab 驾驶要点 card show. Mirrors WFUI225::Read (installed B1); each proposed change G5..G10 / IF-24 is a
# switch in ff_rules.json, so Codex's review only flips switches. Nothing here adds an operation, a key, a reading or a save field.
import math, re, os, json

RULE_IDS = ('G5', 'G6', 'G7', 'G8', 'G9', 'G10', 'IF-24')
INSTALLED = frozenset()                                                  # every switch off = the installed behaviour


def load_rules(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ff_rules.json')):
    """Switches that are on (status proposed / confirmed / amended with on = true). No file: every proposed change on (P0 plan)."""
    if not os.path.isfile(path):
        return frozenset(RULE_IDS)
    return frozenset(r['id'] for r in json.load(open(path, encoding='utf-8'))['rules'] if r['on'])


ACTIVE = load_rules()


def rules_of(r):
    """None / True = the active switches, False = installed, or an explicit set."""
    return ACTIVE if r is None or r is True else INSTALLED if r is False else frozenset(r)

# installed B1 / runtime text (WayfarerInterfaceCopy225.inl "after" column, or the runtime fallback string)
SIT = {'docked': '{port} · 已停靠', 'landed': '{port} · 已着陆', 'manual': '手动驾驶 · {destination}', 'manual_idle': '手动待命 · {destination}', 'braking': '制动中',
       'cruise': '导航接管 · {destination}', 'depart': '自动离站 · {destination}', 'arrive': '进港 · {destination}', 'docking': '自动停靠 · {destination}',
       'landing': '自动着陆 · {destination}', 'takeoff': '自动起飞', 'surface_exit': '地表离场', 'surface_align': '对位进近 · {destination}',
       'quantum_charge': '量子充能 · {destination}', 'quantum_cruise': '量子航行 · {destination}', 'quantum_exit': '量子退出 · {destination}',
       'orbital_depart': '离港爬升', 'orbital_approach': '轨道进近 · {destination}', 'local_ready': '当地进近 · 未停靠', 'rejoin': '返回航路 · 偏离 {offset}',
       'terminal_hold': '航行暂缓 · 终端操作中', 'save_failed': '保存失败 · 航行暂停', 'paused': '航行暂停 · {destination}', 'loading': '{port} · 装卸中',
       'readonly': '只读存档'}
NEXT_B1 = {'sit': '入座驾驶', 'can_leave': '可离座', 'takeover': '导航接管', 'depart': '启航', 'deliver': '卸货结算', 'wait_cargo': '等待装卸完成'}
ALERT_B1 = {'save_failed': '保存失败 · 航行已暂停', 'stellar_save_failed': '保存失败 · 已停在最后确认位置', 'collision_stellar': '前方净空不足 · 已停车',
            'collision_local': '防撞停车', 'surface_blocked': '起降通道受阻 · 已停车', 'ramp': '舷梯收拢中 · 推进锁定', 'readonly': '只读存档 · 进度不保存'}
NOTICE_B1 = {'takeover': '导航接管', 'manual_back': '已切回手动 · C 接管', 'stop': '已制动 · C 继续', 'departing': '已启航 · 到站自动停靠', 'arrived_align': '已抵达 · 自动对位',
             'docked': '已停靠 · 可卸货结算'}
GUIDE = {'climb': '爬升点', 'exit': '离场点', 'align': '对准点', 'berth': '停靠点', 'approach': '进近点', 'rejoin': '返回点', 'quantum_entry': '量子入口',
         'quantum_turn': '转向点', 'quantum_exit': '量子出口'}
INSTR_MODE = {'docked': 'docked', 'landed': 'landed', 'manual': 'manual', 'manual_idle': 'manual_idle', 'braking': 'braking', 'idle': 'idle', 'cruise': 'cruise',
              'depart': 'depart', 'arrive': 'arrive', 'docking': 'docking', 'landing': 'landing', 'takeoff': 'takeoff', 'surface_exit': 'depart', 'surface_align': 'arrive',
              'quantum_charge': 'charge', 'quantum_cruise': 'quantum', 'quantum_exit': 'exit', 'orbital_depart': 'orbital_depart', 'orbital_approach': 'orbital_approach',
              'local_ready': 'local_ready', 'rejoin': 'rejoin', 'terminal_hold': 'terminal_hold', 'save_failed': 'save', 'paused': 'paused', 'readonly': 'readonly'}
STELLAR_RUNNING = ('orbital_depart', 'charge', 'cruise', 'exit', 'orbital_arrive')          # navigation flies; WFTransit sets Speed = 0
ADVICE = {'ramp': '舷梯收拢中 · 推进暂锁定', 'brake_vertical': '先按 X 减速，再垂直升降', 'brake': '接近引导点 · 建议 X 减速', 'turn': '引导点在后方 · 先转向',
          'surface_descend': '尚未着陆 · C 自动下降', 'surface_align': '对准坪心后再降 · C 可接管', 'autodock': '尚未停靠 · C 自动对位', 'takeover': 'C 可接管进近或离场'}
HUD_ADVICE = ('brake', 'brake_vertical', 'turn', 'surface_align')                           # G5: instructions no page button carries
FORBIDDEN = ['燃料', '推力 %', 'kPa', '功率', '油量', '预计到达', 'ETA']


def base(**kw):
    s = {'view': 'seated', 'panel': '', 'tab': False, 'aboard': True, 'paused': False, 'report': False, 'readOnly': False, 'coldFault': False, 'cargoBusy': False, 'block': '',
         'dock': '', 'surfaceDock': False, 'originSurface': False, 'port': '', 'destination': '远望站', 'destSurface': False, 'distance': '直线 15.53 百万 km', 'canTravel': True,
         # local flight (FWayfarerFlight); scene = SceneContext is the origin or the destination port
         'cruise': False, 'docking': False, 'leg': 'transit', 'scene': 'origin', 'speed': 0.0, 'manualThrust': False, 'surfacePhase': '',
         # stellar transfer (WFTransit), None = not in a stellar transfer
         'phase': None, 'running': False, 'eta': None, 'progress': 0.0, 'offset': 0.0,
         # IF-22 inputs: a valid stellar sample, and (optional) Elapsed / P.EscapeSeconds / Route.Duration() in seconds; scene None = unknown SceneContext
         'stellarValid': True, 'elapsed': None, 'escape': None, 'duration': None,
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
    return not s['dock'] and s['phase'] is None and not s['cruise'] and not s['docking'] and not s['saveFailed'] and not s['readOnly'] and s['guide'] is not None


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


def blocked(s):
    """G.Blocked() = Paused || ReportOpen (WayfarerGameplay.h:23)."""
    return s['paused'] or s['report']


def frozen(s):
    """MAIN232 common.priority / E232-FF02: no live flight reading while blocked, a terminal is open, saving failed or the save is read-only."""
    return blocked(s) or bool(s['panel']) or s['saveFailed'] or s['readOnly']


def mode(s):
    """WFUI225::Read ModeId (installed): read-only overrides save failure (WayfarerInterface225.cpp:42)."""
    if s['readOnly']:
        return 'readonly'
    if s['saveFailed']:
        return 'save_failed'
    if docked(s):
        return 'landed' if s['surfaceDock'] else 'docked'
    if blocked(s):                                                       # G.Blocked(): pause menu or report (WayfarerInterface225.cpp:41)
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


def page_button(s, rules=None):
    """WFUI225::Read TravelCaption (WayfarerInterface225.cpp:79, installed) + G8: a surface destination says 自动着陆."""
    R = rules_of(rules)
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
        return 'autoland' if s['destSurface'] and 'G8' in R else 'autodock'
    return 'takeover'


PAGE_CAPTION = {'depart': '启航', 'retry': '重试保存', 'docking': '自动停靠中', 'cruise': '导航接管中', 'autodock': '自动停靠', 'autoland': '自动着陆', 'takeover': '导航接管'}


def hud_next_installed(s):
    """Installed next line: WayfarerClientHUD.cpp:222 hides it in the pilot view while the page is on 航行; otherwise the WFUI225 NextId
    chain (WayfarerInterface225.cpp:66, flight part; stage steps such as 装货 / 卸货结算 come first and are not modelled here)."""
    if pilot(s) or s['panel'] or blocked(s):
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


def hud(s, rules=None):
    """Situation, next (label, key), alert, key strip. G1: the pilot view keeps the installed empty next line except G5 advice."""
    R = rules_of(rules)
    m = mode(s)
    sid = 'loading' if s['cargoBusy'] else 'manual_idle' if m == 'idle' else m          # SituationId (WayfarerInterface225.cpp:46-47)
    sit = SIT.get(sid, '{destination}').format(port=s['port'], destination=s['destination'], offset=fmt_m(s['offset']))
    nxt = hud_next_installed(s)
    a = s['approach']
    owner = None
    # MAIN232 common.priority / E232-FF01: one gate before any driving advice, for every switch setting
    if s['coldFault']:                                                   # the repair next line (IF-18, ART-UI-02 P2) keeps ownership
        nxt, owner = None, 'repair'
    elif s['panel'] or blocked(s):                                       # terminal, pause or report: no next line
        nxt = None
    elif s['saveFailed'] or s['readOnly']:                               # only the save remedy: installed retry_save off the pilot page, else none
        nxt = ('重试保存', None) if s['saveFailed'] and not s['readOnly'] and not pilot(s) else None
    elif 'G7' in R and not pilot(s) and not docked(s):
        nxt = None if auto(s) else (NEXT_B1['sit'], None)                # G7: C needs the seat or the external view; 可离座 is already done
    elif 'G5' in R and pilot(s) and s['stopReason'] == 'collision_stellar':
        nxt = ('先手动避让', None)                                       # the short alert dropped the remedy of the runtime message
    elif 'G5' in R and pilot(s) and a and a.get('adviceId') in HUD_ADVICE:   # G5: the runtime advice, as an ID with a short text
        nxt = NEXT_G5[a['adviceId']]
    owner = owner or ('flight' if nxt else None)
    alert = None
    if s['readOnly']:                                                    # AlertId order: read-only before save failure (WayfarerInterface225.cpp:68)
        alert = ('caution', ALERT_B1['readonly'])
    elif s['saveFailed']:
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
    return {'mode': m, 'situation': sit, 'next': nxt, 'nextOwner': owner, 'alert': alert, 'keys': keys}


SEGMENT = {'orbital_depart': 0, 'charge': 1, 'cruise': 1, 'exit': 1, 'orbital_arrive': 2, 'local_approach_ready': 2}
SEGMENT_IDS = ('depart', 'quantum', 'approach')


def segment(s):
    """IF-22 WFUI225::FSnapshot.Segment (addendum values none / depart / quantum / approach; none = SegmentAvailable false).
    Stellar: Elapsed < EscapeSeconds -> depart, < EscapeSeconds + Route.Duration() -> quantum, else approach (equality enters the later
    segment); without an Elapsed sample the examples give the phase or the segment index. Local, undocked: SceneContext origin port ->
    depart, destination port -> approach; unknown -> none. Docked, no valid transfer or no destination -> none (no fifth segment)."""
    if docked(s) or not s['destination']:
        return 'none'
    if stellar(s):
        if not s['stellarValid']:
            return 'none'
        if s['elapsed'] is not None:
            return 'depart' if s['elapsed'] < s['escape'] else 'quantum' if s['elapsed'] < s['escape'] + s['duration'] else 'approach'
        return SEGMENT_IDS[SEGMENT.get(s['phase'], s.get('segment', 1))]
    return {'origin': 'depart', 'destination': 'approach'}.get(s['scene'], 'none')


def legs(s, rules=None):
    """Instrument leg 离港 / 量子 / 进近. Installed rule (WayfarerInstrument225): InDepart ? 0 : (Quantum || Phase == transit ? 1 : 2), so a
    manual, rejoin or terminal-held transfer shows 进近 wherever it is, and local flight on Leg transit shows 量子. G9 (IF-22): the
    segment of the transfer's elapsed time; local flight by SceneContext (origin port 离港, destination port 进近)."""
    if 'G9' in rules_of(rules):                                          # None = segment none: no box lit
        sg = segment(s)
        return None if sg == 'none' else SEGMENT_IDS.index(sg)
    if not stellar(s):
        return 0 if s['leg'] == 'depart' or mode(s) in ('takeoff', 'surface_exit') else 1 if s['leg'] == 'transit' else 2
    quantum = s['running'] and s['phase'] in ('charge', 'cruise', 'exit') and not s['panel'] and not blocked(s)
    return 0 if s['phase'] == 'orbital_depart' else 1 if quantum else 2


def instrument(s, rules=None):
    """instrument0 in the B1 widget format. rules=False / INSTALLED draws what is installed now (G6 / G9 / G10 comparison)."""
    R = rules_of(rules); g6 = 'G6' in R
    m = mode(s)
    d = {'mode': INSTR_MODE.get(m, 'manual'), 'destination': s['destination'], 'destType': '地表港' if s['destSurface'] else '空间站', 'distance': s['distance'],
         'leg': ['离港', '量子', '进近'], 'legIndex': legs(s, R), 'limit': 180, 'pitch': s['pitch'], 'landed': s['surfaceDock']}
    if docked(s):
        d['mode'] = 'landed' if s['surfaceDock'] else 'docked'
        return d
    held = stellar(s) and s['running'] and bool(s['panel'] or blocked(s))   # installed: Eta is not assigned while blocked or a terminal is open
    still = 'G10' in R and frozen(s)                                       # G10 / E232-FF02: no live reading while paused, held or failed
    running = stellar(s) and s['running'] and s['phase'] in STELLAR_RUNNING and not held and not still
    rejoin = g6 and stellar(s) and s['running'] and s['phase'] == 'rejoin' and not held and not still
    if still:                                                            # — and no countdown, progress or rejoin figure; never 0 posing as a speed
        d['speed'] = None
    elif running and (g6 or s['phase'] in ('charge', 'cruise', 'exit')):
        d['eta'] = s['eta']; d['progress'] = s['progress']; d['etaLabel'] = '全程' if g6 else '量子段'
    elif rejoin:                                                         # G6: WFTransit flies back with Speed 0 (WayfarerStellarTransit.cpp:66)
        d['bigOffset'] = fmt_m(s['offset'])
    else:
        d['speed'] = round(s['speed'])
    if s['guide']:
        k, dist, r, u = s['guide']
        d['guide'] = [GUIDE.get(k, '引导点'), dist, r, u]
    a = s['approach']
    if a and not auto(s) and not still:                                  # brake and berth offsets are live readings too
        d['brake'] = fmt_m(a['brake'])
        if a.get('nearPort'):
            dy, dx = a['berth']
            d['berth'] = ['%+d m' % dy, '%d m' % abs(dx), 0, 0]
    if s['offset'] > .01 and not rejoin and not still:
        d['offset'] = fmt_m(s['offset'])
    return d


def page(s, rules=None):
    """Pilot navigation page (B1 page_route format) - commands only."""
    b = page_button(s, rules)
    return {'mode': None if docked(s) else 'pilot', 'destination': s['destination'], 'button': b, 'caption': PAGE_CAPTION[b],
            'buttonEnabled': b not in ('docking', 'cruise') and not (docked(s) and (s['cargoBusy'] or not s['canTravel'])), 'stop': not docked(s),
            'view': 'pilot_external' if s['view'] == 'external' else 'pilot_seated', 'visible': pilot(s)}


# IF-23 WFFlightGuidance::Keys(view): the bindings of MAIN232 IF-23 (WayfarerCharacter.cpp SetupPlayerInputComponent, WayfarerGameRuntime.cpp
# Tick). actionId, keys, label (copy detail.flight.guide.key.<actionId>), contexts. Flight input needs the seat or the external view.
KEYS = [('travel', ['C', 'R'], '导航接管', ('seated', 'external')), ('stop', ['X'], '制动', ('seated', 'external')),
        ('thrust', ['W', 'S'], '推力', ('seated', 'external')), ('yaw', ['A', 'D'], '转向', ('seated', 'external')),
        ('pitch', ['Up', 'Down'], '俯仰', ('seated', 'external')), ('vertical', ['Space', 'LeftControl'], '升降', ('seated', 'external')),
        ('view', ['V'], '切换视角', ('walking', 'seated', 'external')), ('details', ['Tab'], '详情', ('walking', 'seated', 'external')),
        ('map', ['M'], '导览', ('walking',))]
KEY_GLYPH = {'Up': '↑', 'Down': '↓', 'Space': '空格', 'LeftControl': 'Ctrl'}
KEY_LINES = [['travel', 'stop'], ['thrust', 'yaw', 'pitch'], ['vertical', 'view']]   # how the card joins rows into lines (layout.json keyLines)


def key_rows(view):
    """Rows usable in this view; an unknown view returns none (addendum IF-23)."""
    return [r for r in KEYS if view in r[3]]


def key_text(row):
    keys = row[1][:1] if row[0] == 'travel' else row[1]                  # C primary; the R alias takes no second row
    return (' / ' if row[0] == 'vertical' else ' ').join(KEY_GLYPH.get(k, k) for k in keys) + ' ' + row[2]


def card_key_lines(view):
    ids = {r[0] for r in key_rows(view)}
    return [' · '.join(key_text(r) for r in KEYS if r[0] in line and r[0] in ids) for line in KEY_LINES if ids & set(line)]


STEP_IDS = ('depart', 'quantum', 'approach', 'dock')


def card(s, rules=None):
    """Tab 驾驶要点 (G2, IF-24 WFFlightGuidance::Read(G).Card): the chain of this trip from the IF-22 segment, the IF-23 rows usable in
    this view, and one fact; no buttons, no completion record."""
    sg = segment(s)
    li = SEGMENT_IDS.index(sg) if sg != 'none' else -1
    if not docked(s) and mode(s) in ('docking', 'landing', 'local_ready') or (s['approach'] or {}).get('adviceId') in ('autodock', 'surface_descend'):
        li = 3
    surface_origin = s['surfaceDock'] or s['originSurface']
    steps = [('离港', 'C 自动离站；或手动飞离 350 m' if not surface_origin else 'C 自动起飞；或手动升 120 m、离 350 m'), ('量子', '充能 · 航行 · 退出，可离座'),
             ('进近', '导航进港；或手动减速接近'), ('停靠' if not s['destSurface'] else '着陆', '按 C 自动进港、对位停靠' if not s['destSurface'] else '按 C 自动对准坪心、下降')]
    rows = [(n, t, 'done' if i < li else 'current' if i == li else 'todo') for i, (n, t) in enumerate(steps)]
    return {'title': '驾驶要点 · %s' % s['destination'], 'rows': rows, 'recommend': '首航建议：按 C，导航全程接管',
            'keys': card_key_lines(s['view']), 'note': '推力或转向即切回手动；再按 C 从当前位置继续',
            'fact': '本程量子约 %d 秒 · 离港与进近另计' % s['quantumSeconds'] if s['quantumSeconds'] else None,
            # IF-24 field shape (addendum fieldDefinitions detail.flight.guide.card)
            'data': {'titleCopyId': 'detail.flight.guide.title', 'destination': s['destination'],
                     'steps': [{'id': i, 'status': r[2]} for i, r in zip(STEP_IDS, rows)], 'keyRows': [r[0] for r in key_rows(s['view'])],
                     'recommendCopyId': 'detail.flight.guide.recommend', 'noteCopyId': 'detail.flight.guide.manual_note',
                     'quantumSeconds': s['quantumSeconds'] or None}}


TOAST = {'depart': NOTICE_B1['departing'], 'takeover': NOTICE_B1['takeover'], 'manual_back': NOTICE_B1['manual_back'], 'braked': NOTICE_B1['stop'],
         'arrived_align': NOTICE_B1['arrived_align'], 'docked': NOTICE_B1['docked'], 'cargo_busy': '装卸中 · 稍候', 'loaded': '已载入 · {situation}'}


def toast(key, s, rules=None):
    """Notice text; notice.loaded carries the real situation after loading (WayfarerGameplay.cpp:29)."""
    return TOAST[key].format(situation=hud(s, rules)['situation']) if key else None
