# ART-UI-02-COLD-REPAIR (Claude, MAIN311): freezes staging-main311 - the sample, keyframes and reduced-motion end states (1080p / 720p),
# the review sheets, the clip, the kit renders, the record copy, repair.json, the field mapping repair-fields.md (written here from
# repair.json), the checks and SHA256SUMS.txt - and verifies it. README counts are filled in from the check files, never typed.
# Usage: python package_repair.py <ART-UI-02-cold-repair-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-main311')
if os.path.exists(PKG):
    sys.exit('staging-main311 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'repair-check.json'), encoding='utf-8')); pix = json.load(open(os.path.join(S, 'pixel-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'repair check did not pass'
assert pix['passed'], 'pixel check did not pass'
D = json.load(open(os.path.join(W, 'repair.json'), encoding='utf-8'))
ST = {'engineering': '系统诊断台', 'equipment': '备件柜', 'pump': '冷却泵组', 'crew': '船员管理', 'bridge': '驾驶座', None: '—'}
AC = {'diagnose': '诊断', 'isolate': '隔离回路', 'spare': '领取泵芯', 'replace': '更换泵芯', 'retest': '复测', None: '—'}
sl = lambda k: '`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1])
def four(st, eng):
    f = st['record']
    if not f['broken']: return '复测通过'
    if f['step'] >= 3: return '已更换'
    if f['spare']: return '已领泵芯'
    if eng and f['crewPhase'] == 'permission' and not f['partsAuthorized']: return '待授权'
    return '已授权' if f['partsAuthorized'] else '—'
L = ['# 字段映射 · 首趟冷链医疗运输 · 泵故障离座维修（MAIN311 · Cold311 引擎实测字段）', '',
     '本文件由 `package_repair.py` 按 `repair.json` 写出。', '', '## 依据', '', '| 项 | 值 |', '|---|---|',
     '| 引擎记录 | `Starship-Unreal-Lab/%s`，SHA256 `%s`（包内 `repair-branches.json` 为逐字节副本） |' % (D['record'], D['recordSha256']),
     '| 记录说明 | %s |' % D['recordScope'], '| 起始存档 | originSha256 `%s`（同一份飞往远望的泵故障存档，两条路共用第 0 步） |' % D['originSha256'],
     '| 复用控件 | ART-UI-02 P2 套件（`%s`，只读副本在 `source/p2kit`，逐文件 SHA 见 `repair.json` → kit）画 HUD 态势 / 下一步 / 警示 / 通知、设备屏、船员页 |' % D['kit']['from'],
     '| 现装依据 | 舰内导览 %s；站位 %s；态势与警示文案 `WayfarerInterfaceCopy225.inl`；作业台入口 %s、%s |' % (sl('decks'), sl('stations'), sl('benchDevices'), sl('benchEntry')), '',
     '## 「去哪里 · 谁处理」怎么来', '',
     '- owner = player：你处理，去 station（已在该设备前写「留在」）。',
     '- owner = engineer：轮机员处理，你不用走动；crewPhase = permission 且未授权时，去船员管理（现装规则 %s）。已授权、终端还开着时：离开终端即可。' % sl('permissionToCrew'),
     '- 轮机员与 P2 HUD 行一致：idle / travelling 写「前往 + 站名 + 动作」，permission 写「等你授权材料」；atStation 为空写「到岗未采样」。atStation = true 只说明他站在某一站，记录没有到岗站编号，所以不写成「在 X」；舰图 ▲ 空心画在他这一步要去的站旁。',
     '- owner = none：故障已修复；不在座位就回驾驶座；靠港后在驾驶座「卸货结算」，结算后由搬运车卸货。',
     '- 驾驶座只给故障与入口：不显示设备屏，显示作业台「设备」三行和「离座检修」（冷却泵组状态按 %s，推进按 %s）。' % (sl('pumpState'), sl('propulsion')),
     '- HUD 下一步：故障处理中用 P2 文案；修好后按现装规则（%s）：导航未接管 →「导航接管」，仍接管 →「可离座」，可交付 →「卸货结算」。' % sl('nextVoyage'),
     '- 写盘失败（星际航行中）：态势「保存失败 · 航行暂停」、警示「保存失败 · 已停在最后确认位置」（%s），通知「航行保存失败，本次操作未生效。」（%s）。' % (sl('stellarAlert'), sl('failedMessage')), '',
     '## 四个要分清的状态', '', '| 状态 | 判据（同一步记录） | 自己修 | 轮机员修 |', '|---|---|---|---|']
lit = {a: {} for a in D['routes']}
for a, steps in D['routes'].items():
    for st in steps:
        lit[a].setdefault(four(st, a == 'engineer' and st['i'] > 0), []).append(st['id'])
for name, crit in (('待授权', 'owner = engineer，crewPhase = permission，partsAuthorized = false'), ('已领泵芯', 'spare = true（泵芯在手，未换上）'),
                   ('已更换', 'step = 3 且 broken = true（换上了，未复测）；materialCr 记 120'), ('复测通过', 'broken = false')):
    L.append('| %s | %s | %s | %s |' % (name, crit, '、'.join(lit['player'].get(name, [])) or '—（亲修不需要授权）', '、'.join(lit['engineer'].get(name, [])) or '—'))
L += ['', '「已授权」（partsAuthorized = true）只给额度 ≤ 120 CR，不扣款、不领件；更换后才记材料费；余额只在到港结算时变。', '']
for a, title in (('player', '自己修'), ('engineer', '交给轮机员')):
    R = D['receipts'][a]
    L += ['## %s（%d 步）' % (title, len(D['routes'][a])), '',
          '| 步 | 事件 | 去哪里 | 谁处理 | owner · station · next | crewPhase · atStation | 授权 · 泵芯 · step | 材料 · 余额 | 柜温 · 品质 | 状态 | HUD 下一步 | HUD 警示 | 设备屏 / 船员页 |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for st in D['routes'][a]:
        f = st['record']; dv = st['device']; cr = st['crew']
        surf = ('%s：%s%s' % (ST[dv['station']], dv['status'], ('；' + '、'.join('%s %s' % (x[0] or '—', x[1]) for x in dv['actions'])) if dv['actions'] else '')) if dv else \
            ('船员页：%s；主按钮 %s' % (cr['status'], next((b[0] for b in cr['buttons'] if b[3]), '—'))) if cr else \
            ('作业台：%s%s' % ('，'.join('%s %s' % tuple(r) for r in st['bench']['rows']), '；' + st['bench']['entry'] if st['bench']['entry'] else '')) if st['bench'] else '—'
        L.append('| %s | %s | %s | %s | %s · %s · %s | %s · %s | %s · %s · %d | %d · %s | %.1f °C · %.1f%% | %s | %s | %s | %s |' % (
            st['id'], f['event'], ST[st['go']] if st['go'] else '—', st['who'], f['owner'], ST[f['station']], AC[f['nextAction']], f['crewPhase'], f['atStation'],
            f['partsAuthorized'], f['spare'], f['step'], f['materialCr'], format(f['cashCr'], ','), f['temperatureC'], f['quality'], four(st, a == 'engineer' and st['i'] > 0),
            st['next'][0] if st['next'] else '—（终端开着时隐藏）' if f['panel'] else '—', st['alert'][1] if st['alert'] else '—', surf))
    L += ['', '结算：报酬 %d − 服务费 %d − 材料 %d − 燃料 %d − 货损 %d（品质 %d%%）= **+%d CR**。' % (R['gross'], R['service'], R['parts'], R['fuel'], R['loss'], R['quality'], R['net']), '']
L += ['## 写盘失败：留在原步骤', '',
      '自己修第 4 步：仍在冷却泵组，step 2、泵芯在手、材料 0 CR、余额不变；同一按钮「重试 · 更换泵芯」，重试成功才到第 5 步。进入这一步不播任何动效（检查项）。导航自此关闭（auto = false），修好回座后「导航接管」。', '',
      '## 参考模型对照', '',
      'P2 参考模型按每一步的记录值推出的 owner、下一动作、目标站，与引擎记录逐步比较：%s。' % ('21 步全部相同' if not D['modelMismatches'] else json.dumps(D['modelMismatches'], ensure_ascii=False)), '',
      '## 给 Codex 的观察', '',
      '1. **授权后、离开终端前**（轮机员第 5 步）：记录是 partsAuthorized = true、crewPhase = permission。P2 船员页先判等待再判暂停，所以仍写「等待材料授权」，看起来像没授权成功。建议此时写「已授权 · 关闭终端后继续」。',
      '2. **轮机员到岗**：精简后的记录只有 atStation。轮机员第 2、3、6、7 步是 crewPhase = travelling 且 atStation = true，没有到岗站编号就分不清他是刚到上一站还是已到目标站，所以样板按阶段写「前往」。若补回 attendanceStationId，样板可以改由真实到岗驱动「在 X / 前往 X」和舰图位置。',
      '3. **写盘失败后导航一直关着**：自己修第 4–7 步 auto = false，在泵前时 HUD 写「保存失败 · 已停在最后确认位置」，回座才「导航接管」。',
      '4. **轮机员处理中的 HUD 下一步**：现装快照给的是 `repair.next.<阶段>` 编号（`WayfarerRepairUI.cpp`），现装文案表里没有对应文字；样板用 P2 文案，请确认 HUD 实际显示哪一句。',
      '5. **两张账单**只用于各自状态：回放里玩家直接定位到设备，轮机员真实寻路，不能比较快慢或收益。', '']
open(os.path.join(W, 'repair-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
for k, v in (('@CHECKS@', str(check['checks'])), ('@RENDERS@', str(pix['renders1to1'])), ('@SHOTS@', str(pix['shots']))):
    assert readme.count(k) == 1, k; readme = readme.replace(k, v)
files = {'repair-sample.html': os.path.join(W, 'repair-sample.html'), 'repair-fields.md': os.path.join(W, 'repair-fields.md'), 'repair.json': os.path.join(W, 'repair.json'),
         'repair-branches.json': os.path.join(W, 'repair-branches.json'), 'repair-check.json': os.path.join(S, 'repair-check.json'), 'pixel-check.json': os.path.join(S, 'pixel-check.json'),
         'regions.json': os.path.join(S, 'regions.json'), 'clips/12-cold-repair.mp4': os.path.join(W, 'clips', '12-cold-repair.mp4'), 'clips/steps.json': os.path.join(S, 'clip', 'steps.json')}
for p in glob.glob(os.path.join(W, 'repair-0*.png')):
    files[os.path.basename(p)] = p
for p in glob.glob(os.path.join(W, 'img', '*.png')):
    files['img/' + os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('reduced/'), count('repair-0'), count('clips/')) == (40, 40, 2, 2), 'unexpected file counts'
assert hashlib.sha256(open(os.path.join(W, 'repair-branches.json'), 'rb').read()).hexdigest() == D['recordSha256'], 'the record copy differs'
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
print('SAMPLE', sha(os.path.join(PKG, 'repair-sample.html')))
