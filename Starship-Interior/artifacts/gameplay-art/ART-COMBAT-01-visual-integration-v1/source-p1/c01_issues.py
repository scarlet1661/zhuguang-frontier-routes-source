# ART-COMBAT-01-P0 (Claude): prioritised issue list derived from the measured data (metrics.json, cameras.json, distance-ladder.json) with
# explicit thresholds, so the validator can recompute every number. Priority follows MAIN249: only interface, collision or normal-view
# problems may block; everything else is ordered after them. Owner = who can act (Codex runtime / UI decision / art).
# Usage: python c01_issues.py <work dir>
import sys, os, json
WORK = sys.argv[1]
J = lambda n: json.load(open(os.path.join(WORK, 'data', n), encoding='utf-8'))
MET = J('metrics.json')['shots']; CAM = {s['id']: s for s in J('cameras.json')['shots']}; LAD = J('distance-ladder.json')['rows']
lad = {(r['view'], r['distanceM']): r for r in LAD}
TH = {'hudOverTarget': 0.25, 'topEdgePx': 140, 'tracerMinPx720': 2.0, 'corePxSmall': 150, 'dashDeltaPx': 12}
I = []


def add(iid, prio, title, evidence, owner, suggestion, blocking=False):
    I.append({'id': iid, 'priority': prio, 'blockingCandidate': blocking, 'title': title, 'evidence': evidence, 'owner': owner, 'suggestion': suggestion})


cov = {k: v['hudOverTarget'] for k, v in MET.items() if v['targetPixels'] and v['hudOverTarget'] >= TH['hudOverTarget']}
page = {k: v['protectedOverTarget'] for k, v in MET.items() if v['targetPixels'] and v['protectedOverTarget'] >= TH['hudOverTarget']}
if page:
    add('C01-I01', 'P1', '座舱视角：目标正好落在现装导航页下，被面板盖住，箭头指进面板',
        {'shots': page, 'hudOverTarget': {k: MET[k]['hudOverTarget'] for k in page}, 'targetCentrePx': {k: CAM[k]['target']['centrePx'] for k in page},
         'rule': 'protectedOverTarget >= %.2f' % TH['hudOverTarget']}, 'UI 决策（Codex / UI-04）',
        '遭遇进行中且目标投影落在导航页内时：收起导航页、或允许目标框画在面板之上、或把应对组移出页面；由运行时按实际面板决定', blocking=True)
top = {k: CAM[k]['target']['centrePx'] for k, v in MET.items() if v['view'] == 'external' and CAM[k]['camera'] == 'default' and v['targetPixels']
       and CAM[k]['target']['centrePx'][1] < TH['topEdgePx'] and v['targetElement'] == 'arrow'}
if top:
    add('C01-I02', 'P1', '外部默认轨道机位：炮塔能射击的目标落在画面顶边，目标框放不下，UI-04 改画的屏外箭头压在可见目标上',
        {'shots': top, 'hudOverTarget': {k: MET[k]['hudOverTarget'] for k in top}, 'field1080': {k: MET[k]['targetField1080'] for k in top},
         'camera': 'OrbitYaw -0.68 / Elevation 0.36 rad (20.6 deg down) / 3100 cm / FOV 52; turret elevation limit -5 deg',
         'rule': 'default external, target on screen with centre y < %d and drawn as arrow' % TH['topEdgePx']}, 'UI 决策（Codex / UI-04）+ 相机',
        '目标在屏内时不画屏外箭头：允许框贴可用区上沿裁切或缩小；或遭遇时把默认轨道仰角压低；箭头只用于真正屏外 / 背后', blocking=True)
small = {k: v['cuePixels'] for k, v in MET.items() if (v['cuePixels']['enemy'] + v['cuePixels']['own'] + v['cuePixels']['hit']) and
         (v['cuePixels']['enemy'] + v['cuePixels']['own'] + v['cuePixels']['hit']) < TH['corePxSmall']}
tr = {'%s %gm' % (r['view'], r['distanceM']): r['tracerWidthPx720'] for r in LAD if r['tracerWidthPx720'] < TH['tracerMinPx720']}
add('C01-I03', 'P2', '正常追逐距离上 GP008 炮火按名义尺寸偏小：曳光在 720p 远段不足 2 px，炮口 / 命中的高亮核心只有几十像素',
    {'corePixelsAlphaGe05': small, 'tracerWidthPx720Below2': tr, 'nominal': 'tracer 400 x 10 cm, muzzle 100 x 60, metal_hit 60 x 100 (effects.json)'},
    'Codex 运行时参数', '按 GP008 README 的接口在运行时放大 SizeCm 宽度或设最小屏幕宽度、调 Intensity；资源不重做')
seat_only_arrow = sorted(k for k, v in MET.items() if v['view'] == 'seated' and v['targetElement'] == 'arrow' and not v['targetPixels'])
add('C01-I04', 'P2', '第一人称座舱只朝前看：发现 / 自卫 / 脱离时目标在后方，只有箭头和距离牌；本船炮塔开火在座舱里始终看不到',
    {'shotsArrowOnly': seat_only_arrow, 'seatFovH': 76, 'turretVisibleFromSeat': any(MET[k]['turretPixels'] for k in MET if MET[k]['view'] == 'seated')},
    '设计（Codex / 策划）', '两种视角的威胁条、应对、组件、距离一致（同一状态）；座舱是否需要额外的自卫反馈（声音、仪表提示）另定，本包不加')
PRB = J('cameras.json')['occlusionProbes']; worst = max(PRB, key=lambda p: p['targetSamplesBlocked'])
add('C01-I05', 'P2', '从左舷一侧的拖拽机位看右舷后方交火时，船体会挡住拦截艇（偏航 %.2f、仰角 %.2f、距离 %d cm 时 %d / %d 个采样点被挡）' %
    (worst['yawRad'], worst['elevationRad'], worst['distanceCm'], worst['targetSamplesBlocked'], worst['samples']),
    {'probes': PRB, 'shot': 'S3-orb (yaw -0.9 / elevation 0.18 / 4000 cm)', 'targetHullOcclusionRays': MET['S3-orb']['targetHullOcclusionRays']},
    'UI 决策（Codex）', '目标被本船遮挡时目标框怎么画（照常、弱化或改箭头）需运行时定义；GP009 / UI-04 现在只看投影')
d = {k: (v['dashTopRenderedPx'], v['dashTopUi04Slate']) for k, v in MET.items() if v['dashTopRenderedPx'] is not None}
dd = max(abs(a - b) for a, b in d.values()) if d else None
add('C01-I06', 'OK', '座舱仪表台上沿：渲染 y %s，UI-04 座舱参考 y %s，差 %s px；应对 / 组件面板在仪表台上方' %
    (next(iter(d.values()))[0] if d else '—', next(iter(d.values()))[1] if d else '—', dd),
    {'dashTop': d, 'maxDeltaPx': dd, 'thresholdPx': TH['dashDeltaPx'], 'ok': dd is not None and dd <= TH['dashDeltaPx']}, '—', '无需改动')
add('C01-I07', 'P3', '敌我炮火用同一套 GP008 序列，只靠运行时 Tint 区分；预演用的冷 / 暖色只是示意', {'previewTints': {'enemy': '#FFB46A', 'own': '#BFE8FF'}},
    '设计（Codex / 策划）', '阵营色与亮度由运行时决定后再做 GPU 对照')
add('C01-I08', 'P3', '座舱照明与舱盖玻璃是预演近似：加了一盏注明的补光，玻璃按透明处理', {'light': 'Cockpit_fill (preview, seated shots only)', 'glass': 'K01_canopy_glass_preview'},
    'Codex GPU', '在实机按 WFLighting 的乘员视角照明和真实玻璃材质复核可读性')
add('C01-I09', 'OK', '结束阶段（R2）：威胁条与目标框收起，世界中仍可见远去的拦截艇；结束通知一次，导航页给出现装“导航接管 · C”，没有自动恢复',
    {'shots': ['S5-ext', 'S5-sea'], 'targetPx': MET['S5-ext']['targetPixels'], 'toast': J('metrics.json')['hud']['S5-ext']['toast']}, '—', '符合 IF-33，无需改动')
json.dump({'schema': 'combat01-issues/1', 'thresholds': TH, 'rule': 'MAIN249: only interface / collision / normal-view problems may block; others after them',
           'issues': I}, open(os.path.join(WORK, 'data', 'issues.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('C01_ISSUES', [(i['id'], i['priority']) for i in I], flush=True)
