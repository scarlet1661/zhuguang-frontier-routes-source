# ART-UI-10 E325-02 (Claude): freezes the b4 increment into staging-e325 - the rebuilt single-file sample, dr.json, dr-check.json, the
# new b4 player images (720p / 1080p), a before / after board per size, README, reuse.json (the other 22 player images are pixel-equal to
# staging-p0 and reused by SHA) and SHA256SUMS - then verifies. Never touches staging-p0.
# Usage: python dr_e325_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, K = sys.argv[1:3]; SRC = os.path.join(K, 'source-e325'); W = os.path.join(K, 'work-e325'); PKG = os.path.join(K, 'staging-e325'); P0 = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CHK = json.load(open(os.path.join(W, 'dr-check.json'), encoding='utf-8')); assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
p0sums = sha(os.path.join(P0, 'SHA256SUMS.txt')); assert p0sums == '1218a744408bc0323fe0bba5f0516ea19978f259733ba7862cccb88428e7fcb1', 'staging-p0 moved'
D = json.load(open(os.path.join(W, 'dr.json'), encoding='utf-8'))
px = lambda p: np.asarray(Image.open(p).convert('RGB'))
same, changed = {}, {}
for s in D['player']:
    for r in ('720', '1080'):
        rel = 'player/%s-%s.png' % (s, r); a, b = px(os.path.join(P0, *rel.split('/'))), px(os.path.join(W, *rel.split('/')))
        diff = int((np.abs(a.astype(int) - b.astype(int)).max(axis=2) > 0).sum())
        (changed if diff else same)[rel] = diff
assert sorted(changed) == ['player/b4-1080.png', 'player/b4-720.png'], ('only b4 may change', changed)
FONT = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_Medium.ttf')
for r in ('720', '1080'):
    a = Image.open(os.path.join(P0, 'player', 'b4-%s.png' % r)).convert('RGB'); b = Image.open(os.path.join(W, 'player', 'b4-%s.png' % r)).convert('RGB')
    w, h = a.size; gap = 24; top = 56; board = Image.new('RGB', (w * 2 + gap, h + top), (14, 14, 13)); board.paste(a, (0, top)); board.paste(b, (w + gap, top))
    f = ImageFont.truetype(FONT, 26 if r == '1080' else 20); dr = ImageDraw.Draw(board)
    dr.text((8, 14), 'staging-p0 b4：未报价仍可按「确认彻修」', fill=(240, 239, 236), font=f); dr.text((w + gap + 8, 14), 'staging-e325 b4：置灰 + 原因行，取消可用（与 a5p 一致）', fill=(240, 239, 236), font=f)
    board.save(os.path.join(W, 'e325-02-b4-%s.png' % r))
reuse = {'staging-p0 SHA256SUMS': p0sums, 'pixelEqualToP0': {rel: sha(os.path.join(P0, *rel.split('/'))) for rel in sorted(same)}, 'changed': changed}
json.dump(reuse, open(os.path.join(W, 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
readme = '\n'.join(['# ART-UI-10 · E325-02 b4 置灰补丁（staging-e325）', '',
    'MAIN325 回执 E325-02：b4（带钱分支，启明港船坞）港供件和工时都没有报价，「确认彻修」却是可按的主按钮，点了玩家页不变。本补丁让 b4 与 a5p 一致：确认置灰，旁边一行原因「港供件和工时尚未报价。」（a5p 同一句），鼠标和 Enter 都不提交、不改库存、船况和余额；「取消报价」改为真的关闭报价（新的可点状态 b4c：左推进机组 39%、装甲破口待修，「查看报价」回 b4）。价格继续留空。', '',
    '## 文件', '',
    '- `dr-sample.html`、`dr.json`：重建的单文件样板与状态数据（只改 a5p 加原因行、b4、新增 b4c）。',
    '- `player/b4-720.png`、`player/b4-1080.png`：新的无标注玩家图；其余 22 张与 staging-p0 逐像素相同，按 SHA 列在 `reuse.json`。',
    '- `e325-02-b4-720.png`、`e325-02-b4-1080.png`：新旧对照板（对照板有标题，不是玩家图）。', '- `dr-check.json`、`source-e325/`。', '',
    '## 核对', '', '`dr-check.json`：%d 项全过（原 256 项 + E325-02）。新增：b4 按钮为「确认彻修」（灰）与「取消报价」、原因行在；b4 鼠标点灰键与 Enter 都不改变页面与日志；b4 取消 → b4c → 查看报价回 b4；a5p 原因行在、Enter 不提交。' % CHK['checks']])
open(os.path.join(W, 'README-e325.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-e325.md'), 'dr-sample.html': os.path.join(W, 'dr-sample.html'), 'dr.json': os.path.join(W, 'dr.json'),
         'dr-check.json': os.path.join(W, 'dr-check.json'), 'reuse.json': os.path.join(W, 'reuse.json'),
         'player/b4-720.png': os.path.join(W, 'player', 'b4-720.png'), 'player/b4-1080.png': os.path.join(W, 'player', 'b4-1080.png'),
         'e325-02-b4-720.png': os.path.join(W, 'e325-02-b4-720.png'), 'e325-02-b4-1080.png': os.path.join(W, 'e325-02-b4-1080.png')}
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source-e325/' + n] = os.path.join(SRC, n)
assert not os.path.exists(PKG), 'staging-e325 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    h, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
print('PACKAGE', PKG, 'files', len(files) + 1, 'changed', changed, 'reused', len(same), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
