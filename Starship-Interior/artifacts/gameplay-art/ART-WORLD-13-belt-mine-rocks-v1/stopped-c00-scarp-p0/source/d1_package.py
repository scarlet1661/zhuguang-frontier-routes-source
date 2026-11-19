# MAIN667 package (Claude): assemble the stopped package from the work dir into <pkg>.building (README written separately before this runs is kept),
# review sheet (annotated, review only), SHA256SUMS over every file. Usage: python d1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
from PIL import Image, ImageDraw, ImageFont
WK, PK = sys.argv[1:3]
cp = lambda a, b: (os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True), shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b)))
cp(r'ev\c00_approach-far_before_real_720.png', r'views\c00_approach-far_before_720.png')
cp(r'ev\c00_approach-far_after_relit_720.png', r'views\c00_approach-far_after_720.png')
cp(r'ev\c00_section_col376.png', r'views\c00-section-col376.png')
cp(r'rnd\c00_approach-far_before_720.png', r'reference\cpu-clay-light\c00_approach-far_before_720.png')
cp(r'rnd\c00_approach-far_after_720.png', r'reference\cpu-clay-light\c00_approach-far_after_720.png')
for a, b in (('sv\\survey.json', 'survey.json'), ('cv\\carve-report.json', 'carve-report.json'), ('measure.json', 'measure.json'), ('ev\\relit-section.json', 'relit-section.json'), ('rnd\\render-record.json', 'render-record-cpu-clay-light.json'), ('params.json', 'carve-params.json')):
    cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'a2_carve.py', 'b1_frames_bl.py', 'c1_measure.py', 'c2_relit_section.py', 'd1_package.py'): cp(f, 'source\\' + f)
# review sheet
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
box = (280, 30, 475, 200); w, h = box[2] - box[0], box[3] - box[1]; Z = 3
rows = [('原图光照（前 = MAIN665 approach-far.png 原样；后 = 同帧按拟合主光重算 C00 明暗，CPU 估算）', r'ev\c00_approach-far_before_real_720.png', r'ev\c00_approach-far_after_relit_720.png'),
        ('参考：工程 MineMouth.blend 黏土掠射光（与拟合主光同在相机一侧），CPU 渲染 48 spp',r'rnd\c00_approach-far_before_720.png', r'rnd\c00_approach-far_after_720.png')]
SW = 40 + 2 * (w * Z + w + 30) + 20; SH = 70 + len(rows) * (h * Z + 80) + 60
im = Image.new('RGB', (SW, SH), (245, 245, 242)); dr = ImageDraw.Draw(im)
dr.text((20, 14), 'MAIN667 C00 近侧断崖 + 岩台 · 2.04 km approach-far 720p · 每组：原大 1 倍 | 3 倍最近邻放大（仅说明用）', fill=(20, 20, 20), font=F)
y = 60
for t, b, a in rows:
    dr.text((20, y), t, fill=(30, 30, 30), font=FS); y += 30; x = 20
    for lab, p in (('前', b), ('后', a)):
        c = Image.open(os.path.join(WK, p)).convert('RGB').crop(box); im.paste(c, (x, y)); im.paste(c.resize((w * Z, h * Z), Image.NEAREST), (x + w + 10, y)); dr.text((x, y + h + 4), lab, fill=(30, 30, 30), font=FS); x += w * Z + w + 30
    y += h * Z + 50
M = json.load(open(os.path.join(WK, r'ev\relit-section.json'), encoding='utf-8'))
dr.text((20, y), '原图光照下三块切面亮度 崖 %.0f / 台 %.0f / 坎 %.0f（未改面 %.0f）；崖-台、台-坎接缝明暗差中位 %.1f 级、p90 %.1f 级（0–255）。D03 未改。' % (
    M['meanLumAfterRelit']['cliff'], M['meanLumAfterRelit']['shelf'], M['meanLumAfterRelit']['upperRiser'], M['meanLumAfterRelit']['untouched'], M['creaseStepContrast']['median'], M['creaseStepContrast']['p90']), fill=(150, 30, 20), font=FS)
os.makedirs(os.path.join(PK, 'views'), exist_ok=True); im.save(os.path.join(PK, 'views', 'review-sheet.png'))
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f == 'SHA256SUMS.txt': continue
        p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), hashlib.sha256(open(p, 'rb').read()).hexdigest()))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (hh, n) for n, hh in L))
print('PKG_OK', len(L) + 1, hashlib.sha256(open(os.path.join(PK, 'SHA256SUMS.txt'), 'rb').read()).hexdigest())
