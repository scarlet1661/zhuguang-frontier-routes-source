# ART-NEED-06 (Claude): per-good summary, three separate things (MAIN376 N376-01):
#   1. CPU 模拟可分性 / 低分辨率风险 from data/sim.json - a ranking of how close two icons get under ideal CPU sampling. The bands
#      (sep >= 1.5 高, 1.0-1.5 低分辨率风险, < 1.0 高风险) are NOT calibrated against players and are not a "readable" verdict.
#   2. 人工观察 - what Claude saw in the two CPU stills at Codex's F12 camera (scene rebuild, not a game capture).
#   3. 原生实拍 - pending: Unreal AA / mips / lighting / motion are only settled by Codex on GPU after the labels are installed.
# Normal distance = hold_near / hold_F12 / hold_far (1.3-4.6 m) and port_near (4 m). Faces at >= 80 deg (edge-on) and port_far / port_lane
# (6-10 m) are listed as viewing limits, not label defects. Visibility comes from the proposal's centre-ray test, so a label can be
# partly hidden (the food end face at F12 is: only its band and plate edge show past the foreground pillar).
# Usage: python n06_verdict.py <work dir>
import sys, os, json
W = sys.argv[1]; S = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8'))
GOODS = ['water', 'food', 'medicine', 'ore', 'parts', 'neutral']
NORMAL = ('hold_near', 'hold_F12', 'hold_far', 'port_near'); FAR = ('port_far', 'port_lane')
def grp(c): return 'P3' if c['kind'] == 'P3' else ('P2-square' if c['angle_deg'] < 45 else 'P2-oblique')
def band(v): return '高' if v >= 1.5 else ('低分辨率风险' if v >= 1.0 else '高风险')
cpu = {}
for rng, cams in (('normal', NORMAL), ('far', FAR)):
    for g in GOODS:
        for gr in ('P3', 'P2-square', 'P2-oblique'):
            for res in ('1080', '720'):
                C = [c for c in S['conditions'] if c['camera'] in cams and c['res'] == res and c['angle_deg'] < 80 and grp(c) == gr]
                if not C: continue
                v, k, c = min(((v, k, c) for c in C for k, v in c['sep'].items() if g in k.split('|')), key=lambda t: t[0])
                cpu.setdefault(rng, {}).setdefault(g, {}).setdefault(gr, {})[res] = {
                    'separability': band(v), 'sepMin': v, 'closest': [x for x in k.split('|') if x != g][0], 'at': '%s %s' % (c['camera'], c['label']),
                    'n': len(C), 'iconPxMin': [min(x['iconPx'][0] for x in C), min(x['iconPx'][1] for x in C)], 'bandPxMax': max(x['bandPx'] for x in C)}
EDGE = sorted({(c['camera'], c['label']) for c in S['conditions'] if c['angle_deg'] >= 80})
# 2. Claude's own look at stills/N06_hold_F12_1080.png and _720.png (port-aft bay, Codex F12 camera), at screen pixels and x2 / x3.
OBS = {'water': {'face': 'P2 通道面 B3_J5，4.6 m，65°', 'seen': '1080 能认出水滴，但很小；720 原尺寸只剩小亮形，形状难认'},
       'food': {'face': 'P3 端面 B3_J0，4.4 m，42°', 'seen': '图标被前景立柱挡住，只露色条和底板边（中心射线判为可见）；本机位无法观察'},
       'medicine': {'face': 'P2 通道面 B3_J7，4.5 m，64°', 'seen': '1080 胶囊斜条可认；720 很小，斜条仍可认'},
       'ore': {'face': 'P3 端面 B3_J1 36° / P2 通道面 B3_J1 62°，约 4.1 m', 'seen': '端面 1080 / 720 多面体轮廓清楚；通道面 1080 可认但与齿轮接近，720 原尺寸难与齿轮分开'},
       'parts': {'face': 'P3 端面 B3_J3 35° / P2 通道面 B3_J3 61°，约 4.0 m', 'seen': '端面 1080 / 720 齿轮清楚；通道面 1080 齿形可见，720 原尺寸难与矿料分开'},
       'neutral': {'face': '本机位不可见（B3_J2 被挡）', 'seen': '静帧无观察；图集中为空图标格，与五类的差别是「没有图标」'}}
# 3. classification (MAIN376: observable issue / extreme-angle or far limit / insufficient evidence) and the conclusion per good.
CLASS = {'water': ('证据不足', '斜看通道面 720p 很小；无已证实缺陷'), 'food': ('证据不足', '本机位端面被立柱遮挡，斜看通道面靠近矿料（CPU）；无已证实缺陷'),
         'medicine': ('证据不足', '斜看 720p 很小但仍可认；无已证实缺陷'),
         'ore': ('可观察问题（低分辨率风险）', '斜看通道面 720p 与配件难分；端面清楚。未证明须改图'),
         'parts': ('可观察问题（低分辨率风险）', '斜看通道面 720p 与矿料难分；端面清楚。未证明须改图'), 'neutral': ('证据不足', 'CPU 可分性高；静帧无观察；无已证实缺陷')}
LIMITS = ['与面法线夹角 ≥ 80° 的侧视面（%d 处，如货舱近处端面、矿港搬运车通道）：同一箱另一面才是要看的面' % len(EDGE),
          '矿港 6–10 m（服务台、搬运车通道）：各类只剩色块或侧视，旧提案定为靠 HUD / 运行时文字',
          '斜看或远处色条不足 1 px：色条只是辅助，不构成扩大挂点或加字的理由',
          '具体机位的结构遮挡（F12 机位食品端面被立柱挡住）：属机位与摆放，不是货签缺陷']
json.dump({'note': 'cpu = CPU simulation separability, uncalibrated against players, not a readability verdict; observations = Claude looking at two CPU stills '
                   '(scene rebuild, not a game capture); native = pending Codex GPU capture after installation',
           'cpuBands': 'sep >= 1.5 高; 1.0-1.5 低分辨率风险; < 1.0 高风险 (uncalibrated)', 'normalCameras': NORMAL, 'farCameras': FAR, 'edgeOnSkipped': [list(x) for x in EDGE],
           'cpu': cpu, 'observations': OBS, 'classification': {g: {'class': CLASS[g][0], 'conclusion': CLASS[g][1], 'native': '待 Codex GPU 实拍'} for g in GOODS},
           'limits': LIMITS, 'defectProven': False},
          open(os.path.join(W, 'data', 'verdict.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for g in GOODS:
    n = cpu['normal'][g]
    print('%-8s %s | %s' % (g, CLASS[g][0], '  '.join('%s %s/%s(%.2f,%.2f)' % (gr, n[gr]['1080']['separability'], n[gr]['720']['separability'], n[gr]['1080']['sepMin'], n[gr]['720']['sepMin']) for gr in n)))
print('N06_VERDICT_OK edge-on skipped', len(EDGE))
