# MAIN698 review sheet (Claude, annotated, review only). Usage: python t1_sheet.py <out dir> <ladder691 after.png> <sheet.png>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
O, AF, OUT = sys.argv[1:4]; R = json.load(open(os.path.join(O, 'roof-walk.json'))); ST = json.load(open(os.path.join(O, 'step-check.json'), encoding='utf-8'))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
SH = Image.new('RGB', (1840, 1250), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN698 仓梯顶到检修桥的屋面步行段 · 站点米，现装 011 仓顶 + MAIN641 桥 + MAIN691 梯（只读核对，未加新件；标注仅供审阅）', fill=(20, 20, 20), font=F)
SH.paste(Image.open(os.path.join(O, 'roof-walk-section.png')), (20, 50)); SH.paste(Image.open(os.path.join(O, 'roof-walk-plan.png')), (20, 560))
a = Image.open(AF).convert('RGB'); w = Image.open(os.path.join(O, 'berth-wide_walk_720.png')).convert('RGB'); box = (780, 400, 960, 580)
SH.paste(a.crop(box), (1040, 50)); d.text((1040, 234), 'MAIN691 后图 1 倍', fill=(30, 30, 30), font=FS)
SH.paste(w.crop(box), (1240, 50)); d.text((1240, 234), '同图 1 倍，路线：绿=看得到，红=被梯/桥挡', fill=(30, 30, 30), font=FS)
SH.paste(Image.open(os.path.join(O, 'berth-wide_walk_3x.png')), (1040, 270)); d.text((1530, 270), '3 倍\n(780–940,\n400–560)', fill=(30, 30, 30), font=FS)
seg = R['segments_txt'] if 'segments_txt' in R else '；'.join('s %.1f–%.1f %s %.1f°' % (g['from'], g['to'], '仓顶' if g['on'] == 'roof' else '桥', g['slopeDeg']) for g in R['slopeSegments'])
ROOFMIN = min(p[5] + p[7] for p in R['profile'] if p[4] == 1 and p[0] > 1.0); R['clearWidthM']['roofMinAfterLadderExit'] = round(ROOFMIN, 2)
json.dump(R, open(os.path.join(O, 'roof-walk.json'), 'w'), indent=1)
vis = '、'.join('%.1f–%.1f' % (r['from'], r['to']) for r in R['visibilityRuns'] if r['state'] == 'visible')
txt = ['结论：踏面相连。梯顶出口（仓檐 z 26.05，两根翻檐扶手之间）沿 011 仓顶走 %.1f m 到桥坡尖西南角 (76.25, −87.79)，再上 0.85 m 坡道到桥面 27.25；' % R['roofPartM'],
       '  全程 %.2f m、升 %.2f m（仓顶段升 %.2f m），没有高于 5 cm 的台阶，头顶无遮挡；梯顶落点中点到坡尖直线 %.2f m（MAIN691 所记 4.57 m）。' % (R['pathLengthM'], R['riseM']['startToDeck'], R['riseM']['startToBridgeEntry'], R['chordGooseneckMidToRampTipM']),
       '坡度：' + seg + '；仓顶横坡 ≤ 20°（仓顶面本身约 19.5°）。',
       '净宽：梯顶出口两扶手之间 0.43 m（梯宽本身）；之后仓顶 ≥ %.2f m（一侧到 −15° 装料口凹槽边，另一侧到桥件或桥面边）；桥上 1.52 m。' % ROOFMIN,
       '  梯顶出口前 0.9 m 离檐口不足 1 m，檐口没有护栏（现装如此，未改）。',
       '转身处：桥坡尖 (76.19, −87.87)，1 m 内转约 %.0f°，可用宽 %.1f m；坡道两侧在 x 76.15–77 无栏杆，从侧面踏上坡尖（高出仓顶 2.5–5 cm）。' % (R['turn']['turnDegOver1m'], R['turn']['clearWidthThere']),
       '泊位原图：路线 %.0f%% 采样看得到，仓顶主段 s 2.2–4.7 m 连续可见；梯顶出口被扶手挡，坡尖与坡道被桥栏挡。' % (R['visibleShare'] * 100),
       '  看得到的部分没有断点，所以不加落脚板，本项收口。',
       '备用（只读）：0.40 m 台差在泊位坪南沿 y −60（x −70…70，坪顶 −1.65 → 008 甲板 −2.05），离梯脚约 40 m；现装 belt_mine 行里那里没有踏步件。',
       '  梯脚本身直接落在 008 甲板 −2.05，第一根横档高 0.30 m，没有 0.40 m 台差。']
for i, t in enumerate(txt): d.text((620, 870 + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(OUT); print('SHEET_OK')
