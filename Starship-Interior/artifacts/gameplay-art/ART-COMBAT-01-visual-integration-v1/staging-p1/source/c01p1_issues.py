# ART-COMBAT-01-P1 (Claude): P1 issue list from metrics-p1.json / ui-audit-p1.json / layout-p1.json - the P0 issues re-measured at the same
# cameras with the MAIN251 decisions (resolved / accepted / Codex runtime / GPU pending), the measured layout conflict and the P1 rule checks,
# with explicit thresholds the validator recomputes. Priority as MAIN249: only interface / collision / normal-view problems block.
# Usage: python c01p1_issues.py <work dir>
import sys, os, json
WORK = sys.argv[1]
J = lambda n: json.load(open(os.path.join(WORK, 'data', n), encoding='utf-8'))
MET = J('metrics-p1.json')['shots']; LAD = J('distance-ladder.json')['rows']; AUD = J('ui-audit-p1.json')['shots']; LAY = J('layout-p1.json')
TH = {'hudOverTargetResolved': 0.05, 'strokeInsideOpaquePx': 1e-6, 'tracerMinPx720': 2.0}
I = []


def add(iid, prio, title, evidence, owner, note, kind='issue'):
    I.append({'id': iid, 'priority': prio, 'kind': kind, 'blockingCandidate': prio == 'P1', 'title': title, 'evidence': evidence, 'owner': owner, 'note': note})


def ov(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


s2 = MET['S2-sea']
add('C01-I01', 'RESOLVED' if s2['hudOverTarget'] <= TH['hudOverTargetResolved'] and s2['pageMode'] == 'compact' else 'P1',
    '座舱 S2：遭遇中收起常驻导航正文，只留六个导航入口与 C / X / E，脱离 / 自卫移入意图坞；目标不再被面板盖住（HUD 压目标 %.0f%% → %.1f%%）'
    % (100 * s2['p0']['hudOverTarget'], 100 * s2['hudOverTarget']),
    {'shot': 'S2-sea', 'before': s2['p0']['hudOverTarget'], 'after': s2['hudOverTarget'], 'pageMode': s2['pageMode'], 'target': s2['policy']['mode'],
     'threshold': TH['hudOverTargetResolved']}, 'Claude（P1 布局，MAIN251 界限）', '玩家主动打开的导航页（S2-sea-page）不强关，面板下的框线不画；结束后恢复普通导航，不自动接管')
conf = LAY['conflicts']
add('C01-P1-C1', 'P2' if conf else 'OK', '外部视角 C / X / E 一行放不进 existingActions [1508,212,1888,260]：现有文案在字号下限内也需更宽' if conf else 'C / X / E 一行放得下',
    {'conflicts': conf, 'drawnFallback': next((AUD[k]['actions'] for k in AUD if AUD[k]['actions'] and AUD[k]['actions']['conflict']), None)},
    'Codex 决定', '没有缩到 720p 主字号下限 14 px 以下；关键帧里向左加宽示意（不向下长：S2-sea 目标就在 y 260 以下），三个界限外的选择交 Codex', kind='layout-conflict')
top = {k: (MET[k]['p0']['targetElement'], MET[k]['policy']['mode'], MET[k]['p0']['hudOverTarget'], MET[k]['hudOverTarget']) for k in ('S1-ext', 'S3-ext', 'S4-ext')}
arrows_on = sorted(k for k, m in MET.items() if m['arrowWhileOnScreen'])
add('C01-I02', 'RESOLVED' if not arrows_on and all(v[1] == 'frame' and v[3] <= TH['hudOverTargetResolved'] for v in top.values()) else 'P1',
    '外部默认机位顶边目标：真实位置框，越界与压面板的折线裁切，不再画屏外箭头；全部镜头屏内箭头 %d 处' % len(arrows_on),
    {'shots': {k: {'p0': v[0], 'p1': v[1], 'hudOverTargetBefore': v[2], 'after': v[3]} for k, v in top.items()}, 'arrowWhileOnScreen': arrows_on},
    'Claude（P1 规则 = Combat251Policy.target_layout）', '默认轨道仰角不改；顶边目标的上折角被威胁条或屏幕边裁掉是预期')
occ = MET['S3-occ']
add('C01-I05', 'RESOLVED' if occ['policy']['reason'] == 'own-hull-occlusion' and occ['policyLines'] == 0 else 'P2',
    '本船遮挡：中心射线被船壳挡住时不画穿船框，威胁条与跟踪状态保留（S3-occ，%d / 9 采样点被挡）' % round(9 * (occ['targetHullOcclusionRays'] or 0)),
    {'shot': 'S3-occ', 'policy': occ['policy'], 'centreOccluded': occ['targetCentreOccluded']}, 'Claude（P1 规则）', '运行时需提供实际可见性（本包用标注为合成的 CPU 射线）；缺可见性 = 未知，不等于船壳无遮挡')
stroke = {k: m['frameStrokeInsideOpaquePx'] for k, m in MET.items() if m['frameStrokeInsideOpaquePx'] > TH['strokeInsideOpaquePx']}
add('C01-P1-R1', 'OK' if not stroke else 'P1', '目标框线段不落在任何不透明面板 / 仪表区上（含 1 px 余量）', {'violations': stroke}, '—', '由 present() 裁切保证')
bad_arrow = sorted(k for k, m in MET.items() if m['arrow'] and any(ov(r, b) for r in [m['arrow']['arrow']] + ([m['arrow']['pill']] if m['arrow']['pill'] else []) for b in m['blockers1080']))
add('C01-P1-R4', 'OK' if not bad_arrow else 'P1', '屏外 / 身后箭头与距离牌不压不透明 UI（视口减实际保护区，不再用固定右边 1484）', {'violations': bad_arrow,
    'arrowShots': sorted(k for k, m in MET.items() if m['arrow'])}, '—', '方向未知不画')
holds = {k: MET[k]['policy']['reason'] for k in ('H-pause', 'H-term')}
add('C01-P1-R2', 'OK' if all(v == 'state-gate' for v in holds.values()) else 'P1', '暂停 / 终端：不画目标与新提示；保存失败：应对暂缓、无新炮火（读档基线见 replay-p1.json）',
    {'holds': holds, 'H-save': {'policy': MET['H-save']['policy'], 'cues': MET['H-save'].get('cuePixels')}}, '—', 'UI-04 N6 / N5 / S3 / R5 门禁原样沿用')
fonts = [dict(f, shot=k) for k, a in AUD.items() for f in a['fonts']]
bad_f = [f for f in fonts if not f['aboveFloor'] or f['fits'] is False]
ctrls = [c for a in AUD.values() for c in a['controls']]
add('C01-P1-R3', 'OK' if not bad_f and all(c['clicks'] == 1 for c in ctrls) else 'P1', '1080p / 720p：P1 文字不低于 720p 下限（主 14 px / 辅 12 px）且放得进按钮 / 区域；按钮一次点击',
    {'textItems': len(fonts), 'violations': bad_f[:6], 'controls': len(ctrls), 'minControl720': [min(c['size720'][0] for c in ctrls), min(c['size720'][1] for c in ctrls)]},
    '—', '实测用 UI-04 冻结字体；Slate 实际排版由 Codex 复核')
tr = {'%s %gm' % (r['view'], r['distanceM']): r['tracerWidthPx720'] for r in LAD if r['tracerWidthPx720'] < TH['tracerMinPx720']}
add('C01-I03', 'P2', 'GP008 按名义尺寸在追逐距离上偏小（曳光 720p 远段不足 2 px）——MAIN251 定为 Codex 运行时调尺寸 / 亮度，不重画贴图；GPU 未验，不写亮度通过',
    {'tracerWidthPx720Below2': tr, 'codexCandidate': 'Deliveries251-20261030/GP008-runtime-candidate.json'}, 'Codex 运行时', '本包不改 GP008，不自定战斗数值')
add('C01-I04', 'ACCEPTED', '座舱看不到后方交火：MAIN251 接受为限制——保留威胁与自卫状态和现有 V 切视角，不做透视、不强切相机',
    {'seatedArrowShots': sorted(k for k, m in MET.items() if m['view'] == 'seated' and m['policy']['mode'] == 'arrow')}, '—', '—')
add('C01-I06', 'NOTE', 'CPU 虚线差异约 3 px 只在 CPU 图上，不是 Slate 通过', {}, 'Codex', 'MAIN251：保留，仅 CPU')
add('C01-I07', 'P3', '敌我炮火只靠运行时 Tint 区分（预演冷 / 暖色仅示意，不新增阵营规则）', {}, 'Codex GPU', 'MAIN251：GPU 时再选色')
add('C01-I08', 'P3', '照明与舱盖玻璃是 CPU 近似（作者补光、替代玻璃），不是 Unreal 实测', {}, 'Codex GPU', 'MAIN251：之后用实际 WFLighting 与现有座舱玻璃复测')
s5 = MET['S5-ext']
add('C01-I09', 'OK' if s5['pageMode'] == 'full' else 'P1', '结束：通知一次，恢复普通导航页，C 只在玩家请求时接管', {'S5-ext': s5['pageMode'], 'S5-sea': MET['S5-sea']['pageMode']}, '—', '不自动航行')
json.dump({'schema': 'combat01p1-issues/2', 'thresholds': TH, 'rule': 'MAIN249: only interface / collision / normal-view problems may block', 'issues': I},
          open(os.path.join(WORK, 'data', 'issues-p1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('C01P1_ISSUES', [(i['id'], i['priority']) for i in I], flush=True)
