# ART-UI-07-WINDOW-DRIVE (Claude, MAIN307 + MAIN308): freezes staging-main308 - the sample, keyframes (1080p upsampled / 720p
# original), readings, first-switch shots, reduced-motion end states, clips, review images, the run / re-flight / frame / measure
# records, drive-sources.md (written here from those records), checks, SHA256SUMS.txt - and verifies it the way handoff.py verify()
# does. The README's check count is filled in from drive-check.json, never typed.
# Usage: python package_drive.py <ART-UI-07-window-motion-v2 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-main308')
if os.path.exists(PKG):
    sys.exit('staging-main308 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'drive-check.json'), encoding='utf-8')); pix = json.load(open(os.path.join(S, 'pixel-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'drive check did not pass'
assert pix['passed'], 'pixel check did not pass'
run = json.load(open(os.path.join(W, 'run.json'), encoding='utf-8')); ref = json.load(open(os.path.join(W, 'reflight.json'), encoding='utf-8'))
man = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8')); R = run['frames']; EV = run['events']
# ---------- drive-sources.md ----------
L = ['# 实测映射 · 窗外连续驾驶样板（MAIN307 r2 连续录像 · MAIN308 现装读数与首次切换）', '',
     '本文件由 `package_drive.py` 按 `run.json`、`reflight.json`、`frames.json` 写出。', '', '## 连续录像（MAIN307 r2）', '',
     '| 项 | 值 |', '|---|---|',
     '| 驾驶座 | `%s`（%s） |' % (man['views']['seat']['dir'], man['views']['seat']['phase']), '| 追尾（新版） | `%s`（%s） |' % (man['views']['chase']['dir'], man['views']['chase']['phase']),
     '| 依据 | `%s`，SHA256 `%s` |' % (run['source']['review'], run['source']['reviewSha256']), '| 客户端 | Wayfarer-Preview-307-r2，exe SHA256 `%s` |' % run['source']['exeSha256'],
     '| 帧 | 每条 311 帧，第 n 帧 = n × 0.08 s，共 24.8 s；两条航迹逐帧相同（船位、速度、朝向、标志位） |',
     '| 每帧 SHA | `frames.json`：原图 PNG 与样板内 WebP 各自的 SHA256 |',
     '| 输入 | `%s`（SHA256 `%s`）：每帧两个 0.04 s 物理步；第 10–19 帧左转满舵 + 推力 45 %%，20–26 帧推力 45 %%，27–56 帧摇杆回正（按当帧朝向变化记为 A / D 深浅），第 57 帧前按 X，第 105 帧前按 C |' % (run['source']['harness'], run['source']['harnessSha256']), '',
     '## 事件帧（从数据里找出，不是手填）', '',
     '| 事件 | 帧 | 时间 | 判据 | 模式 | 航速 | 航速变化 | 距港 | 距港变化 | 按钮文案 |', '|---|---|---|---|---|---|---|---|---|---|']
CRIT = {'yaw': '首个有转向输入的帧', 'back': '首个反向摇杆的帧', 'x': '按 X', 'stop': '首个航速 = 0 且未停靠', 'c': '按 C', 'align': '首个对位标志', 'dock': '停靠 = relay'}
NAME = {'yaw': '偏航', 'back': '回正', 'x': '按 X 当帧', 'stop': '停稳', 'c': '按 C 当帧', 'align': '自动停靠开始', 'dock': '确认停靠'}
cellv = lambda s: s if s and s != '—' else '（空）'
for k in ('yaw', 'back', 'x', 'stop', 'c', 'align', 'dock'):
    n = EV[k]; h = R[n]['helm']
    L.append('| %s | %d | %.2f s | %s | %s | %s | %s | %s | %s | %s |' % (NAME[k], n, n * .08, CRIT[k], cellv(h['mode']), cellv(h['readout']), cellv(h['trend']), cellv(h['range']), cellv(h['closing']), cellv(h['travelCaption'])))
hs = run['helmSource']
L += ['', '- 读数来源：`%s`（SHA256 `%s`，%s），与连续航迹逐帧配对，航速与距港逐位相等。' % (hs['file'], hs['sha256'], hs['source']),
      '- 第 79 帧起「待命」，此前没有；0.6 s 窗口在第 %d 帧积满，「航速变化」变为「静止」。' % hs['moments']['stop']['firstStill'],
      '- 第 310 帧以前没有「已停靠」。第 310 帧航速为「—」，航速变化、距港、距港变化为空：进近读数已收起，样板对应格留空。',
      '- 第 179–225 帧模式为「自动停靠」、航速 0：船在泊位外 90 m 原地掉头，未停靠。', '',
      '## 首次按 V（MAIN308 独立复飞）', '',
      '依据：`%s`（SHA256 `%s`）。两次复飞都从驾驶座出发，导航与连续录像逐帧相同；每张照片的 SHA 已对过。' % (ref['review'], ref['reviewSha256']), '',
      '| 复飞 | 首次 V | 场景 | 档 | 原图 | SHA256 | 遮盖读数图 SHA256 | 遮盖方式 |', '|---|---|---|---|---|---|---|---|']
for fl, F in ref['flights'].items():
    p = next(p for p in F['photos'] if p['n'] == F['first'])
    for r in ('720', '1080'):
        e = p['res'][r]; hd = e['hiding']
        L.append('| %s | 第 %d 帧 | %s | %sp | `%s` | `%s` | `%s` | 页签与命令按边缘补齐，追尾读数板换成空白板 %s |' % (fl, F['first'], F['name'].split(' · ')[1], r, e['png'], e['pngSha256'], e['hiddenSha256'], hd.get('blankPlate')))
L += ['', '样板里，从驾驶座第一次按 V 时：若在第 6 帧，显示复飞 A 首帧；若在第 260 帧，显示复飞 B 首帧。下一帧起回到连续追尾，镜头位置不同，标签随之改为「MAIN307 r2 连续」。', '',
      '## 复飞照片与按键', '', '| 复飞 | 帧 | 视角 | 本帧按键 | 此前按键 | 手动观察 | 现装模式 |', '|---|---|---|---|---|---|---|']
for fl, F in ref['flights'].items():
    for p in F['photos']:
        L.append('| %s | %d | %s | %s | %s | %s | %s |' % (fl, p['n'], '驾驶座' if p['view'] == 'seat' else '追尾', '、'.join(p['inputs']) or '—',
                                                         '、'.join('%d %s' % (m, k) for m, k in p['since']) or '—', '是' if p['manualOrbit'] else '否', p['hud']['mode']))
L += ['', '- 驾驶座照片的遮盖图：仪表屏区域取连续录像同一帧的空屏像素（同一航迹、同一座舱镜头）。1080p 由 720p 放大。',
      '- 两次复飞第 267 帧右键观察（手动观察第 267–277 帧不变），第 270 / 275 帧各按一次 V（观察角度保留），第 278 帧 Home（手动观察清除，此后回到追尾）。',
      '- 连续录像没有手动观察角度的画面，样板只记状态。', '',
      '## P0 时间轴（MAIN306 · Helm306/r2，另列，不混用）', '',
      '窗外 P0（`ART-UI-07-window-motion-v1/staging-p0`）用的是另一趟偏航航迹。两趟起点相同（横偏 -0.13 m，泊位外 296.04 m），但输入不同：P0 从第一步就 A + W 满推力，MAIN307 先由导航航行到第 10 帧，再以 45 % 推力左转。所以同一秒数的船位不同。本包没有用 P0 的画面，也不按相同秒数拼接。', '',
      '| P0 时刻 | 画面 | 船位（P0 回放） |', '|---|---|---|',
      '| 0 s | 实拍 | 中心线上 |', '| 1.2 s | 实拍 | 左偏 8.5 m，泊位在右 30° |', '| 2.2 s | 示意 | 回转中 |', '| 3.2 s | 实拍 | 横偏 1.0 m，泊位在左 2.6° |', '',
      'P0 README 写「8 项」，实际检查器定义并通过 7 项（7/7）；P0 包保持冻结。']
open(os.path.join(W, 'drive-sources.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read(); assert readme.count('@CHECKS@') == 1
readme = readme.replace('@CHECKS@', str(check['checks']))
# ---------- files ----------
files = {'drive-sample.html': os.path.join(W, 'drive-sample.html'), 'drive-sources.md': os.path.join(W, 'drive-sources.md'),
         'drive-check.json': os.path.join(S, 'drive-check.json'), 'pixel-check.json': os.path.join(S, 'pixel-check.json')}
for n in ('run.json', 'reflight.json', 'frames.json', 'measure.json'):
    files[n] = os.path.join(W, n)
for p in glob.glob(os.path.join(W, 'drive-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'clips', '*.mp4')):
    files['clips/' + os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'readings/1080', 'firstswitch/1080', 'firstswitch/720', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('readings/'), count('firstswitch/'), count('reduced/'), count('clips/'), count('drive-0')) == (16, 8, 16, 16, 2, 7), 'unexpected file counts'
os.makedirs(PKG)
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
sums = os.path.join(PKG, 'SHA256SUMS.txt')
open(sums, 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(PKG, *rel.split('/'))), rel) for rel in sorted(files)))
entries = {}
for line in open(sums, encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
size = sum(os.path.getsize(os.path.join(PKG, *n.split('/'))) for n in entries)
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', check['checks'], 'SHA256SUMS', sha(sums))
print('SAMPLE', sha(os.path.join(PKG, 'drive-sample.html')))
