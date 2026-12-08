# ART-UI-03 (Claude): first-flight and approach / docking guide. P0 (frozen plan) outputs plus the P1 formal-kit outputs: per-state
# editable SVG components for each surface at 1080p and 720p, layout.json and the binding slots (data/bindings-draft.json until
# Codex's contract fills every pending field). Every visible line comes from ff_model.py with the switches in ff_rules.json, and
# ff_copy.json. Backgrounds are the B1 Shipping captures (read only) with the old HUD filled from surrounding pixels; the main
# instrument is projected onto its screen in seated views (B1 seat camera). Widgets reuse the B1 code copied into this kit (ui_*.py).
# Usage: python ff_build.py <source dir> <out dir> <游戏 root>
import sys, os, json, csv, shutil, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import ui_dl as D, ui_common as U, ui_screens as S, ui_hud as Hd, ff_model as FM

FONT = Hd.FONT
CAPTION = 'CPU 合成设计图（非实机验收）'
RTDIR = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
EVID = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/20261027-142454-49799b52/'
SHOTS = {'external-landed': EVID + 'stellar-11-05.png', 'seated-quantum': EVID + 'stellar-11-01.png', 'external-manual': EVID + 'stellar-11-04.png',
         'seated-approach': EVID + 'stellar-11-02.png'}
OLD_HUD = {'external-landed': (198, 981, True), 'seated-quantum': (313, 441, True), 'external-manual': (313, 441, True),
           'seated-approach': (313, 441, True)}                         # B1 ui_build.py measurements (card bottom, page bottom, toast)
F1080 = 960 / math.tan(math.radians(38))
BLOCK = {'loading': '未装货', 'deliver': '先卸货', 'cargo': '装卸中'}       # page.route.block.* (WayfarerInterfaceCopy225.inl)


def block_of(s):
    """R.Block order (WayfarerInterface225.cpp:77): cargo busy before the stage reasons."""
    return 'cargo' if s['cargoBusy'] else s['block'] or 'loading'


def background(root, key):
    im = Image.open(os.path.join(root, SHOTS[key])).convert('RGB')
    card, pg, toast = OLD_HUD[key]
    m = Image.new('L', im.size, 0); d = ImageDraw.Draw(m)
    for r in [(24, 24, 400, card + 8)] + ([(1500, 24, 1896, pg + 8)] if pg else []) + ([(620, 936, 1300, 1004)] if toast else []) + [(480, 1000, 1440, 1056)]:
        d.rectangle(r, fill=255)
    return D.inpaint(im, m)


def project(spec, P):
    eye = np.array(spec['seat']['eyeCm'], float); d = np.array(P, float) - eye
    return (960 + F1080 * d[1] / d[0], 540 - F1080 * d[2] / d[0])


def screen_quad(spec):
    sc = spec['screens']['instrument0']
    c = np.array(sc['position']); up = np.array(sc['up']); right = np.array([0, 1.0, 0]); w, h = sc['widthCm'], sc['heightCm']
    return [project(spec, c - right * w / 2 + up * h / 2), project(spec, c + right * w / 2 + up * h / 2),
            project(spec, c + right * w / 2 - up * h / 2), project(spec, c - right * w / 2 - up * h / 2)]


def warp_screen(bg, screen_img, quad):
    W, H = screen_img.size
    A, b = [], []
    for (x, y), (u, v) in zip(quad, [(0, 0), (W, 0), (W, H), (0, H)]):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    coeffs = np.linalg.solve(np.array(A, float), np.array(b, float))
    layer = screen_img.transform(bg.size, Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC, fillcolor=(0, 0, 0, 0))
    m = Image.new('L', bg.size, 0); ImageDraw.Draw(m).polygon(quad, fill=255)
    a = np.asarray(layer).copy(); a[..., 3] = np.minimum(a[..., 3], np.asarray(m))
    out = bg.convert('RGBA'); out.alpha_composite(Image.fromarray(a, 'RGBA'))
    return out


def card_on(s):
    """IF-24: the 驾驶要点 card heads Tab 详情 for a trip that is set (pilot view at the berth, or after leaving it). The installed detail
    stays when walking at the berth, after arrival (destination = this port), with a terminal open, paused, and when saving failed."""
    if 'IF-24' not in FM.ACTIVE or s['coldFault'] or FM.frozen(s):          # repair card first; terminal / pause / report / save failure / read-only
        return False
    if not s['destination']:                                             # addendum IF-24: a valid trip only
        return False
    if FM.docked(s):
        return FM.pilot(s) and s['port'] != s['destination']
    return True


# ------------------------------------------------------------------ components
def nav_page_dl(C, x, y, s):
    """Pilot navigation page: destination and commands only (B1 page shape; captions per ff_model.page_button)."""
    p = FM.page(s); w = 380; pad = 14; dl = []
    yy = y + pad; tw = (w - 2 * pad - 8) / 3
    for i, (tid, name) in enumerate(Hd.TABS):
        tx = x + pad + (i % 3) * (tw + 4); ty = yy + (i // 3) * 44; sel = tid == 'route'
        dl.append(D.rect(tx, ty, tx + tw, ty + 40, fill=C.c('bg.raised') if not sel else '#22414A', stroke=C.c('stroke.soft'), width=1, cut=4))
        if sel:
            dl.append(D.rect(tx + 6, ty + 36, tx + tw - 6, ty + 39, fill=C.c('accent.teal')))
        ix = tx + (tw - 24 - D.text_w(name, 'medium', 15 * FONT)) / 2
        dl.append(D.image(ix, ty + 11, ix + 18, ty + 29, C.icons[Hd.TAB_ICON[tid]], tint=C.c('text.primary') if sel else C.c('text.secondary')))
        dl.append(D.text(ix + 24, ty + 20, name, 15 * FONT, C.c('text.primary') if sel else C.c('text.secondary'), 'medium'))
    yy += 102
    dl.append(D.text(x + pad, yy + 8, '目的地', 13 * FONT, C.c('text.secondary'), 'regular')); yy += 20
    dl.append(D.text(x + pad, yy + 16, s['destination'], 22 * FONT, C.c('text.primary'), 'medium', field='nd.destination')); yy += 40
    bw = w - 2 * pad
    if FM.docked(s):
        r = [x + pad, yy, x + w - pad, yy + 42]
        dl += [D.rect(*r, fill='#1F3A42', stroke=C.c('accent.teal'), width=1.5, cut=4), D.rect(r[0], yy + 6, r[0] + 3, yy + 36, fill=C.c('accent.teal')),
               D.text(r[0] + 14, yy + 21, s['destination'], 17 * FONT, C.c('text.primary'), 'medium'),
               D.text(r[2] - 12, yy + 21, '%s · 量子 %d 秒' % ('地表港' if s['destSurface'] else '空间站', s['quantumSeconds']), 13 * FONT, C.c('text.secondary'), 'regular', anchor='r',
                      field='page.route.list')]
        yy += 54
        if s['cargoBusy'] or not s['canTravel']:
            ch, cw = S.chip(C, x + pad, yy, 30, BLOCK[block_of(s)], 'caution', 13 * FONT, icon='warning'); dl += ch; yy += 44
    on = p['buttonEnabled']
    dl += Hd.button(C, x + pad, yy, bw, 46, p['caption'], 'C' if on else None, primary=on, disabled=not on); yy += 54
    half = (bw - 8) / 2
    if p['stop']:
        dl += Hd.button(C, x + pad, yy, half, 40, '制动', 'X', disabled=s['saveFailed'])
        dl += Hd.button(C, x + pad + half + 8, yy, half, 40, '进入船内' if s['view'] == 'external' else '离座', 'E')
    else:
        dl += Hd.button(C, x + pad, yy, bw, 40, '进入船内' if s['view'] == 'external' else '离座', 'E')
    yy += 48
    h = yy - y + pad - 8
    return Hd.panel(C, x, y, x + w, y + h) + dl, [x, y, x + w, y + h]


CARD_W, CARD_PAD, CARD_STEP_X = 480, 20, 80                             # step text column; ff_check fits every line inside the card
CARD_PT = {'title': 20, 'leg': 15, 'step': 14, 'recommend': 15, 'keys': 14, 'note': 14, 'fact': 14, 'close': 14}   # Slate pt; 14 pt = 12.4 px at 720p
CARD_KEYCAP_PX = 18                                                      # 12 px at 720p (P2 floor for keycaps)


def card_dl(C, x, y0, s):
    """Tab 详情 top block: 驾驶要点 (B1 detail overlay style, 480 wide)."""
    c = FM.card(s); w = CARD_W; pad = CARD_PAD; P = {k: v * FONT for k, v in CARD_PT.items()}; dl = []; y = y0 + pad
    dl.append(D.text(x + pad, y + 14, c['title'], P['title'], C.c('text.primary'), 'bold', field='detail.flight.guide.title'))
    cw = D.text_w('关闭', 'regular', P['close'])
    dl += S.keycap(C, x + w - pad - cw - 8 - 44, y + 2, 24, 'Tab', CARD_KEYCAP_PX) + [D.text(x + w - pad, y + 14, '关闭', P['close'], C.c('text.secondary'), 'regular', anchor='r')]
    y += 46
    for name, text, st in c['rows']:
        yy = y + 14
        if st == 'done':
            dl.append(D.image(x + pad, yy - 10, x + pad + 20, yy + 10, C.icons['ok'], tint=C.c('state.ok')))
        elif st == 'current':
            dl.append(D.poly([(x + pad + 3, yy - 9), (x + pad + 19, yy), (x + pad + 3, yy + 9)], fill=C.c('accent.teal')))
        else:
            dl.append(D.rect(x + pad + 4, yy - 6, x + pad + 16, yy + 6, stroke=C.c('text.disabled'), width=1.5))
        col = C.c('text.disabled') if st == 'done' else C.c('accent.teal') if st == 'current' else C.c('text.primary')
        dl.append(D.text(x + pad + 30, yy, name, P['leg'], col, 'medium', field='detail.flight.guide.leg'))
        dl.append(D.text(x + pad + CARD_STEP_X, yy, text, P['step'], C.c('text.secondary') if st != 'current' else C.c('text.primary'), 'regular', field='detail.flight.guide.step'))
        y += 32
    y += 6; dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 14
    dl.append(D.text(x + pad, y + 10, c['recommend'], P['recommend'], C.c('accent.teal'), 'medium', field='detail.flight.guide.recommend')); y += 34
    for k in c['keys']:
        dl.append(D.text(x + pad, y + 10, k, P['keys'], C.c('text.primary'), 'regular', field='detail.flight.guide.keys')); y += 28
    dl.append(D.text(x + pad, y + 10, c['note'], P['note'], C.c('text.secondary'), 'regular', field='detail.flight.guide.manual_note')); y += 28
    if c['fact']:
        dl.append(D.line(x + pad, y, x + w - pad, y, C.c('stroke.soft'), 1)); y += 12
        dl.append(D.text(x + pad, y + 10, c['fact'], P['fact'], C.c('text.secondary'), 'regular', field='detail.flight.guide.quantum_fact')); y += 28
    h = y - y0 + pad - 8
    return Hd.panel(C, x, y0, x + w, y0 + h) + dl, [x, y0, x + w, y0 + h]


ICON = {'docked': 'location', 'landed': 'location', 'manual': 'speed', 'manual_idle': 'speed', 'braking': 'speed', 'idle': 'speed', 'save_failed': 'pause', 'terminal_hold': 'pause'}


def frame_dl(C, s, toast_txt):
    dl, boxes = [], {}
    h = FM.hud(s)
    sd, sh = Hd.situation(C, 32, 32, (ICON.get(h['mode'], 'route'), h['situation']), h['next'])
    dl += sd; boxes['situation'] = [32, 32, 392, 32 + sh]
    if h['alert']:
        dl += Hd.alert(C, 960, 32, (h['alert'][0], h['alert'][1], None, None)); boxes['alert'] = [680, 32, 1240, 80]
    ext = s['view'] == 'external' and not FM.docked(s)                  # B1: the external pilot view carries flight data in the strip
    sdl, sbox = Hd.strip(C, 960, 1048, FM.instrument(s) if ext else {}, h['keys'], ext)
    if s['view'] == 'seated':                                            # B1: seated keys bottom-left
        dx = 32 - sbox[0]; sdl = D.shift(sdl, dx, 0); sbox = [32, sbox[1], sbox[2] + dx, sbox[3]]
    dl += sdl; boxes['strip'] = sbox
    if toast_txt:
        ybot = ((92 if h['alert'] else 32) + 44) if s['view'] == 'seated' else sbox[1] - 12
        tdl, tbox = Hd.toast(C, 960, ybot, toast_txt); dl += tdl; boxes['toast'] = tbox
    if FM.pilot(s):
        pdl, pbox = nav_page_dl(C, 1508, 32, s); dl += pdl; boxes['page'] = pbox
    if s['tab'] and card_on(s):
        kdl, kbox = card_dl(C, 32, 32 + sh + 14, s); dl += kdl; boxes['card'] = kbox
    return dl, boxes, h


# ------------------------------------------------------------------ states (example values; flags and phases follow the runtime rules)
G = lambda k, d, r, u: (k, d, r, u)
TRAVEL = 'WayfarerGameplay.cpp#bool FWayfarerGameplay::Travel(){if(Blocked()||!Panel.IsEmpty()||!(External||Seated))return false;'
ST = [
 # id, group, name, example, code source, interface, note
 ('S0', '出发前', '停靠 · 在船内步行（可启航）', dict(view='walking', dock='haven', port='启明港'), [TRAVEL], '', 'C 只在驾驶位 / 整船视角有效'),
 ('S1', '出发前', '停靠 · 驾驶位 / 整船视角，待启航', dict(dock='haven', port='启明港', view='external'), ['WayfarerInterface225.cpp#R.Docked?TEXT("depart")'], 'IF-24', '首航建议：C 一键全程'),
 ('S2', '出发前', '停靠 · 不能启航（未装货）', dict(dock='haven', port='启明港', canTravel=False), ['WayfarerFlight.cpp#TEXT("请先完成装货或选择目的地。")'], '', '原因写在导航页'),
 ('S2b', '出发前', '停靠 · 装卸进行中', dict(dock='haven', port='启明港', cargoBusy=True),
  ['WayfarerFlight.cpp#CargoBusy?TEXT("装卸进行中，请稍候。")', 'WayfarerInterface225.cpp#if(G.Cargo.Busy())SituationId=G.Cargo.Waiting?TEXT("loading_wait"):TEXT("loading");'], '',
  '按 C 时通知：装卸中 · 稍候；启航按钮不可按'),
 ('S3', '导航全程', '自动离站（当地）', dict(cruise=True, leg='depart', speed=18, guide=G('exit', '240 m', 0, 0)), ['WayfarerFlight.cpp#Leg=TEXT("depart");'], '', '通知：已启航 · 到站自动停靠'),
 ('S4', '导航全程', '离港爬升（导航）', dict(phase='orbital_depart', running=True, eta=112, progress=.08, guide=G('quantum_entry', '6400 m', 0, 2)),
  ['WayfarerStellarTransit.cpp#return TEXT("orbital_depart");', 'WayfarerInterface225.cpp#R.Quantum=In(R.Phase,{"charge","cruise","exit"});'], '', 'G6：现装显示 0 m/s'),
 ('S5', '导航全程', '量子充能', dict(phase='charge', running=True, eta=96, progress=.2, guide=G('quantum_turn', '16596.7 km', 180, 63)), ['WayfarerQuantum.cpp#return S.Elapsed<R.ChargeSeconds?TEXT("charge")'], '', ''),
 ('S6', '导航全程', '量子航行', dict(phase='cruise', running=True, eta=64, progress=.52, guide=G('quantum_turn', '9420.3 km', 175, 40)),
  ['WayfarerQuantum.cpp#TEXT("charge"):S.Elapsed<R.ChargeSeconds+R.CruiseSeconds?TEXT("cruise"):TEXT("exit")'], '', ''),
 ('S6w', '导航全程', '量子航行中离座步行', dict(view='walking', phase='cruise', running=True, eta=64, progress=.52, guide=G('quantum_turn', '9420.3 km', 175, 40)),
  ['WayfarerInterface225.cpp#R.Auto?TEXT("can_leave")', 'WayfarerTransitPresentation.cpp#R.Control=S.Running?TEXT("navigation"):TEXT("manual");'], '',
  'G7：现装下一步“可离座”；谁在控制看情况行模式名（手动驾驶 / 手动待命以外都是导航）'),
 ('S7', '导航全程', '量子退出', dict(phase='exit', running=True, eta=22, progress=.85, guide=G('quantum_exit', '820.4 km', 0, 0)),
  ['WayfarerQuantum.cpp#TEXT("charge"):S.Elapsed<R.ChargeSeconds+R.CruiseSeconds?TEXT("cruise"):TEXT("exit")'], '', ''),
 ('S8', '导航全程', '轨道进近（导航）', dict(phase='orbital_arrive', running=True, eta=9, progress=.96, guide=G('approach', '1800 m', 0, -4)), ['WayfarerStellarTransit.cpp#return TEXT("orbital_arrive");'], '', 'G6：现装显示 0 m/s'),
 ('S9', '导航全程', '到站后当地巡航', dict(cruise=True, leg='transit', scene='destination', speed=120, distance='距港 1600 m', guide=G('approach', '1600 m', 0, -3)),
  ['WayfarerGameplayStellar.cpp#if(!Flight.StartJourney(true,false))StellarFailure();'], 'IF-22', 'G9：现装航段亮“量子”（Leg=transit）'),
 ('S10', '导航全程', '进港（当地）', dict(cruise=True, leg='arrive', scene='destination', speed=22, distance='距港 410 m', guide=G('berth', '410 m', 0, -2)),
  ['WayfarerFlight.cpp#Leg==TEXT("arrive")?TEXT("正在进港")'], '', ''),
 ('S11', '导航全程', '自动停靠', dict(docking=True, leg='arrive', scene='destination', speed=3, distance='距港 9 m', guide=G('berth', '9 m', 0, 0)),
  ['WayfarerFlight.cpp#Notice=TEXT("已抵达，正在自动对位。");'], '', '通知：已抵达 · 自动对位'),
 ('S12', '导航全程', '已停靠（到站）', dict(dock='relay', port='远望站', canTravel=False, block='deliver'), ['WayfarerFlight.cpp#Notice=TEXT("已停靠，可一键卸货结算。");'], '', '通知：已停靠 · 可卸货结算'),
 ('M1', '手动', '停靠时推 W：离泊后手动待命', dict(leg='depart', guide=G('exit', '300 m', 0, 0), near=('origin', (0, 0), 0)),
  ['WayfarerGameplay.cpp#if(!Flight.State.Dock.IsEmpty()&&(Manual.Z>0||Vertical>0)&&(External||Seated)){'], '', '离泊即停在泊位外；C 让导航离站'),
 ('M2', '手动', '手动飞离（当地，< 350 m）', dict(manualThrust=True, speed=44, leg='depart', guide=G('exit', '251 m', 0, 0), near=('origin', (-6, 2), 99)),
  ['WayfarerFlight.cpp#ManualThrottle>.5f?TEXT("手动航行")'], '', ''),
 ('M3', '手动', '手动飞离 350 m：进入星系航程（手动）', dict(phase='manual', speed=60, segment=0, guide=G('quantum_entry', '5900 m', 3, 1)), ['WayfarerGameplay.cpp#Local.Size()>=350'], 'IF-22',
  'G9：现装航段亮“进近”'),
 ('M4', '手动', '途中推力 / 转向：切回手动', dict(phase='manual', speed=38, segment=1, offset=1200, guide=G('rejoin', '1200 m', -150, 5)),
  ['WayfarerGameplayStellar.cpp#TEXT("已切回手动驾驶；按 C 可让导航重新接管。")'], 'IF-22', '通知：已切回手动 · C 接管'),
 ('M5', '手动', '按 C 重新接管 · 返回航路', dict(phase='rejoin', running=True, segment=1, offset=1200, guide=G('rejoin', '1200 m', 0, 0)),
  ['WayfarerGameplay.cpp#Message=TEXT("导航已接管；当前位置已保留，可随时手动接回。");', 'WayfarerStellarTransit.cpp#R.State.Offset=Next;R.State.Speed=0;return R;'], 'IF-22',
  'G6：现装显示 0 m/s；返回航路不给倒计时（Eta 不赋值），方案同'),
 ('M6', '手动', '导航中按 X 制动', dict(phase='manual', speed=0, segment=1, guide=G('quantum_turn', '9420.3 km', 175, 40)), ['WayfarerGameplay.cpp#TEXT("已制动，冷链继续运行；按 C 继续航程。")'], 'IF-22',
  '通知：已制动 · C 继续'),
 ('M7', '手动', '星系航程防撞停车', dict(phase='manual', speed=0, segment=0, stopReason='collision_stellar', guide=G('quantum_entry', '4200 m', 0, 0)),
  ['WayfarerGameplayStellar.cpp#TEXT("前方净空不足，防撞系统已停车；可手动避让。")'], '', ''),
 ('M8', '手动', '手动途中离开驾驶位', dict(view='walking', phase='manual', speed=0, segment=1), [TRAVEL], '', 'G7'),
 ('A1', '进近停靠', '手动接近 · 制动距离不够', dict(manualThrust=True, speed=76, scene='destination', distance='距港 150 m', guide=G('berth', '140 m', 2, -3), near=('destination', (12, 30), 150)),
  ['WayfarerApproachFeedback.cpp#TEXT("接近引导点 · 建议 X 减速")'], 'IF-21', 'G5'),
 ('A2', '进近停靠', '手动接近 · 引导点在后方', dict(manualThrust=True, speed=20, scene='destination', distance='距港 320 m', guide=G('berth', '320 m', 160, 4), near=('destination', (-4, 60), 320)),
  ['WayfarerApproachFeedback.cpp#TEXT("引导点在后方 · 先转向")'], 'IF-21', 'G5'),
 ('A3', '进近停靠', '手动接近 · 上下偏差大', dict(manualThrust=True, speed=30, scene='destination', distance='距港 140 m', guide=G('berth', '140 m', 5, 72), near=('destination', (-95, 8), 140)),
  ['WayfarerApproachFeedback.cpp#TEXT("先按 X 减速，再垂直升降")'], 'IF-21', 'G5'),
 ('A4', '进近停靠', '已减速、泊位 132 m 内', dict(speed=0.4, scene='destination', distance='距港 38 m', guide=G('berth', '38 m', -4, -2), near=('destination', (3, 1), 38)),
  ['WayfarerApproachFeedback.cpp#R.BerthOffset.Size()<132'], '', '运行时建议改为“C 自动对位”；按钮早已在导航页，HUD 不重复'),
 ('A5', '进近停靠', '地表港 · 先对准坪心', dict(manualThrust=True, speed=12, scene='destination', destination='青禾地表港', destSurface=True, distance='距港 260 m', guide=G('align', '260 m', 12, -20),
                                                near=('destination', (140, 60), 260)), ['WayfarerApproachFeedback.cpp#TEXT("对准坪心后再降 · C 可接管")'], 'IF-21', 'G5 · G8'),
 ('A6', '进近停靠', '地表港 · 坪心上方', dict(scene='destination', destination='青禾地表港', destSurface=True, distance='距港 120 m', guide=G('berth', '120 m', 0, -88), near=('destination', (120, 2), 120)),
  ['WayfarerApproachFeedback.cpp#TEXT("尚未着陆 · C 自动下降")'], '', 'G8：导航页写“自动着陆”'),
 ('E1', '异常', '舷梯收拢中 · 推进锁定', dict(rampLocked=True, leg='depart', guide=G('exit', '300 m', 0, 0), near=('origin', (0, 0), 0)), ['WayfarerApproachFeedback.cpp#TEXT("舷梯收拢中 · 推进暂锁定")'], '', ''),
 ('E2', '异常', '保存失败（星系航程）', dict(phase='cruise', saveFailed=True, segment=1), ['WayfarerGameplayStellar.cpp#TEXT("航程保存未成功，已停在最后确认位置；按 C 重试。")'], '', ''),
 ('E3', '异常', '终端打开 · 航行暂缓', dict(view='walking', panel='engineering', phase='cruise', running=True, eta=64, progress=.52, segment=1), ['WayfarerInterface225.cpp#TEXT("terminal_hold")'], 'IF-22',
  'G10：终端打开时 Eta 不赋值，方案显示 —；航段现装亮“进近”'),
 ('E4', '异常', '保存失败（当地）', dict(saveFailed=True, scene='destination', distance='距港 900 m'), ['WayfarerFlight.cpp#Notice=TEXT("保存失败，航行已暂停。");'], '', ''),
 ('P1', '暂停与读档', '航行中打开暂停菜单', dict(paused=True, phase='cruise', running=True, eta=64, progress=.52, guide=G('quantum_turn', '9420.3 km', 175, 40)),
  ['WayfarerInterface225.cpp#if(G.Blocked())R.ModeId=TEXT("paused");', 'WayfarerInterface225.cpp#if(S0.Running&&!G.Blocked()&&G.Panel.IsEmpty()'], '',
  'G10：现装主仪表 0 m/s，方案显示 —；暂停菜单盖住 HUD'),
 ('P2', '暂停与读档', '读档后继续（导航按存档续飞）', dict(phase='cruise', running=True, eta=64, progress=.52, guide=G('quantum_turn', '9420.3 km', 175, 40)),
  ['WayfarerGameplay.cpp#InterfaceNotice(TEXT("notice.loaded"),{{TEXT("situation"),Situation}});', 'WayfarerGameplay.cpp#if(Flight.State.StellarTransfer)Flight.Cruise=B(Flight.State.StellarTransfer,"running");'],
  '', '通知：已载入 · 真实情况；不补发量子开始提示（WayfarerTransitPresentation.cpp:76-77）'),
]
TRANSITION = {'S2b': 'cargo_busy', 'S3': 'depart', 'S11': 'arrived_align', 'S12': 'docked', 'M4': 'manual_back', 'M5': 'takeover', 'M6': 'braked', 'P2': 'loaded'}
# coverage keys = the situations MAIN231 asks for (ArtRequests.md); every state sits in at least one
COVER = {'启航前': ['S0', 'S1', 'S2', 'S2b'], '停靠装卸未就绪': ['S2', 'S2b'], '手动离港 / 巡航': ['M1', 'M2', 'M3'], '一键导航接管': ['S1', 'S3', 'M5'], '手动接回': ['M4'],
         '驾驶途中离座': ['S6w', 'M8'], '量子各现有阶段': ['S4', 'S5', 'S6', 'S7', 'S8'], '量子真实中断': ['M4', 'M6', 'M7', 'E2', 'E3', 'P1'],
         '进入目标近区': ['S8', 'S9', 'S10'], '方向 / 速度不合适': ['A1', 'A2', 'A3', 'A5'], '可停靠': ['A4', 'A6'], '停靠中 / 完成': ['S11', 'S12'],
         '暂停 / 读档': ['P1', 'P2'], '保存失败重试': ['E2', 'E4'], '安全锁定': ['E1', 'M7']}
# MAIN232 contract corrections E232-FF01 / FF02 (Docs/ArtContracts/ART-UI-03-flight-guidance-main232.json): the listed tests as
# cross-boundary fixtures. expect: next / nextOwner / cardOn / speed / eta / bigOffset = exact value; absent = instrument keys that must not exist
_TURN = dict(manualThrust=True, speed=20, scene='destination', distance='距港 320 m', guide=G('berth', '320 m', 160, 4), near=('destination', (-4, 60), 320))
_ALIGN = dict(manualThrust=True, speed=12, scene='destination', destination='青禾地表港', destSurface=True, distance='距港 260 m', guide=G('align', '260 m', 12, -20),
              near=('destination', (140, 60), 260))
_COLL = dict(phase='manual', speed=0, segment=0, stopReason='collision_stellar', guide=G('quantum_entry', '4200 m', 0, 0))
_LIVE = ['eta', 'progress', 'bigOffset', 'brake', 'berth', 'offset']
CASES = [
 ('FF01-1', '终端打开 + 引导点在后方', dict(_TURN, panel='engineering'), {'next': None}),
 ('FF01-2', '终端打开 + 星系防撞停车', dict(_COLL, panel='bridge'), {'next': None}),
 ('FF01-3', '保存失败 + 星系防撞停车（驾驶位）', dict(_COLL, saveFailed=True), {'next': None}),
 ('FF01-3w', '保存失败 + 星系防撞停车（步行）', dict(_COLL, saveFailed=True, view='walking'), {'next': ['重试保存', None]}),
 ('FF01-4', '保存失败 + 先对准坪心', dict(_ALIGN, saveFailed=True), {'next': None}),
 ('FF01-5', '冷链故障 + 引导点在后方', dict(_TURN, coldFault=True), {'next': None, 'nextOwner': 'repair', 'cardOn': False}),
 ('FF01-6', '只读存档 + 引导点在后方', dict(_TURN, readOnly=True), {'next': None}),
 ('FF01-7', '报告窗口 + 先对准坪心', dict(_ALIGN, report=True), {'next': None}),
] + [('FF02-1%s' % i, '保存失败 + 导航 %s（Eta 25）' % ph, dict(phase=ph, running=True, eta=25, progress=.4, saveFailed=True, guide=G('quantum_turn', '9420.3 km', 10, 5)),
      {'speed': None, 'absent': _LIVE}) for i, ph in enumerate(FM.STELLAR_RUNNING)] + [
 ('FF02-2a', '暂停 + 星系手动 60 m/s', dict(phase='manual', speed=60, segment=1, paused=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-2b', '终端打开 + 星系手动 60 m/s', dict(phase='manual', speed=60, segment=1, panel='engineering'), {'speed': None, 'absent': _LIVE}),
 ('FF02-2c', '暂停 + 当地手动 60 m/s', dict(_TURN, speed=60, paused=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-3a', '暂停 + 返回航路', dict(phase='rejoin', running=True, offset=1200, segment=1, paused=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-3b', '终端打开 + 返回航路', dict(phase='rejoin', running=True, offset=1200, segment=1, panel='engineering'), {'speed': None, 'absent': _LIVE}),
 ('FF02-2d', '报告窗口 + 星系手动 60 m/s', dict(phase='manual', speed=60, segment=1, report=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-2e', '只读存档 + 星系手动 60 m/s', dict(phase='manual', speed=60, segment=1, readOnly=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-3c', '报告窗口 + 返回航路', dict(phase='rejoin', running=True, offset=1200, segment=1, report=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-3d', '只读存档 + 返回航路', dict(phase='rejoin', running=True, offset=1200, segment=1, readOnly=True), {'speed': None, 'absent': _LIVE}),
 ('FF02-4a', '保存失败解除：恢复真实秒数，不补播事件', dict(phase='cruise', running=True, eta=25, progress=.4, guide=G('quantum_turn', '9420.3 km', 10, 5)), {'eta': 25, 'toast': None}),
 ('FF02-4b', '暂停解除：恢复真实速度，不补播事件', dict(phase='manual', speed=60, segment=1), {'speed': 60, 'toast': None}),
 ('FF02-4c', '暂停解除：恢复返回航路偏离，不补播事件', dict(phase='rejoin', running=True, offset=1200, segment=1), {'bigOffset': '1200 m', 'toast': None}),
] + [('SEG-%s' % cid, 'IF-22 Elapsed %.1f s（离港 20 s · 航程 77 s）' % e, dict(phase='cruise', running=True, eta=10, progress=.5, elapsed=e, escape=20, duration=77), {'segment': sg})
     for cid, e, sg in (('1a', 19.9, 'depart'), ('1b', 20.0, 'quantum'), ('1c', 20.1, 'quantum'), ('2a', 96.9, 'quantum'), ('2b', 97.0, 'approach'), ('2c', 97.1, 'approach'))] + [
 ('SEG-3a', '当地 · SceneContext 未知', dict(manualThrust=True, speed=20, scene=None, guide=G('berth', '320 m', 0, 0)), {'segment': 'none'}),
 ('SEG-3b', '已停靠（到站）', dict(dock='relay', port='远望站', canTravel=False, block='deliver'), {'segment': 'none'}),
 ('SEG-3c', '星系采样无效', dict(phase='cruise', running=True, stellarValid=False), {'segment': 'none'}),
 ('SEG-3d', '暂停时保留已确认航段', dict(phase='cruise', running=True, eta=64, progress=.5, paused=True), {'segment': 'quantum', 'speed': None}),
 ('CARD-1', '有效目标 · 整船视角停靠起点', dict(dock='haven', port='启明港', view='external'), {'cardOn': True}),
 ('CARD-2', '无目标', dict(dock='haven', port='启明港', view='external', destination=''), {'cardOn': False}),
 ('CARD-3', '目标与所在港相同', dict(dock='relay', port='远望站', view='external'), {'cardOn': False}),
 ('CARD-4', '步行 · 起点停靠', dict(dock='haven', port='启明港', view='walking'), {'cardOn': False}),
 ('CARD-5', '到站停靠', dict(dock='relay', port='远望站', canTravel=False, block='deliver'), {'cardOn': False}),
 ('CARD-6', '维修卡优先（冷链故障）', dict(phase='cruise', running=True, eta=64, progress=.5, coldFault=True), {'cardOn': False, 'nextOwner': 'repair'}),
 ('CARD-7', '离泊后（导航飞行，步行）', dict(phase='cruise', running=True, eta=64, progress=.5, view='walking'), {'cardOn': True}),
]


def case_problems(rules=None):
    """Each E232 case against its hand-written expectation; [] when all hold."""
    pr = []
    for cid, title, inp, exp in CASES:
        s = FM.base(**inp); h = FM.hud(s, rules); ins = FM.instrument(s, rules)
        got = {'next': list(h['next']) if h['next'] else None, 'nextOwner': h['nextOwner'], 'cardOn': card_on(s), 'speed': ins.get('speed', 'absent'),
               'eta': ins.get('eta'), 'bigOffset': ins.get('bigOffset'), 'segment': FM.segment(s), 'toast': FM.toast(None, s, rules)}
        for k, v in exp.items():
            if k == 'absent':
                if set(v) & set(ins):
                    pr.append([cid, 'present', sorted(set(v) & set(ins))])
            elif got[k] != v:
                pr.append([cid, k, got[k], v])
    return pr


RULES = [
 ('G1', '一件事一处：命令在导航页按钮，读数在主仪表（整船视角在底部条），HUD 只放情况、警示和导航页没有的一句提示；驾驶视角下 HUD 下一步保持现装的空白，只在 G5 时出现。'),
 ('G2', '教学按需：不加“首次”存档字段、不弹强制窗口；Tab 详情顶部放驾驶要点卡，冷链故障时仍是维修步骤。'),
 ('G3', '推荐路径：停靠时按 C，导航全程接管（离站 → 量子 → 进近 → 自动停靠），途中可离座。'),
 ('G4', '手动随时接回：推力 / 转向 / 升降即切手动；C 从当前位置重新接管；X 制动，冷链照常运行。'),
 ('G5', '手动近港时，把运行时 WFApproach 已算出、现在没有界面显示的建议（减速 / 先减速再升降 / 先转向 / 先对准坪心）作为 HUD 下一步，按 ID 取短文，要按的键用键帽；'
        '“自动停靠 / 自动着陆”只在导航页按钮。星系防撞停车时下一步写“先手动避让”（短警示省掉了这半句）。'),
 ('G6', '导航飞行时 WFTransit 的 Speed 恒为 0：星系各段（离港爬升、量子、轨道进近）主仪表和整船底部条都显示“至进近点 约 X 秒”（Eta 现已赋值），进度条标“全程”；'
        '返回航路时大字显示剩余“偏离航路”（Offset 现有字段，导航屏不再重复），都不再显示 0 m/s。'),
 ('G7', '步行时不提示需要驾驶位的“导航接管”，改为“入座驾驶”；导航飞行中步行不显示“可离座”。'),
 ('G8', '地表目的地的导航页按钮写“自动着陆”。'),
 ('G9', '航段三格按真实所处航段亮：星系航程按已航行时间，当地飞行按所在港（起点港 离港 / 目的港 进近）；不再因 Leg=transit、手动、返回航路或终端暂缓而亮错。'),
 ('G10', '安全与保存失败优先于普通指引：有警示时 HUD 下一步只写处置或留空；数据不可得时隐藏（无引导点、无秒数，导航控制而无真实速度时写 —），不假称到位或成功。'),
]
IFS = [
 ('IF-21', '进近建议 ID', 'WFApproach::Read 增 adviceId（ramp / brake_vertical / brake / turn / surface_descend / surface_align / autodock / takeover），判断顺序与数值不变；HUD 按 ID 取文案，不解析中文句子。'),
 ('IF-22', '航段 segment', 'WFUI225::FSnapshot 增 segment（depart / quantum / approach）：星系航程按 Elapsed 与 P.EscapeSeconds、P.EscapeSeconds + Route.Duration() 判断'
           '（与 WayfarerTransitPresentation.cpp:32-36 同一时间轴；手动、返回航路、终端暂缓、暂停时 Phase 不再是航段名，所以要单独给出），当地飞行按 SceneContext 是起点港还是目的港；不新增存档字段。'),
 ('IF-23', '键位表', '只读键位列表（C / R 接管、X 制动、W S、A D、↑ ↓、空格 / 左 Ctrl、V、Tab、M），由现有绑定生成；Tab 卡按它显示，不改键、不加改键。'),
 ('IF-24', '驾驶要点卡', 'Tab 详情在驾驶视角或离泊后，顶部显示驾驶要点卡（替代 detail.flight.title 与 detail.flight.guide 两行；目标 / 摘要 / 出发提示留在下方，WayfarerClientHUD.cpp:409-411）；'
           '冷链故障时维修步骤优先。数据取 IF-22 / IF-23、目的地和 WFRoutePreview.quantumSeconds。'),
]


def st(sid, **over):
    row = [r for r in ST if r[0] == sid][0]
    return FM.base(**dict(row[3], **over))


def toast_of(sid):
    return FM.toast(TRANSITION.get(sid), st(sid))


def inset(C, kind, s, toast=None):
    if kind in ('instrument', 'instrument_installed'):
        dl = S.instrument0(C, FM.instrument(s, FM.ACTIVE if kind == 'instrument' else FM.INSTALLED))
        return D.render(dl, 1024, 512, 0.5), dl, (1024, 512)
    if kind == 'page':
        dl, box = nav_page_dl(C, 0, 0, s)
        return D.render(dl, 380, int(box[3]) + 2, 1.0), dl, (380, int(box[3]) + 2)
    if kind == 'card':
        dl, box = card_dl(C, 0, 0, s)
        return D.render(dl, CARD_W, int(box[3]) + 2, 1.0), dl, (CARD_W, int(box[3]) + 2)
    if kind == 'hud':
        h = FM.hud(s)
        dl, sh = Hd.situation(C, 0, 0, (ICON.get(h['mode'], 'route'), h['situation']), h['next'])
        y = sh + 10; wmax = 360
        if h['alert']:
            dl += Hd.alert(C, 280, y, (h['alert'][0], h['alert'][1], None, None)); y += 58; wmax = 560
        if toast:
            tdl, tbox = Hd.toast(C, 280, y + 44, toast); dl += tdl; y += 54; wmax = max(wmax, tbox[2])
        return D.render(dl, int(wmax) + 2, int(y) + 2, 1.0), dl, (int(wmax) + 2, int(y) + 2)
    raise ValueError(kind)


def wrap(t, weight, size, maxw):
    out, cur = [], ''
    for ch in t:
        if D.text_w(cur + ch, weight, size) > maxw and cur:
            out.append(cur); cur = ch
        else:
            cur += ch
    return out + ([cur] if cur else [])


BOARDS = [
 # needs = the switches a board's title and inset captions describe; ff_check fails a board whose switch is off, so its text gets revised
 {'id': 'FF-A-docked-ready', 'needs': ['G7', 'IF-24'], 'state': 'S1', 'over': {'tab': True, 'port': '青禾地表港', 'dock': 'agri_surface', 'surfaceDock': True, 'destination': '启明港', 'quantumSeconds': 47},
  'bg': 'external-landed', 'seated': False, 'title': '停靠待启航：Tab 详情顶部的驾驶要点给出本程四步和键位，导航页只放命令；首航建议按 C 全程',
  'insets': [('hud', 'S0', {}, '在船内步行：下一步“入座驾驶”（C 在这里无效）'), ('page', 'S2', {'view': 'external'}, '不能启航：原因在导航页'),
             ('card', 'S6', {}, '途中再按 Tab：当前步随航段移动')]},
 {'id': 'FF-B-nav-flying', 'needs': ['G6', 'G9'], 'state': 'S4', 'over': {}, 'bg': 'seated-quantum', 'seated': True,
  'title': '导航全程：离港爬升和轨道进近也显示至进近点秒数，不再是 0 m/s；到站后当地巡航航段亮“进近”',
  'insets': [('instrument_installed', 'S4', {}, '现装 · 离港爬升显示 0 m/s'), ('instrument', 'S4', {}, '方案 · 至进近点约 112 秒 · 全程'), ('instrument', 'S6', {}, '方案 · 量子航行（同一规则）'),
             ('instrument_installed', 'S9', {}, '现装 · 到站后当地巡航亮“量子”'), ('instrument', 'S9', {}, '方案 · 当地巡航亮“进近”')]},
 {'id': 'FF-C-manual-takeover', 'needs': ['G5', 'G6', 'G7'], 'state': 'M4', 'over': {'view': 'external'}, 'bg': 'external-manual', 'seated': False, 'toast': 'manual_back',
  'title': '途中推力或转向即切回手动；按 C 从当前位置重新接管，返回航路时显示偏离；X 制动后 C 继续',
  'insets': [('instrument_installed', 'M5', {}, '按 C 后 · 现装：返回航路显示 0 m/s'), ('instrument', 'M5', {}, '方案：大字显示剩余偏离'),
             ('hud', 'M5', {}, '按 C 后：返回航路'), ('hud', 'M6', {}, '导航中按 X：已制动'),
             ('hud', 'M7', {}, '防撞停车：先手动避让'), ('hud', 'M8', {}, '离开驾驶位：入座驾驶')]},
 {'id': 'FF-D-manual-approach', 'needs': ['G5', 'G8'], 'state': 'A1', 'over': {}, 'bg': 'seated-approach', 'seated': True,
  'title': '手动进近：制动距离不够时 HUD 下一步“减速 · 快到引导点 X”；近港 2 km 内导航页按钮变“自动停靠 C”，随时可交给导航',
  'insets': [('instrument', 'A4', {}, '已减速、泊位 132 m 内 · 主仪表'), ('page', 'A4', {}, '同一刻 · 导航页'), ('hud', 'A2', {}, '引导点在后方'),
             ('hud', 'A3', {}, '上下偏差大'), ('hud', 'A5', {}, '地表港 · 还没对准坪心'), ('page', 'A6', {}, '地表港 · 坪心上方 · 自动着陆')]},
 {'id': 'FF-E-hold-and-retry', 'needs': ['G7', 'G10'], 'state': 'E2', 'over': {}, 'bg': 'seated-quantum', 'seated': True,
  'title': '保存失败：警示说原因，导航页“重试保存 C”；保存失败与暂停时主读数都写 —；读档后通知说真实情况；导航飞行中离座不提示“可离座”',
  'insets': [('instrument_installed', 'P1', {}, '暂停 · 现装：0 m/s'), ('instrument', 'P1', {}, '暂停 · 方案：速度 —'), ('hud', 'P2', {}, '读档后继续'),
             ('hud', 'S6w', {}, '量子航行中离座步行'), ('page', 'S2b', {}, '装卸进行中：启航不可按')]},
]


def board(C, root, spec_ui, out, b, log):
    s = st(b['state'], **b.get('over', {}))
    toast_txt = FM.toast(b.get('toast'), s)
    bg = background(root, b['bg'])
    if b['seated']:
        bg = warp_screen(bg, D.render(S.instrument0(C, FM.instrument(s)), 1024, 512, 2.0), screen_quad(spec_ui)).convert('RGB')
    fdl, boxes, h = frame_dl(C, s, toast_txt)
    frame = bg.convert('RGBA'); frame.alpha_composite(D.render(fdl, 1920, 1080))
    sv = os.path.join(out, 'source', 'svg', b['id']); os.makedirs(sv, exist_ok=True)
    open(os.path.join(sv, 'hud.svg'), 'w', encoding='utf-8').write(D.to_svg(fdl, 1920, 1080, b['id'] + ' HUD'))
    ins = []
    for kind, sid, over, title in b['insets']:
        si = st(sid, **over)
        im, dl, size = inset(C, kind, si, toast_of(sid) if kind == 'hud' else None)
        open(os.path.join(sv, '%s-%s.svg' % (kind, sid)), 'w', encoding='utf-8').write(D.to_svg(dl, size[0], size[1], '%s %s %s' % (b['id'], kind, sid)))
        ins.append((title, im))
    W = 1920; x, y, rowh = 24, 1080 + 18, 0; place = []
    for title, im in ins:
        cw = max(im.width, int(math.ceil(D.text_w(title, 'regular', 18))))  # the caption never runs into the next inset
        if x + cw > W - 24:
            x = 24; y += rowh + 46; rowh = 0
        place.append((title, im, x, y)); x += cw + 24; rowh = max(rowh, im.height)
    if x <= W - 24 - 640:
        ox, oy = x, y
    else:
        ox, oy = 24, y + rowh + 46
    p = FM.page(s)
    items = [('HUD 情况', h['situation']), ('HUD 下一步', ('%s [%s]' % h['next'] if h['next'][1] else h['next'][0]) if h['next'] else '空（现装规则）'),
             ('HUD 警示', h['alert'][1] if h['alert'] else '无'), ('通知', toast_txt or '无'), ('按键条', '  '.join('%s %s' % k for k in h['keys'])),
             ('导航页按钮', p['caption'] if FM.pilot(s) else '—（步行）')]
    ow = W - ox - 24
    oh = 38 + sum(26 * len(wrap(v, 'regular', 18, ow - 164)) + 6 for _, v in items)
    band_h = max(y + rowh - 1080 + 30, oy + oh - 1080) + 110
    img = Image.new('RGB', (W, 1080 + band_h), (13, 20, 24)); img.paste(frame.convert('RGB'), (0, 0)); dr = ImageDraw.Draw(img)
    for title, im, ix, iy in place:
        dr.text((ix, iy), title, font=D.font('regular', 18), fill=(169, 188, 186))
        img.paste(im.convert('RGB'), (ix, iy + 28), im if im.mode == 'RGBA' else None)
    dr.text((ox, oy), '这一刻各处显示什么', font=D.font('medium', 22), fill=(232, 239, 236)); yy = oy + 38
    for k, v in items:
        dr.text((ox, yy), k, font=D.font('regular', 18), fill=(169, 188, 186))
        for ln in wrap(v, 'regular', 18, ow - 164):
            dr.text((ox + 140, yy), ln, font=D.font('regular', 18), fill=(232, 239, 236)); yy += 26
        yy += 6
    hb = 1080 + band_h
    dr.text((24, hb - 92), CAPTION + '　' + b['title'], font=D.font('medium', 22), fill=(232, 239, 236))
    dr.text((24, hb - 58), '背景只读：%s；原 HUD 区域已平滑填补%s。' % (SHOTS[b['bg']], '，主仪表按 B1 驾驶座相机投影贴回屏幕' if b['seated'] else ''), font=D.font('regular', 16), fill=(169, 188, 186))
    dr.text((24, hb - 32), '数值为演示（速度、距离、秒数）；模式、按钮、提示与可用操作均由 ff_model.py 按现有运行时规则生成。', font=D.font('regular', 16), fill=(169, 188, 186))
    name = b['id'] + '.png'; img.save(os.path.join(out, 'previews', name), optimize=True)
    f720 = frame.convert('RGB').resize((1280, 720), Image.LANCZOS)
    os.makedirs(os.path.join(out, 'reports', 'layout-720p'), exist_ok=True); f720.save(os.path.join(out, 'reports', 'layout-720p', b['id'] + '-720p.png'), optimize=True)
    log.append({'sheet': name, 'board': b['id'], 'state': b['state'], 'view': s['view'], 'background': SHOTS[b['bg']], 'boxes': boxes,
                'boxes720': {k: [round(v * 720 / 1080, 1) for v in bb] for k, bb in boxes.items()}, 'insets': [(k, sid, t) for k, sid, _, t in b['insets']],
                'hudNext': h['next'], 'toast': toast_txt, 'size': [W, 1080 + band_h]})


def resolve(root, needles):
    out = []
    for n in needles:
        f, lit = n.split('#', 1)
        t = open(os.path.join(root, RTDIR + f), encoding='utf-8', errors='replace').read(); k = t.find(lit)
        out.append('%s:%d' % (f, t.count('\n', 0, k) + 1) if k >= 0 else None)
    return out


def write_csv(path, rows, cols):
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(cols)
        for r in rows:
            wr.writerow([' '.join(r[c]) if isinstance(r.get(c), list) else r.get(c, '') for c in cols])


def itext(s, proposed):
    ins = FM.instrument(s, proposed)
    if FM.docked(s):
        return '%s · —' % S.MODES[ins['mode']][0]
    big = '至进近点 约 %d 秒 · %s %d%%' % (ins['eta'], ins['etaLabel'], round(ins['progress'] * 100)) if 'eta' in ins else \
        '偏离航路 %s（大字）' % ins['bigOffset'] if 'bigOffset' in ins else '— m/s' if ins['speed'] is None else '%d m/s' % ins['speed']
    guide = '%s %s' % (ins['guide'][0], ins['guide'][1]) if ins.get('guide') else '无引导点'
    extra = [x for x in ('制动 ' + ins['brake'] if ins.get('brake') else '', '泊位 %s · %s' % tuple(ins['berth'][:2]) if ins.get('berth') else '',
                         '偏离 ' + ins['offset'] if ins.get('offset') else '') if x]
    return ' · '.join([S.MODES[ins['mode']][0], big, guide] + extra + ['航段 ' + (ins['leg'][ins['legIndex']] if ins['legIndex'] is not None else '不点亮')])


def nxt_text(n):
    return ('%s [%s]' % n if n[1] else n[0]) if n else '—'


def page_text(s, proposed):
    if not FM.pilot(s):
        return '—（步行时不显示）'
    b = FM.page_button(s, proposed); cap = FM.PAGE_CAPTION[b]
    if FM.docked(s) and (s['cargoBusy'] or not s['canTravel']):
        return '%s（不可按 · %s）' % (cap, BLOCK[block_of(s)])
    return cap + (' · C' if b not in ('docking', 'cruise') else '（不可按）')


# ------------------------------------------------------------------ ownership: one owner per item, field source and interface
OWN = [
 # item, owner, also shown, field, code source needle, interface
 ('谁在控制（导航 / 手动）', 'HUD 情况行模式名；主仪表模式框与“导航接管 / C 接管”块', '—', 'FSnapshot.Auto / ModeId；WFTransitPresentation.Control',
  'WayfarerTransitPresentation.cpp#R.Control=S.Running?TEXT("navigation"):TEXT("manual");', ''),
 ('目的地', '导航页', 'HUD 情况行（短名）、主仪表右屏', 'FSnapshot.Destination / DestinationType', 'WayfarerInterface225.cpp#R.Destination=WFEconomy::PortName(F.Destination);', ''),
 ('速度', '主仪表', '整船视角底部条', 'FSnapshot.Speed（导航飞行时为 0，按 G6 / G10 不显示）', 'WayfarerInterface225.cpp#R.Docked=!F.State.Dock.IsEmpty();R.Speed=F.Speed;', ''),
 ('至进近点秒数与全程进度', '主仪表', '整船视角底部条', 'FSnapshot.Eta / Progress', 'WayfarerInterface225.cpp#R.Eta=FMath::Max(0.,FMath::CeilToDouble(P.Duration()-S0.Elapsed));', ''),
 ('制动距离', '主仪表', '整船视角底部条', 'WFApproach.BrakeMetres', 'WayfarerApproachFeedback.cpp#R.BrakeMetres=R.ForwardSpeed*R.ForwardSpeed/40.;', ''),
 ('引导点种类 / 距离 / 方位', '主仪表', '整船视角底部条', 'FSnapshot.Guide（WFGuide）', 'WayfarerInterface225.cpp#R.Guide=WFGuide::Stellar(P,S0);', ''),
 ('泊位高差 / 横偏', '主仪表', '—', 'WFApproach.BerthOffset', 'WayfarerApproachFeedback.cpp#R.NearPort=true;R.Port=Id;R.BerthOffset=Offset;', ''),
 ('偏离航路', '主仪表（返回航路时大字）', 'HUD 情况行（返回航路 · 偏离 X）', 'FSnapshot.Offset', 'WayfarerInterface225.cpp#R.Offset=S0.Offset.Size();', ''),
 ('距离', '主仪表右屏', '—', 'NavigationDistance()', 'WayfarerGameplayStellar.cpp#return FString::Printf(TEXT("距港 %.0f m"),Metres);', ''),
 ('离港 / 量子 / 进近三段', '主仪表右屏', 'Tab 驾驶要点（当前步）', '缺：segment', 'WayfarerInstrument225.h#int Current=InDepart(S)?0:(S.Quantum||S.Phase==TEXT("transit")?1:2);', 'IF-22'),
 ('进近怎么纠正（减速 / 转向 / 升降 / 对准）', 'HUD 下一步', '—', '缺：adviceId（建议句已算出）', 'WayfarerApproachFeedback.cpp#if(!BoardingStowed)R.Advice=TEXT("舷梯收拢中 · 推进暂锁定");', 'IF-21'),
 ('启航 / 导航接管 / 自动停靠 / 自动着陆 / 重试保存', '导航页主按钮（C）', '—', 'FSnapshot.TravelCaption（地表目的地按 G8）', 'WayfarerInterface225.cpp#R.TravelCaption=Copy(TEXT("page.route.btn_")+Button);return R;', ''),
 ('不能启航的原因', '导航页', '—', 'FSnapshot.Block', 'WayfarerInterface225.cpp#R.Block=Copy(TEXT("page.route.block.")+R.Block);', ''),
 ('制动 / 离座 / 进入船内', '导航页按钮（X / E）', '按键条 X 制动', '现有操作', 'WayfarerGameplay.cpp#void FWayfarerGameplay::Stop(){if(!Blocked()&&Panel.IsEmpty()&&(External||Seated)){', ''),
 ('风险与锁定（防撞、保存失败、舷梯）', 'HUD 警示条', '—', 'FSnapshot.AlertId', 'WayfarerInterface225.cpp#if(!F.StopReason.IsEmpty()){R.AlertId=F.StopReason;', ''),
 ('刚发生的事（启航、接管、切回、制动、到达、载入）', '通知', '日志（J）', 'InterfaceNotice / Toast', 'WayfarerInterface225.cpp#FString Toast(const FWayfarerGameplay& G){', ''),
 ('键位', 'Tab 驾驶要点', '按键条（C / X / Tab / M）', '缺：键位表', 'WayfarerClientHUD.cpp#Add(TEXT("C"),TEXT("接管"));Add(TEXT("X"),TEXT("制动"));', 'IF-23'),
 ('本程四步与当前步', 'Tab 驾驶要点', '—', '缺：segment 与卡片数据', 'WayfarerClientHUD.cpp#Line(Detail,WFUI225::Copy(TEXT("detail.flight.title")),20);', 'IF-24'),
 ('本程量子秒数', 'Tab 驾驶要点', '导航页航线行', 'WFRoutePreview.quantumSeconds', 'WayfarerInterface225.cpp#TEXT(" · 量子 %.0f 秒")', ''),
 ('燃料、雷达、供电、舱压', '不显示', '—', '未模拟', '', ''),
]


def ownership_rows(root):
    return [{'item': i, 'owner': o, 'alsoShown': a, 'field': f, 'codeSource': (resolve(root, [n])[0] or 'MISSING') if n else '—', 'interface': iface or '—'} for i, o, a, f, n, iface in OWN]


# ------------------------------------------------------------------ flow diagram (editable SVG + PNG)
FLOW_NODES = {
 'dock': (150, 170, '停靠待启航', '导航页 启航 C'), 'depart': (420, 170, '自动离站 / 起飞', '通知 已启航'), 'climb': (690, 170, '离港爬升', '仪表 至进近点秒数'),
 'quantum': (960, 170, '量子 充能·航行·退出', '可离座'), 'orbital': (1230, 170, '轨道进近', '仪表 至进近点秒数'), 'local': (1500, 170, '当地巡航 · 进港', '航段 进近'),
 'docking': (1770, 170, '自动停靠 / 着陆', '通知 已抵达'), 'docked': (1770, 400, '已停靠', '通知 可卸货结算'),
 'undock': (150, 400, '离泊 · 手动待命', 'W / 空格 离泊'), 'manual_local': (420, 400, '手动飞离', '350 m 内'), 'manual_stellar': (690, 400, '星系航程 · 手动', '偏离 · 返回点'),
 'rejoin': (960, 400, '返回航路', '仪表 剩余偏离'), 'braked': (1230, 400, '已制动', 'C 继续'), 'approach_manual': (1500, 400, '手动近港', 'HUD 建议 · 页 自动停靠 C'),
 'collision': (420, 640, '防撞停车', '先手动避让'), 'save': (690, 640, '保存失败', '导航页 重试保存 C'), 'hold': (960, 640, '暂停 / 终端打开', '仪表 —'),
 'load': (1230, 640, '读档后继续', '通知 已载入 · 情况'), 'walk': (1500, 640, '离座步行', '入座驾驶'),
}
FLOW_EDGES = [('dock', 'depart', 'C'), ('depart', 'climb', '离开起降区'), ('climb', 'quantum', ''), ('quantum', 'orbital', ''), ('orbital', 'local', '交接当地'),
              ('local', 'docking', '近港减速'), ('docking', 'docked', ''), ('dock', 'undock', 'W / 空格'), ('undock', 'manual_local', 'W A D'), ('undock', 'depart', 'C'),
              ('manual_local', 'manual_stellar', '≥ 350 m'), ('climb', 'manual_stellar', '推力 / 转向'), ('manual_stellar', 'rejoin', 'C'), ('rejoin', 'quantum', '回到航路'),
              ('quantum', 'braked', 'X（C 继续）'), ('local', 'approach_manual', '推力 / 转向'), ('approach_manual', 'docking', 'C')]
NW, NH = 236, 78


def flow_dl(C):
    dl = [D.rect(0, 0, 1920, 820, fill=C.c('bg.panel'))]
    dl.append(D.text(40, 44, '首次驾驶与进近停靠 · 流程（只用现有操作；导航任何一段都能被推力 / 转向接回手动）', 22 * FONT * 0.75, C.c('text.primary'), 'medium'))
    for y, lab in ((90, '导航全程（推荐：停靠时按 C）'), (322, '手动与接回'), (580, '中断、异常与暂停（任一航段都可能进入，处理后回到原航段）')):
        dl.append(D.text(40, y, lab, 15 * FONT * 0.8, C.c('text.secondary'), 'regular'))
    def clip(a, b):
        (ax, ay), (bx, by) = a, b; dx, dy = bx - ax, by - ay
        t = min(NW / 2 / abs(dx) if dx else 9e9, NH / 2 / abs(dy) if dy else 9e9)
        return ax + dx * t, ay + dy * t
    labels = []
    for f, t, lab in FLOW_EDGES:
        a, b = FLOW_NODES[f][:2], FLOW_NODES[t][:2]
        p0, p1 = clip(a, b), clip(b, a)
        dl.append(D.line(p0[0], p0[1], p1[0], p1[1], C.c('text.secondary'), 2.5))
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        dl.append(D.poly([p1, (p1[0] - 14 * math.cos(ang - .4), p1[1] - 14 * math.sin(ang - .4)), (p1[0] - 14 * math.cos(ang + .4), p1[1] - 14 * math.sin(ang + .4))], fill=C.c('text.secondary')))
        if lab:                                                          # a horizontal arrow's gap is narrow: its label sits just above the boxes
            mx = (p0[0] + p1[0]) / 2; my = a[1] - NH / 2 - 16 if abs(a[1] - b[1]) < 1 else (p0[1] + p1[1]) / 2
            labels.append((mx, my, lab))
    for k, (x, y, name, hint) in FLOW_NODES.items():
        hot = k in ('dock', 'depart', 'climb', 'quantum', 'orbital', 'local', 'docking', 'docked')
        warn = k in ('collision', 'save', 'hold')
        dl.append(D.rect(x - NW / 2, y - NH / 2, x + NW / 2, y + NH / 2, fill=C.c('bg.raised'), stroke=C.c('accent.teal') if hot else C.c('state.warn') if warn else C.c('stroke'),
                         width=2, cut=6))
        dl.append(D.text(x, y - 12, name, 16 * FONT * 0.8, C.c('text.primary'), 'medium', anchor='m'))
        dl.append(D.text(x, y + 18, hint, 13 * FONT * 0.8, C.c('text.secondary'), 'regular', anchor='m'))
    for mx, my, lab in labels:
        w = D.text_w(lab, 'medium', 14 * FONT * 0.8) + 14
        dl += [D.rect(mx - w / 2, my - 13, mx + w / 2, my + 13, fill=C.c('bg.raised'), stroke=C.c('stroke.soft'), width=1, cut=4),
               D.text(mx, my, lab, 14 * FONT * 0.8, C.c('accent.teal'), 'medium', anchor='m')]
    dl.append(D.text(40, 790, '框内第二行是这一刻该看的地方。数值、按钮和提示全部来自现有运行时状态；箭头上的键都是现有绑定。', 13 * FONT * 0.8, C.c('text.secondary'), 'regular'))
    return dl


def snapshot(s):
    """Synthetic fixture expectation: everything the four surfaces show for one input (proposed and installed)."""
    on = card_on(s)
    return json.loads(json.dumps({'hud': FM.hud(s), 'hudNextInstalled': FM.hud_next_installed(s), 'instrument': FM.instrument(s), 'instrumentInstalled': FM.instrument(s, False),
                                  'page': FM.page(s) if FM.pilot(s) else None, 'pageCaptionInstalled': FM.PAGE_CAPTION[FM.page_button(s, False)] if FM.pilot(s) else None,
                                  'cardOn': on, 'card': FM.card(s) if on else None, 'approach': s['approach'], 'rulesOn': sorted(FM.ACTIVE),
                                  'segment': FM.segment(s), 'segmentAvailable': FM.segment(s) != 'none',
                                  'adviceId': (s['approach'] or {}).get('adviceId', 'none'), 'keyRows': [r[0] for r in FM.key_rows(s['view'])]}, ensure_ascii=False))


def state_rows(root):
    rows = []
    for sid, group, name, ex, src, iface, note in ST:
        s = FM.base(**ex); h = FM.hud(s)
        cur = next((r[0] for r in FM.card(s)['rows'] if r[2] == 'current'), '未出发')
        same = lambda a, b: '同' if a == b else b
        rows.append({'stateId': sid, 'group': group, 'name': name, 'mode': h['mode'], 'hudSituation': h['situation'],
                     'hudNext': nxt_text(h['next']), 'hudNextNow': same(nxt_text(h['next']), nxt_text(FM.hud_next_installed(s))),
                     'hudAlert': h['alert'][1] if h['alert'] else '—', 'toast': toast_of(sid) or '—', 'keys': '  '.join('%s %s' % k for k in h['keys']),
                     'instrument': itext(s, True), 'instrumentNow': same(itext(s, True), itext(s, False)),
                     'navPage': page_text(s, True), 'navPageNow': same(page_text(s, True), page_text(s, False)),
                     'tabCard': ('驾驶要点（当前：%s）' % cur) if card_on(s) else '现装详情',
                     'advice': (s['approach'] or {}).get('adviceId', '—'),
                     'codeSource': ' '.join(x or 'MISSING' for x in resolve(root, src)), 'interface': iface or '—', 'note': note})
    return rows


# ------------------------------------------------------------------ P1 formal kit: components, layout, binding slots
SURFACES = ('hud', 'instrument0', 'strip', 'page', 'card')
SEATED_BAND_B1 = [424, 802, 1496, 1080]                                  # ART-UI-01 b1 ui_check.py: main instrument in the seated view (P2 layout.json)


def has_surface(s, surf):
    """strip = the external-view bottom strip with flight readings (整船读数), drawn for every undocked pilot state in the external view."""
    return surf in ('hud', 'instrument0') or (surf == 'page' and FM.pilot(s)) or (surf == 'card' and card_on(s)) or \
        (surf == 'strip' and FM.pilot(s) and not FM.docked(s))


def component(C, surf, sid):
    """One surface of one state as an editable display list: (dl, w, h). The page and card are drawn in their pilot / Tab view."""
    s = st(sid)
    if surf == 'hud':
        _, dl, size = inset(C, 'hud', s, toast_of(sid))
        return dl, size[0], size[1]
    if surf == 'instrument0':
        return S.instrument0(C, FM.instrument(s)), 1024, 512
    if surf == 'strip':
        se = st(sid, view='external')
        dl, box = Hd.strip(C, 0, 0, FM.instrument(se), FM.hud(se)['keys'], True)
        dl = D.shift(dl, -box[0], -box[1])
        return dl, int(math.ceil(box[2] - box[0])), int(math.ceil(box[3] - box[1]))
    if surf == 'page':
        dl, box = nav_page_dl(C, 0, 0, s)
        return dl, 380, int(box[3]) + 2
    dl, box = card_dl(C, 0, 0, st(sid, tab=True))
    return dl, CARD_W, int(box[3]) + 2


def write_components(C, out):
    index = []
    for sid in [r[0] for r in ST]:
        for surf in SURFACES:
            if not has_surface(st(sid), surf):
                continue
            dl, w, h = component(C, surf, sid)
            fields = sorted({p['field'] for p in dl if p.get('field')})
            for res, sc in (('1080p', 1.0), ('720p', 720 / 1080)):
                if surf == 'instrument0' and res == '720p':
                    continue                                             # a 1024 x 512 device screen: same widget px at every resolution
                d = os.path.join(out, 'components', res, surf); os.makedirs(d, exist_ok=True)
                open(os.path.join(d, sid + '.svg'), 'w', encoding='utf-8').write(D.to_svg(dl, w, h, 'ART-UI-03 %s %s %s' % (surf, sid, res), scale=sc))
            index.append({'state': sid, 'surface': surf, 'size': [w, h], 'fields': fields, 'files': ['components/1080p/%s/%s.svg' % (surf, sid)] +
                          ([] if surf == 'instrument0' else ['components/720p/%s/%s.svg' % (surf, sid)])})
    json.dump({'note': 'Editable SVG per state and surface. Text is live (data-field) or fixed copy; icons are reused by path (reused-assets.json). '
                       '720p files keep the 1080p viewBox (Slate DPI 0.667). Rules on: %s' % ', '.join(sorted(FM.ACTIVE)), 'components': index},
              open(os.path.join(out, 'components', 'index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return index


def layout(spec_ui, log):
    quad = screen_quad(spec_ui)
    qbox = [round(min(x for x, _ in quad), 1), round(min(y for _, y in quad), 1), round(max(x for x, _ in quad), 1), round(max(y for _, y in quad), 1)]
    return {'id': 'ART-UI-03 layout', 'rulesOn': sorted(FM.ACTIVE),
            'units': {'hud': 'Slate units, 1920x1080 reference, DPI = shortest side / 1080 (720p = 0.667); font sizes in pt (px = pt x 4/3)',
                      'instrument0': '1024x512 widget px (WayfarerInstrument225)'},
            'resolutions': {'1080p': {'size': [1920, 1080], 'scale': 1.0, 'safeMargin': 24}, '720p': {'size': [1280, 720], 'scale': 720 / 1080, 'safeMargin': 16}},
            'hud': {'situation': {'x': 32, 'y': 32, 'w': 360, 'textX': 42, 'situationFontPt': 17, 'nextFontPt': 16, 'nextKeycapPx': 18, 'nextMaxWidth': 304,
                                  'source': 'b1 hud.situation; next line 16 pt = installed NextLine (WayfarerClientHUD.cpp:406)'},
                    'alert': {'center': 960, 'y': 32, 'w': 560, 'h': 48, 'source': 'b1'},
                    'strip': {'walking': 'bottom centre, y = 1048', 'seated': 'bottom-left x = 32 (b1)',
                              'external': 'bottom centre with flight readings (installed FlightStrip, WayfarerClientHUD.cpp:228): mode chip, Eta / bigOffset / speed (— under G10), '
                                          'guide, bearing, brake; components/<res>/strip', 'keys': 'installed KeyBar (WayfarerClientHUD.cpp:247), unchanged'},
                    'toast': {'walking': 'above the strip', 'seated': 'top centre y = 32, or 92 under an alert (b1)'},
                    'page': {'x': 1508, 'y': 32, 'w': 380, 'source': 'b1 page.route; only the main button caption changes (G8)'},
                    'card': {'x': 32, 'y': 'situation bottom + 14', 'w': CARD_W, 'pad': CARD_PAD, 'stepX': CARD_STEP_X, 'fontPt': CARD_PT, 'keycapPx': CARD_KEYCAP_PX,
                             'rows': 'title, 4 steps (32 px), rule, recommend, key lines (IF-23 rows of this view), manual note, rule, quantum fact',
                             'keyLines': FM.KEY_LINES, 'keyGlyph': FM.KEY_GLYPH, 'keyText': '<keys joined by space (vertical: " / "), travel shows only C> <label>; rows joined by " · "',
                             'source': 'b1 detail overlay position, ART-UI-03 width'},
                    'seatedSafeBand': {'b1': SEATED_BAND_B1, 'projectedInstrument': qbox, 'rule': 'no HUD box may enter either rectangle in the seated view'}},
            'instrument0': {'canvas': [1024, 512], 'source': 'installed coordinates, WayfarerInstrument225.h:40-59',
                            'bandA': {'etaLabel': {'text': '至进近点 约', 'at': [20, 104], 'pt': 28}, 'eta': {'at': [20, 164], 'pt': 96, 'unit': '秒'},
                                      'progressLabel': {'copyId': 'pfd.progress.whole', 'at': [300, 104], 'pt': 28}, 'progressBar': [300, 146, 188, 14],
                                      'rejoin': {'label': '偏离航路', 'labelAt': [20, 104], 'value': 'Metres(Offset)', 'valueAt': [20, 164], 'pt': 96, 'color': 'Warn',
                                                 'note': 'G6: replaces the 0 m/s speed while returning; the 偏离航路 row at y 360 is not drawn twice'},
                                      'speedUnknown': {'text': '—', 'at': [20, 150], 'pt': 104, 'color': 'Dim', 'note': 'G10: same style as docked'}},
                            'legs': {'boxes': [[540, 240, 150, 48], [696, 240, 150, 48], [852, 240, 150, 48]], 'current': 'IF-22 segment when G9 is on'}},
            'boards': {e['board']: {'view': e['view'], '1080p': e['boxes'], '720p': e['boxes720']} for e in log}}


def contract_defs(src, root):
    """(ff_contract.json, the contract's fieldDefinitions) - definitions only when the contract file matches its recorded SHA."""
    cpath = os.path.join(src, 'ff_contract.json')
    contract = json.load(open(cpath, encoding='utf-8')) if os.path.isfile(cpath) else None
    if not contract:
        return None, {}
    p = os.path.join(root, contract['contract']['path'])
    if not os.path.isfile(p) or U.sha(p) != contract['contract']['sha256']:
        return contract, {}
    return contract, json.load(open(p, encoding='utf-8')).get('fieldDefinitions', {})


def field_key(sl, f):
    return f.get('contractKey', '%s.%s' % (sl['widget'], f['name']))


def bindings(src, root):
    """Binding slots with Codex's field names (and value domains) applied from ff_contract.json; unmapped fields stay pending."""
    slots = json.load(open(os.path.join(src, 'ff_slots.json'), encoding='utf-8'))
    contract, defs = contract_defs(src, root)
    fmap = (contract or {}).get('fields', {})
    out, pending = [], 0
    for sl in slots['slots']:
        fields = []
        for f in sl['fields']:
            key = field_key(sl, f)
            if f['kind'] == 'pending' and key in fmap:
                f = dict(f, kind='contract', final=fmap[key], contractKey=key, definition=defs.get(key))
            pending += f['kind'] == 'pending'
            fields.append(f)
        out.append(dict(sl, fields=fields, ruleOn=sl['rule'] is None or sl['rule'] in FM.ACTIVE))
    return {'id': 'ART-UI-03 bindings', 'contract': (contract or {}).get('contract'), 'baseContract': (contract or {}).get('baseContract'), 'pendingFields': pending,
            'rulesOn': sorted(FM.ACTIVE), 'keys': {'rows': [{'actionId': a, 'keys': k, 'labelCopyId': 'detail.flight.guide.key.' + a, 'contexts': list(c)} for a, k, _, c in FM.KEYS],
                                                    'glyph': FM.KEY_GLYPH, 'cardLines': FM.KEY_LINES}, 'bindings': out}


COLS = ['stateId', 'group', 'name', 'mode', 'hudSituation', 'hudNext', 'hudNextNow', 'hudAlert', 'toast', 'keys', 'instrument', 'instrumentNow', 'navPage', 'navPageNow',
        'tabCard', 'advice', 'codeSource', 'interface', 'note']


def main(src, out, root):
    spec_ui, icons, reused, extra = U.load(src, root)
    C = S.Ctx(spec_ui['tokens'], icons)
    for sub in ('previews', 'copy', 'flow', 'reports', 'source'):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
    log = []
    for b in BOARDS:
        board(C, root, spec_ui, out, b, log)
    srows = state_rows(root)
    write_csv(os.path.join(out, 'state-table.csv'), srows, COLS)
    cp = json.load(open(os.path.join(src, 'ff_copy.json'), encoding='utf-8'))
    json.dump(cp, open(os.path.join(out, 'copy', 'copy-table-ff.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_csv(os.path.join(out, 'copy-table.csv'), [dict(r, codeSourceLines=' '.join(x or 'MISSING' for x in resolve(root, r['codeSource']))) for r in cp['rows']],
              ['id', 'status', 'replacedBy', 'surface', 'scene', 'replaces', 'old', 'new', 'fields', 'key', 'interface', 'codeSourceLines', 'note'])
    write_csv(os.path.join(out, 'ownership.csv'), ownership_rows(root), ['item', 'owner', 'alsoShown', 'field', 'codeSource', 'interface'])
    for sub in ('states', 'expected'):
        os.makedirs(os.path.join(out, 'fixtures', sub), exist_ok=True)
    for sid, group, name, ex, src_, iface, note in ST:                  # synthetic fixtures: input = existing runtime fields, expected = the four surfaces
        json.dump({'id': sid, 'name': name, 'input': ex}, open(os.path.join(out, 'fixtures', 'states', sid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        json.dump(dict(snapshot(FM.base(**ex)), toast=toast_of(sid)), open(os.path.join(out, 'fixtures', 'expected', sid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(out, 'fixtures', 'cases'), exist_ok=True)
    for cid, title, inp, exp in CASES:                                   # E232 cross-boundary fixtures: input, contract expectation, model output
        src_ = 'ART-UI-03-MAIN232 E232-' + cid[:4] if cid.startswith('FF') else 'ART-UI-03-MAIN232-ADDENDUM stateChanges.additionalFixtures'
        json.dump({'id': cid, 'title': title, 'contract': src_, 'input': inp, 'expect': exp, 'output': snapshot(FM.base(**inp))},
                  open(os.path.join(out, 'fixtures', 'cases', cid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    fdl = flow_dl(C)
    open(os.path.join(out, 'flow', 'flow-diagram.svg'), 'w', encoding='utf-8').write(D.to_svg(fdl, 1920, 820, 'ART-UI-03 flow'))
    D.render(fdl, 1920, 820).convert('RGB').save(os.path.join(out, 'flow', 'flow-diagram.png'), optimize=True)
    flow = {'id': 'ART-UI-03-P0', 'title': '首次驾驶与进近停靠 · 简洁引导方案', 'note': 'Plan only. Every state, key and reading exists in the current runtime (WayfarerFlight / WayfarerStellarTransit / '
            'WayfarerQuantum / WayfarerNavigationGuide / WayfarerApproachFeedback / WayfarerInterface225 / WayfarerInstrument225 / WayfarerClientHUD). "Now" columns = installed code.',
            'surfaces': {'hud': '情况行（模式 · 目的地）、下一步（驾驶视角只放导航页没有的进近建议）、警示条、按键条、通知；整船视角底部条另带飞行读数',
                         'instrument0': '模式、速度或至进近点秒数与全程进度、制动距离、引导点（种类 · 距离 · 方位）、泊位高差与横偏、目的地、导航接管状态、三段航程、偏离航路',
                         'navPage': '目的地、启航 / 导航接管 / 自动停靠 / 自动着陆（C）、制动（X）、离座或进入船内（E）、不能启航的原因',
                         'tabCard': 'Tab 详情顶部的驾驶要点：本程四步与当前步、首航建议、键位、手动与导航的关系、本程量子秒数'},
            'rules': [{'id': i, 'rule': r} for i, r in RULES], 'interfaces': [{'id': i, 'need': n, 'detail': d} for i, n, d in IFS],
            'states': [{'id': r[0], 'group': r[1], 'name': r[2], 'example': r[3], 'codeSource': r[4], 'interface': r[5], 'note': r[6], 'transition': TRANSITION.get(r[0])} for r in ST],
            'coverage': COVER, 'boards': {b['id']: {'state': b['state'], 'insets': [i[1] for i in b['insets']]} for b in BOARDS},
            'diagram': {'nodes': {k: {'name': v[2], 'look': v[3]} for k, v in FLOW_NODES.items()}, 'edges': [{'from': f, 'to': t, 'input': l} for f, t, l in FLOW_EDGES]}}
    json.dump(flow, open(os.path.join(out, 'flow', 'ff_flow.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'note': 'Read-only inputs by path and SHA-256 (no new PNG / FBX).', 'assets': reused,
               'screenshots': [{'path': p, 'sha256': U.sha(os.path.join(root, p))} for p in SHOTS.values()], **extra},
              open(os.path.join(out, 'reused-assets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for f in os.listdir(src):
        if f.endswith(('.py', '.json')):
            shutil.copy2(os.path.join(src, f), os.path.join(out, 'source', f))
    if os.path.isfile(os.path.join(src, 'README.md')):
        shutil.copy2(os.path.join(src, 'README.md'), os.path.join(out, 'README.md'))
    json.dump({'note': CAPTION, 'sheets': log}, open(os.path.join(out, 'reports', 'sheets.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    comps = write_components(C, out)
    json.dump(layout(spec_ui, log), open(os.path.join(out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.makedirs(os.path.join(out, 'data'), exist_ok=True)
    bd = bindings(src, root)
    for f in ('bindings.json', 'bindings-draft.json'):                  # exactly one of the two, by whether any field is still pending
        if os.path.isfile(os.path.join(out, 'data', f)):
            os.remove(os.path.join(out, 'data', f))
    json.dump(bd, open(os.path.join(out, 'data', 'bindings-draft.json' if bd['pendingFields'] else 'bindings.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    shutil.copy2(os.path.join(src, 'ff_rules.json'), os.path.join(out, 'data', 'rules.json'))
    print('FF_BUILD ok', len(log), 'boards', len(ST), 'states', len(cp['rows']), 'copy rows', len(comps), 'components', bd['pendingFields'], 'pending fields',
          'rules on', ','.join(sorted(FM.ACTIVE)))


if __name__ == '__main__':
    main(*sys.argv[1:4])
