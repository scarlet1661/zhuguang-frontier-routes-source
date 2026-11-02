# ART-UI-07 (Claude): MAIN298 order segment - review images and the frozen delivery staging-main298 for resource acceptance.
#   work/m298/m298-01-接单四态-1080p.png   the four states at 1080p (scaled to fit), one real order
#   work/m298/m298-02-接单四态-720p.png    the same four states as real 720p pixels at 1:1
#   staging-main298/                        sample, 1080p / 720p frames, field sources, control map, check result, SHA256SUMS.txt
# The package is written once into a new directory and verified the way Tools/Workflow/handoff.py verify() reads it.
# Usage: python package_m298.py <ART-UI-07 dir>
import sys, os, re, json, shutil, hashlib
from PIL import Image, ImageDraw, ImageFont
K7 = sys.argv[1]; W = os.path.join(K7, 'work', 'm298'); S = os.path.join(W, 'shots'); PKG = os.path.join(K7, 'staging-main298')
STATES = [('order-browse', '1 货位不足', '工程物资 20 U，自营占 8 U：余舱还缺 4 U；接取委托带斜纹，给卖配件 / 扩容'),
          ('order-ready', '2 可接', '卖出配件后自营占 4 U：接单后余舱 0 U，接取委托成为主动作'),
          ('order-taken', '3 已接', '委托已接取，可一键装货；其他订单变暗，原因"请先完成当前委托。"'),
          ('work-loadstart', '4 一键装货后', '切到作业台：还要装 20 U，F3 页签挂进度环，启航灰')]
F = {s: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', s) for s in (22, 34)}; FB = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc', 26)
BG, T1, T2, AM = (9, 12, 14), (236, 240, 238), (170, 184, 186), (255, 181, 71)


def sheet(name, title, res, cw, ch):
    gap, lab, top = 16, 50, 74
    im = Image.new('RGB', (2 * cw + 3 * gap, top + 2 * (lab + ch + gap) + gap), BG); d = ImageDraw.Draw(im); d.text((gap, 18), title, font=F[34], fill=T1)
    for i, (s, head, note) in enumerate(STATES):
        x = gap + (i % 2) * (cw + gap); y = top + (i // 2) * (lab + ch + gap)
        d.text((x + 2, y + 10), head, font=FB, fill=AM); d.text((x + 14 + d.textlength(head, font=FB), y + 12), note, font=F[22], fill=T2)
        frame = Image.open(os.path.join(S, res, s + '.png')).convert('RGB')
        im.paste(frame if frame.size == (cw, ch) else frame.resize((cw, ch), Image.LANCZOS), (x, y + lab))
    im.save(os.path.join(W, name)); print('M298', name, im.size)


sheet('m298-01-接单四态-1080p.png', 'MAIN298 接单段：同一张工程物资订单的三态，接单后一键装货切到作业台（1080p，缩放）', '1080', 1152, 648)
sheet('m298-02-接单四态-720p.png', 'MAIN298 接单段：同四个状态的 720p 原始像素（1:1）', '720', 1280, 720)
if os.path.exists(PKG):
    sys.exit('staging-main298 already exists: a frozen package is never rewritten; open a new revision directory')
files = {'main298-sample.html': os.path.join(W, 'c-workbench.html'), 'field-sources.md': os.path.join(W, 'field-sources.md'),
         'control-map.md': os.path.join(W, 'control-map.md'), 'flow-check.json': os.path.join(S, 'm298-flow-check.json'),
         'm298-01-接单四态-1080p.png': os.path.join(W, 'm298-01-接单四态-1080p.png'), 'm298-02-接单四态-720p.png': os.path.join(W, 'm298-02-接单四态-720p.png'),
         'README.md': os.path.join(W, 'README-package.md'), 'shots/720-long/order-ready.png': os.path.join(S, '720-long', 'order-ready.png')}
for s, _, _ in STATES:
    for r in ('1080', '720'):
        files['shots/%s/%s.png' % (r, s)] = os.path.join(S, r, s + '.png')
check = json.load(open(files['flow-check.json'], encoding='utf-8'))
assert check['passed'] and not check['pageErrors'], 'flow check did not pass'
for rel, src in files.items():
    assert os.path.isfile(src), src
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rows = ['%s  %s' % (sha(os.path.join(PKG, *rel.split('/'))), rel) for rel in sorted(files)]
sums = os.path.join(PKG, 'SHA256SUMS.txt'); open(sums, 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
# verify like handoff.py: every manifest row matches, and the directory holds exactly the listed files plus the manifest
entries = {}
for line in open(sums, encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
print('PACKAGE', PKG, 'files', len(entries) + 1, 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'main298-sample.html')))
