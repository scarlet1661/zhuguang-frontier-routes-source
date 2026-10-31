# ART-WORLD-02 P1 (Claude): two review boards from the CPU renders and the build data.
#   W02P1-1-keyframes.png   8 keyframes: the same native ship position, current-default (MAIN262 50 Hz run) vs proposed chase (MAIN263
#                           candidate, not installed), 180 m and 95 m out, both stations
#   W02P1-2-modules.png     6 diagnostic views (not default cameras) + per-station numbers (LOD triangles vs budget, collision proposals,
#                           units, chunks, mounts / supports)
# Usage: python w02m_boards.py <work dir>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
WORK = sys.argv[1]; J = lambda *p: json.load(open(os.path.join(WORK, *p), encoding='utf-8'))
KF, BJ = J('data', 'keyframes.json'), J('data', 'build.json'); SC = J('reports', 'selfcheck.json')
FONT = 'C:/Windows/Fonts/msyh.ttc'; f = lambda s: ImageFont.truetype(FONT, s); BG, FG, DIM = (14, 16, 20), (232, 236, 240), (160, 168, 178)
CN = {'meadow': '麦穗站', 'relay': '远望站'}; os.makedirs(os.path.join(WORK, 'boards'), exist_ok=True)
# ---- board 1
TW, TH = 800, 450; W = 40 + 2 * TW + 20; H = 130 + 4 * (TH + 70) + 20; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((24, 14), 'ART-WORLD-02 P1 · 同一船位的 CPU 对照：现装默认镜头 vs 追尾候选（两站，离泊位 180 m / 95 m）', font=f(26), fill=FG)
d.text((24, 56), '左：当前默认（MAIN262 冻结参照，原生 50 Hz 到港帧）；右：追尾候选（MAIN263 原生帧，默认未启用、未安装）。两边船位取自同一条原生航迹，镜头看向船心 +1 m，FOV 52。', font=f(15), fill=DIM)
d.text((24, 82), 'CPU Cycles 预览（LOD0 + 链接的现装机库参照 + K-01 参照船体），不是 Unreal / GPU 画面；灯的预览亮度压到 8，最终亮度归工程。', font=f(15), fill=DIM)
y = 130
for st in ('meadow', 'relay'):
    for tag in ('180m', '95m'):
        for k, mode in enumerate(('default', 'chase')):
            fr = next(x for x in KF['frames'] if x['id'] == '%s_%s_%s' % (st, tag, mode)); x0 = 40 + k * TW
            im.paste(Image.open(os.path.join(WORK, 'previews', fr['id'] + '.png')).convert('RGB').resize((TW - 10, TH - 6)), (x0, y + 40))
            lab = '%s · %s · %s' % (CN[st], '当前默认' if mode == 'default' else '追尾候选（未安装）', '离泊位 %.0f m' % fr['shipSiteM'][1])
            d.text((x0, y + 4), lab, font=f(17), fill=(240, 200, 120) if mode == 'chase' else FG)
            d.text((x0, y + TH + 36), '相机 (%.1f, %.1f, %.1f) m · 吊臂 %.1f m · 帧 %d / %.2f s' % (*fr['cameraSiteM'], fr['boomM'], fr['index'], fr['timeS']), font=f(13), fill=DIM)
        y += TH + 70
im.save(os.path.join(WORK, 'boards', 'W02P1-1-keyframes.png'), optimize=True)
# ---- board 2
TW, TH = 620, 349; W = 40 + 3 * TW + 40; H = 120 + 2 * (TH + 250) + 20; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((24, 14), 'ART-WORLD-02 P1 · 两站近景模块（诊断视角，非默认机位）与交付数字', font=f(26), fill=FG)
d.text((24, 56), '麦穗站（农业货运与轨道转运）：温室筒、中轴节点段、集装箱堆场与吊臂；远望站（观测、通信与边境补给）：通信桁架、三面天线、环天线与散热扇、补给舱与补给臂。', font=f(15), fill=DIM)
d.text((24, 80), '门楣站牌 / 信标皮按 MAIN262 挂点（≤ 5 cm，无碰撞）；可选进近冠由四脚支撑落在 23.10 m 屋顶（例外棱柱内）。CPU 预览，不是 GPU 结论。', font=f(15), fill=DIM)
res = {r['check']: r for r in SC['results']}; B = res['budgets']
y = 120
for st in ('meadow', 'relay'):
    for k, v in enumerate(('overview', 'mouth', 'modules')):
        x0 = 40 + k * TW; im.paste(Image.open(os.path.join(WORK, 'diagnostic', '%s_%s.png' % (st, v))).convert('RGB').resize((TW - 10, TH - 6)), (x0, y + 36))
        d.text((x0, y + 4), '%s · 诊断：%s' % (CN[st], {'overview': '全站', 'mouth': '门口（站牌 / 信标 / 冠与支撑）', 'modules': '主识别模块'}[v]), font=f(16), fill=FG)
    tri = B['triangles'][st]; bud = B['budgets'][st]; units = [u for u in BJ['units'] if u['station'] == st]
    lines = ['三档三角：LOD0 %d / %d · LOD1 %d / %d · LOD2 %d / %d（上限，含冠与支撑）' % (tri[0], bud[0], tri[1], bud[1], tri[2], bud[2]),
             '碰撞提案 %d / 128（盒 + 精确凸包，≤ 64 顶点）· 单元 %d 个（逻辑件 %d + 冠支撑；玻璃子件 %d；空间子块 %d）' % (
                 res['collisionProposals']['counts'][st], len(units), len({u['logical'] for u in units}), sum(u['child'] == 'Glass' for u in units),
                 sum(u['chunk'] is not None for u in units)),
             '自检：%s' % ' · '.join('%s %s' % (r['check'], '通过' if r['ok'] else '未通过') for r in SC['results'])]
    for i, t in enumerate(lines):
        d.text((40, y + TH + 50 + 26 * i), t, font=f(15), fill=FG if i < 2 else DIM)
    y += TH + 250
im.save(os.path.join(WORK, 'boards', 'W02P1-2-modules.png'), optimize=True)
print('W02M_BOARDS ok', flush=True)
