# ART-UI-04-FIRST-INTERCEPTION p0r2 (Claude): freezes staging-p0r2 from work-p0r2 - the sample, the frames of both sizes, the four player
# images, the two review sheets, p0r2.json, the checks, events-map.md (written here from p0r2.json) and SHA256SUMS.txt - and verifies it.
# Refuses to freeze when a base frame or an engine source has changed since pr2_prep.py ran. staging-p0 and staging-p0r1 stay as frozen.
# Usage: python package_p0r2.py <ART-UI-04-first-interception-v1 dir> <游戏 root>
import sys, os, re, json, glob, shutil, hashlib, time
K, ROOT = sys.argv[1:3]; W = os.path.join(K, 'work-p0r2'); PKG = os.path.join(K, 'staging-p0r2')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
if os.path.exists(PKG):
    sys.exit('staging-p0r2 already exists: a frozen package is never rewritten; open a new revision directory')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
check = json.load(open(os.path.join(W, 'shots', 'pr2-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'p0r2 check did not pass'
P = json.load(open(os.path.join(W, 'p0r2.json'), encoding='utf-8'))
moved = [rel for rel, h in P['sourceSha256'].items() if sha(lab(rel)) != h]
moved += [b['file'] for T in P['tiers'].values() for b in T['bases'].values() if sha(lab(b['file'])) != b['sha256']]
moved += ['staging-p0r1'] if sha(os.path.join(K, 'staging-p0r1', 'SHA256SUMS.txt')) != P['p0r1']['sums'] else []
if moved:
    sys.exit('sources changed since pr2_prep.py: %s - run the whole pipeline again' % moved)
sl = lambda *ks: '、'.join('`%s:%d`' % (P['source'][k][0].split('/')[-1], P['source'][k][1]) for k in ks)
T7, T10 = P['tiers']['720'], P['tiers']['1080']
rec = lambda T, e: T['records'][e]
L = ['# 事件映射 · 首次拦截 p0r2（MAIN317 小修）', '',
     '本文件由 `source-p0r2/package_p0r2.py` 按 `p0r2.json` 写出。修补见 `source-p0r2/pr2_prep.py`，样板见 `interception-sample.html`。staging-p0、staging-p0r1 原样保留。', '',
     '## 这一版改了什么', '',
     '- MAIN317 的小修要求：停船后手动待命，主动作只有脱离，解除后才显示 C 接管。',
     '- 底图换成 MAIN317 r5 两次实机运行（720p `%s`，1080p `%s`），可执行文件 SHA-256 `%s…`。' % (T7['run'].split('/')[-1], T10['run'].split('/')[-1], T7['exeSha256'][:16]),
     '- r5 已经原生做到上面三点：遇敌时航行台「手动待命　0 m/s」，遭遇框只有「脱离」，遭遇占用航行台时不画「C 接管」（%s）。r3 的画面还带「C 接管」，r5 不带，所以这处不用修。' % sl('helmOwned', 'helmChip'),
     '- 遭遇框、目标框与距离都是现装画面，保留不动。p0r2 只去掉会形成第二个提示的东西，并把读档后的画面放回存档前的样子。p0r1 自画的威胁条、目标框和意图坞不再使用。', '',
     '## 逐帧', '',
     '| 帧 | 视角 | 实机记录（阶段 / 秒 / 余额） | 玩家看到 | 现装出处 | p0r2 的改动 |', '|---|---|---|---|---|---|',
     '| e1-contact | 驾驶座 | decision / 0 / %d CR；截击艇在画面内（720p %d, %d） | 遭遇框「敌对目标　截击艇」「脱离」；目标框「2.4 km」；航行台「手动待命　0 m/s」 | %s | 无 |' % (
         rec(T7, 'contact')['balance'], round(rec(T7, 'contact')['targetX']), round(rec(T7, 'contact')['targetY']), sl('boxPhases', 'boxContact', 'boxEscape', 'markerRange', 'manualIdle')),
     '| e2-escaping | 驾驶座 | escape / %.2f / %d CR；截击艇已出画（720p x = %d） | 「脱离中　33%%」；航行台「手动　120 m/s」 | %s | 去掉原位置残留的距离字样 |' % (
         rec(T7, 'escaping')['seconds'], rec(T7, 'escaping')['balance'], round(rec(T7, 'escaping')['targetX']), sl('boxProgress', 'markerPhases', 'markerWorld')),
     '| e2b-reopened | 驾驶座 | escape / %.2f / %d CR；同一 epoch，未重抽 | 与 e2 相同 | %s | 去掉读档后的通知和「限速」；720p 遭遇框放回原位 |' % (rec(T7, 'reopened')['seconds'], rec(T7, 'reopened')['balance'], sl('reopenSame', 'boxPadding')),
     '| e4-clear | 追尾 | await / %d / %d CR | 遭遇框「已脱离截击艇」「导航接管　C」 | %s | 去掉读档通知「已载入 …」 |' % (rec(T7, 'clear')['seconds'], rec(T7, 'clear')['balance'], sl('boxClear', 'escapedJournal')),
     '| e5-resumed | 驾驶座 | resolved（按 C 之后；实机这一刻没有截图） | 通知「导航接管」；航行台「轨道进近」「导航接管」 | %s | 720p 与 p0r1 的 e5 逐字节相同；1080p 用同一航行程序的 1080p 帧同法合成 |' % sl('resumeC'), '',
     '遭遇中按 C 无效：导航不能越过威胁（%s）。脱离只能点击，或用 Tab 移到按钮再回车（%s）。没有新增按键。自卫另设里程碑（%s）。' % (sl('noOverride'), sl('escapeClick'), sl('selfDefenceLater')), '',
     '## 改了哪些像素', '',
     '每个改动都是从像素里找出来的矩形，取数脚本断言它在预期位置附近；矩形以外的像素与实机原图逐像素相同。', '',
     '| 尺寸 | 帧 | 矩形 (x0, y0, x1, y1) | 去掉什么 | 方法 | 改动像素 |', '|---|---|---|---|---|---|']
WHAT = {('e2-escaping', 'shift'): '残留的距离字样', ('e2b-reopened', 'vertical'): '画在上方的遭遇框', ('e2b-reopened', 'paste'): '遭遇框放回原位（取同一运行 e2 的同一块）', ('e4-clear', 'shift'): '读档通知「已载入 …」'}
HOW = {'shift': '同一帧同一行旁边的空白天空', 'vertical': '上下两行之间的天空渐变', 'paste': '同一运行 e2 同一位置的像素'}
for t, T in (('720p', T7), ('1080p', T10)):
    for p in T['patches']:
        what = WHAT.get((p['frame'], p['method'])) or ('「限速」' if p['rect'][2] - p['rect'][0] < 80 else '读档通知「舷梯收拢中 · 推进锁定」等')
        L.append('| %s | %s | %s | %s | %s | %d |' % (t, p['frame'], tuple(p['rect']), what, HOW[p['method']], p['changed']))
L += ['', '对照：`p0r2-对照-720p.png`、`p0r2-对照-1080p.png`，上面是实机原图，下面是 p0r2，改动处只在拼板上框出。', '',
      '## 底图', '']
for t, T in (('720p', T7), ('1080p', T10)):
    L.append('- %s：%s' % (t, '；'.join('`%s` `%s…`' % (b['file'].split('/')[-1], b['sha256'][:16]) for b in T['bases'].values())) + '（`Starship-Unreal-Lab/%s/`）。' % T['run'])
    L.append('  - e5：`Starship-Unreal-Lab/%s/` 的 29-03（`%s…`），通知取自 29-02（`%s…`）矩形 %s。' % (T['flight']['program'], T['flight']['29-03'][:16], T['flight']['29-02'][:16], tuple(T['flight']['notice'])))
L += ['', '## 给 Codex 的观察', '',
      '1. 截击艇出画后，世界空间目标框的距离字样在原位置留下半透明、被裁掉的「2.4…」（720p、1080p 脱离中两帧都有；记录里截击艇 x = %d / %d，已在画面外）。建议出画时一起隐藏距离字样，或改为屏幕边缘指示（%s）。' % (round(rec(T7, 'escaping')['targetX']), round(rec(T10, 'escaping')['targetX']), sl('markerWorld')),
      '2. 脱离中读档后，两次运行都弹出「舷梯收拢中 · 推进锁定」，页签旁出现「限速」；1080p 那次还有「已载入 · 手动驾驶 · 远望站」。航行中不该出现舷梯和推进锁定，疑似读档时恢复了停靠状态。',
      '3. 720p 那次读档后，遭遇框画在上方：这是未就座时的高度（%s），1080p 那次则在原位。读档后恢复就座状态，两次运行的时序不同。' % sl('boxPadding'),
      '4. 解除后追尾画面里，读档通知「已载入 …」与遭遇框同屏。建议遭遇框在场时不弹载入通知。',
      '5. `EncounterOwnsHelm` 只覆盖 decision、escape。解除后（await）回到驾驶座时，航行台的「C 接管」会与框里的「导航接管　C」同时出现。两处指向同一动作，可以接受；若只留一处，await 时也可隐藏小牌（%s）。' % sl('helmOwned'),
      '6. 本包不画额外目标框：目标框与距离已是现装画面。记录现在带截击艇的屏幕坐标（%s），以后的画面可以直接对位。' % sl('targetRecorded'), '']
open(os.path.join(W, 'events-map.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'interception-sample.html': os.path.join(W, 'interception-sample.html'), 'events-map.md': os.path.join(W, 'events-map.md'), 'p0r2.json': os.path.join(W, 'p0r2.json'),
         'pr2-check.json': os.path.join(W, 'shots', 'pr2-check.json'), 'p0r2-对照-720p.png': os.path.join(W, 'p0r2-对照-720p.png'), 'p0r2-对照-1080p.png': os.path.join(W, 'p0r2-对照-1080p.png')}
for t in ('720', '1080'):
    for p in glob.glob(os.path.join(W, 'frames', t, '*.png')): files['frames/%s/%s' % (t, os.path.basename(p))] = p
for p in glob.glob(os.path.join(W, 'player', '*.png')): files['player/%s' % os.path.basename(p)] = p
assert sum(k.startswith('frames/') for k in files) == 10 and sum(k.startswith('player/') for k in files) == 4
assert all(sha(os.path.join(W, *f['file'].split('/'))) == f['sha256'] for T in P['tiers'].values() for f in T['frames'].values())
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):   # the rename once hit WinError 5 (ART-UI-04 P1); retry a few seconds later
    try: os.rename(tmp, PKG); break
    except PermissionError:
        if i == 5: raise
        time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)', line); assert m, line; entries[m[2]] = m[1]
actual = {os.path.relpath(os.path.join(a, n), PKG).replace('\\', '/') for a, _, ns in os.walk(PKG) for n in ns}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
assert all(sha(os.path.join(PKG, *n.split('/'))) == d for n, d in entries.items())
assert entries['frames/720/e5-resumed.png'] == P['p0r1']['e5']
size = sum(os.path.getsize(os.path.join(PKG, *n.split('/'))) for n in entries)
print('PACKAGE', PKG, 'files', len(entries) + 1, '%.1f MB' % (size / 1e6), 'checks', check['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
for n in sorted(entries):
    if n.startswith('player/'):
        print('PLAYER', n, entries[n])
