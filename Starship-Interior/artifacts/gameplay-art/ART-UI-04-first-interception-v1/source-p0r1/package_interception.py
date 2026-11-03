# ART-UI-04-FIRST-INTERCEPTION p0r1 (Claude, MAIN316): freezes staging-p0r1 from work-p0r1 - the sample with its frames, the two 720p
# player images, the sheet, interception.json, the checks, the event mapping events-map.md (written here), reuse.json (which files are
# byte-identical to the frozen staging-p0) and SHA256SUMS.txt - and verifies it. staging-p0 (678f77c8) stays as frozen.
# Usage: python package_interception.py <ART-UI-04-first-interception-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work-p0r1'); PKG = os.path.join(K, 'staging-p0r1'); P0 = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0r1 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(W, 'shots', 'ip-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and all(check['run'].values()), 'interception check did not pass'
D = json.load(open(os.path.join(W, 'interception.json'), encoding='utf-8'))
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
St = {s['id']: s for s in D['states']}
L = ['# 事件映射 · 首次拦截（发现来船 → 选择脱离 → 解除威胁 → 按 C 恢复原航线）', '',
     '本文件由 `source-p0r1/package_interception.py` 按 `interception.json` 写出。画面合成见 `source-p0r1/ip_prep.py`。', '',
     '## p0r1 改了什么', '',
     '- 脱离中（e2）不再画威胁条。局势由红色目标框和距离标签（目标在哪、多近）以及意图坞的「脱离中」进度（自己在做什么）表达，这一刻的主提示只剩意图坞。',
     '- 其余四帧、两张玩家图里的追尾图和样板逻辑都没变；驾驶座图是 e1，也没变。逐个文件与 staging-p0 的比对见 `reuse.json`。',
     '- 取数脚本断言每一刻最多一个主提示（威胁条、意图坞文字、通知三者至多其一；发现来船时意图坞里是两个动作，不算提示）。', '',
     '## 先说结论：哪些是模拟', '',
     '- 现装客户端没有遭遇数据源。`WFEncounterUI::Read(G)` 读的是空 FSource，available = false（%s）。所以威胁条、目标框、意图坞、结束通知全部是**模拟**，按 MAIN241 契约字段和 ART-UI-04 P1-fix2 参考模型画出。' % sl('liveRead'),
     '- **现装**的只有三样：',
     '  - 追尾视角手动驾驶时铭牌上的「导航接管 C」（%s）；' % sl('plateTravel'),
     '  - C 键即 travel 命令；',
     '  - 按 C 后的「导航接管」通知，取自同一次实拍。',
     '- 没有新增按键：选择脱离靠点击（契约绑定为导航命令，keys = null，%s；命令为 %s）；恢复航线用现有的 C。键盘可以用 Tab 把焦点移到两个按钮，再回车。' % (sl('bindingNoKeys'), sl('commands')), '',
     '## 逐屏映射', '', '| 屏 | 视角 | 玩家看到 | 运行时字段与事件（契约） | 来源 | 玩家动作 |', '|---|---|---|---|---|---|']
ROWS = {
    'e1-spotted': ('contact → identified → threat 事件；snapshot.threat = hostile、identity = hostile、track = clear、targetName = 截击艇；target.screen = on、projectedCentre / projectedSize、distanceText = 2.4 km；response.options.escape / defend.available = true', '模拟', '点「脱离」= encounter:escape；「自卫」= encounter:defend（本样板只走脱离）'),
    'e2-escaping': ('intent 事件（escape，%s）；response.intent = escape；escape.escapeState = inProgress，progress = 0.45（%s）；threat = threatening，1.1 km' % (sl('intentEvent'), sl('escapeState')), '模拟', '无；导航执行脱离，离座也继续（continuesWhenAway）'),
    'e3-escaped': ('snapshot.threat = escaped；应对面板收起，只由威胁条说', '模拟', '无'),
    'e4-await-c': ('ended 事件（outcome = escaped，%s）；result.navResume = await_player（%s）；结束通知只由新的 ended 事件触发一次' % (sl('endedEvent'), sl('navResume')), '通知模拟；铭牌「导航接管 C」现装', '按 C = travel'),
    'e5-resumed': ('resumed 事件（actor = player，commandId = travel，destination = 远望站，%s）；navResume = resumed_by_player' % sl('resumedEvent'), 'C / travel 与「导航接管」通知现装；resumed 事件模拟', '无；正常航行，界面不再提示')}
VIEW = {'seated': '驾驶座', 'external': '追尾'}
for sid, (fields, src, act) in ROWS.items():
    s = St[sid]; sf = s['surfaces']
    seen = '；'.join(x for x in (sf['strip'] and '威胁条「%s」' % sf['strip'], sf['target'] and '目标框 %s' % sf['target'], sf['intent'] and '意图坞「%s」' % sf['intent'], sf['toast'] and '通知「%s」' % sf['toast']) if x)
    L.append('| %s | %s | %s | %s | %s | %s |' % (sid, VIEW[s['view']], seen, fields, src, act))
L += ['', '## 画面来源', '',
      '- 驾驶座底图：`Starship-Unreal-Lab/%s`（SHA256 `%s`）。MAIN314 客户端，轨道进近远望站，导航运行中，HUD 只有分页和右上三项。' % (D['seat']['file'], D['seat']['sha256']),
      '- 追尾底图：`Starship-Unreal-Lab/%s`（SHA256 `%s`）。同一次运行，外部视角，制动后手动驾驶，现装铭牌带「导航接管 C」。航速栏是减速中的实测读数。' % (D['chase']['file'], D['chase']['sha256']),
      '- 「导航接管」通知：从 `%s` 同位置截取，贴回驾驶座底图。' % D['toastSource']['file'].split('/')[-1],
      '- 威胁条、目标框、距离标签、意图坞、通知：ART-UI-04 P1-fix2 套件按原样复制到 `source/enckit`，用它的模型和绘制函数生成；贴图用 GP009。',
      '- 拦截艇：GP007-P2 渲染，从预览图抠出（套件 interceptor_sprite）。按实际尺寸绘制：全长 %.1f m，水平视角按 %d° 假设（虚幻默认）。2.4 km 处约 5 px、1.1 km 处约 10 px（1080p），在窗外只是一个小点，由目标框标出。' % (D['interceptor']['lengthM'], D['interceptor']['fovDeg']), '',
      '## 文案调整（建议）', '']
L += ['- `%s`：「%s」改为「%s」。必读要求不用间隔号串碎句。' % (c['id'], c['from'], c['to']) for c in D['copyChanges']]
L += ['- 「脱离 / 自卫」原在导航页的「应对」分组里。这里按 C01-I01 放进意图坞，一次点击，不加面板。', '',
      '## 每屏只留一个主提示', '',
      '| 屏 | 主提示 | 可做的 |', '|---|---|---|',
      '| 发现来船 | 威胁条 | 脱离 / 自卫 |', '| 脱离中 | 意图坞进度 | — |', '| 已脱离 | 威胁条 | — |', '| 遭遇结束 | 铭牌「导航接管 C」 | 按 C |', '| 恢复原航线 | 无，留给窗外 | — |', '',
      '## 给 Codex 的接口与观察', '',
      '1. 接入需要真实的遭遇数据源。现在 Read(G) 恒为 unavailable，这条链在实机上不会出现。',
      '2. 「脱离 / 自卫」的点击入口按 C01-I01 放在意图坞（座舱 874,635–1314,691；外部 874,834–1314,890，Slate 单位）。键盘靠 Tab 到达，不加新键。',
      '3. 追尾视角的结束通知放在铭牌正上方（660,858–1260,907）。现装通知在外部视角会与铭牌上沿重叠，例如 28-06 的「按 C 返回航路」。',
      '4. 拦截艇按实际尺寸只有几像素。是否在远距离加最小可见尺寸或描边，请按实机效果定；本样板只靠目标框。',
      '5. 驾驶座和追尾都需要实拍：遭遇进行中（威胁条 + 目标框 + 意图坞）、脱离中、结束等待 C。', '']
open(os.path.join(W, 'events-map.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'interception-sample.html': os.path.join(W, 'interception-sample.html'), 'events-map.md': os.path.join(W, 'events-map.md'),
         'interception.json': os.path.join(W, 'interception.json'), 'ip-check.json': os.path.join(W, 'shots', 'ip-check.json'),
         'interception-01-链路.png': os.path.join(W, 'interception-01-链路.png')}
for sub in ('frames', 'player'):
    for p in glob.glob(os.path.join(W, sub, '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('frames/') for k in files) == 5 and sum(k.startswith('player/') for k in files) == 2
p0sums = dict((n, h) for h, n in (l.split('  ', 1) for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()))
sha0 = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
reuse = {rel: {'staging-p0': p0sums.get(rel), 'same': p0sums.get(rel) == sha0(src)} for rel, src in files.items()}
json.dump({'note': 'files of staging-p0r1 compared with the frozen staging-p0 (678f77c8) by SHA-256', 'files': reuse}, open(os.path.join(W, 'reuse.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['reuse.json'] = os.path.join(W, 'reuse.json')
changed = sorted(r for r, v in reuse.items() if not v['same'])
assert 'frames/e2-escaping.png' in changed and all(not r.startswith('player/') for r in changed), changed
os.makedirs(PKG)
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert all(sha(os.path.join(PKG, *s['file'].split('/'))) == s['sha256'] for s in D['states'])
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
print('CHANGED vs staging-p0', changed)
for n in sorted(entries):
    if n.startswith('player/'):
        print('PLAYER', n, entries[n])
