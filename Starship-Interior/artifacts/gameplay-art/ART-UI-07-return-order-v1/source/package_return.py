# ART-UI-07-RETURN-ORDER (Claude, MAIN309 + MAIN310): freezes staging-main310 - the sample, keyframes and reduced-motion end states
# (1080p and 720p, each the client original 1:1 plus the side panel), the review sheets, the clip, frames.json, the checks, the state
# mapping return-states.md (written here from frames.json and steps.json) and SHA256SUMS.txt - and verifies it the way handoff.py
# verify() does. The README's counts are filled in from the check files, never typed.
# Usage: python package_return.py <ART-UI-07-return-order-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-main310')
if os.path.exists(PKG):
    sys.exit('staging-main310 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'return-check.json'), encoding='utf-8')); pix = json.load(open(os.path.join(S, 'pixel-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'return check did not pass'
assert pix['passed'] and pix['shots'] == 56, 'pixel check did not pass'
D = json.load(open(os.path.join(W, 'frames.json'), encoding='utf-8')); steps = json.load(open(os.path.join(S, 'clip', 'steps.json'), encoding='utf-8'))
F, ORDER, SEQ, L, M = D['frames'], D['order'], D['harnessStepsNow'], D['layout'], D['measure']
NAME = {'unloading': '卸货中（BR-002）', 'final-return': '最后一车回程', 'parked': '搬运车已归位', 'refresh-failed': '刷新订单未保存', 'orders': '远望委托页',
        'preview': '预览工程物资', 'accepted': '已接单', 'reopened': '保存退出后重开', 'load-failed': '装货未保存', 'loading': '装货中', 'last-return': '最后一车已上船',
        'ready': '装完 · 搬运车归位', 'depart-failed': '启航未保存', 'departed': '离港成功', 'work-in-flight': '途中按 F3', 'arrived': '到启明 · 已停靠',
        'paid': '交付结算 · 卸货中', 'complete': '卸完'}
MOM = {'final-return': '①', 'accepted': '②', 'reopened': '②', 'refresh-failed': '③', 'load-failed': '③', 'depart-failed': '③', 'last-return': '④', 'ready': '⑤', 'departed': '⑥'}
NEXT = {'unloading': '空格 → 最后一车回程；两键灰，按了不响应', 'final-return': '空格 → 搬运车已归位；查看新订单 / C 不响应（实拍点过）',
        'parked': 'Enter / 点「查看新订单」→ 写盘失败开：刷新订单未保存；关：远望委托页', 'refresh-failed': 'Enter / 点「重试刷新订单」→ 远望委托页',
        'orders': '点「工程物资」行 → 预览', 'preview': 'Enter / 点「接取委托」→ 已接单', 'accepted': 'Enter / 点「一键装货」→ 写盘失败开：装货未保存；关：装货中。O → 保存退出后重开',
        'reopened': '同上', 'load-failed': 'Enter / 点「重试装货」→ 装货中', 'loading': '空格 → 最后一车已上船；C 不响应（实拍按过，出原因「还要装 20 U。」）',
        'last-return': '空格 → 搬运车归位；C 不启航，提示「搬运车归位后可启航。」', 'ready': 'C / Enter → 写盘失败开：启航未保存；关：离港成功',
        'depart-failed': 'C / Enter「重试启航 C」→ 离港成功', 'departed': 'F3 → 途中作业台；空格（航行，未录）→ 到启明', 'work-in-flight': 'F1 → 航行台；空格 → 到启明',
        'arrived': 'Enter / 点「交付并卸货」→ 交付结算', 'paid': '空格 → 卸完；两键灰', 'complete': '结束（再点查看新订单 / 启航：本趟没走，无实拍）'}
PB = {'last-return': '启航 C（灰）', 'depart-failed': '重试启航 C（亮）', 'departed': '—', 'work-in-flight': '—'}
ST = {'primary': '亮', 'enabled': '白字可按', 'disabled': '灰'}
sl = lambda k: '`%s:%d`' % (D['sourceLines'][k][0].split('/')[-1], D['sourceLines'][k][1])
# ---------- return-states.md ----------
T = ['# 状态映射 · 远望交付 → 接返程单 → 装货 → 启航（Return309 实拍 · MAIN310 离港规则）', '',
     '本文件由 `package_return.py` 按 `frames.json` 与 `clip/steps.json` 写出。', '', '## 来源', '', '| 项 | 值 |', '|---|---|',
     '| 实拍 | `%s`，SHA256 `%s` |' % (D['review'], D['reviewSha256']),
     '| 720p | `%s`，phase 61 / 62 / 63 全过 |' % D['tiers']['720']['folder'], '| 1080p | `%s`，phase 61 / 62 / 63 全过 |' % D['tiers']['1080']['folder'],
     '| 客户端 | Wayfarer-Preview-309-r2，exe SHA256 `%s` |' % D['tiers']['720']['exeSha256'],
     '| 录制脚本 | `%s`（今日 SHA256 `%s`）。Return309 由 309-r2 版录制；脚本此后加了 MAIN310 四步，第一段和本轮 14 步的行原样还在，动作逐行对过 |' % (D['harness'], D['harnessSha256']),
     '| 记录 | 每张图的委托、阶段、停靠、余额、自带矿料、在船、搬运车、本批入库、已结算次数、可见文字：两档逐项相同，且与 phase-61 / 62 原记录相同 |', '',
     '## 18 步（今日录制脚本的顺序）', '',
     '| # | 状态 | 时刻 | 画面 | 这一步之前 | 按钮 | 在船 | 搬运车 | 余额 | 委托 · 阶段 | 接下来 |', '|---|---|---|---|---|---|---|---|---|---|---|']
DIDP = {'last-return': '装货中等到最后一车回程；此时点启航，仍停在远望', 'depart-failed': '锁住存档后点启航：写盘失败', 'departed': '原位再启航：巡航开启', 'work-in-flight': '途中按 F3'}
for i, e in enumerate(SEQ):
    if e in F:
        f = F[e]; b = '、'.join('%s（%s）' % (x['label'], ST[x['state']]) for x in f['buttons']['1080']) or '—'
        T.append('| %d | %s | %s | `%s` | %s | %s | %d / 24 U | %s | %s CR | %s · %s | %s |' % (i + 1, NAME[e], MOM.get(e, ''), f['res']['1080']['png'].split('/')[-1], f['did'], b,
                 f['onBoard'], '忙' if f['cargoBusy'] else '空闲', format(f['balance'], ','), f['contract'], f['stage'], NEXT[e]))
    else:
        T.append('| %d | %s | %s | 待实拍 | %s | %s | — | — | — | — | %s |' % (i + 1, NAME[e], MOM.get(e, ''), DIDP[e], PB[e], NEXT[e]))
c7 = M['1080']['cart']; c7s = M['720']['cart']; tp = M['1080']['textPeak']
T += ['', '「待实拍」：Departure310 已过引擎测试（NullRHI），两档 Shipping 画面在排队；样板以卡片写现装源码规则，不画游戏画面。', '',
      '下文「第 N 张」按 14 张实拍的顺序数（与 `keyframes/*/kNN-*.png` 的编号相同），表里的 # 是 18 步的顺序。', '',
      '## 三个容易误读的时刻（MAIN309）：按钮和货位怎么区分', '',
      '- **① 货已入库，搬运车还在回程**（第 2 张 → 第 3 张）：两张货位完全相同（0/8 · 0/8 · 4/8，收货区 20 U），区别只在：',
      '  - 右栏「搬运车归位中」→「已归位」；',
      '  - 归位点旁的车标（1080p %d × %d px，720p %d × %d px）消失，标签改成「已归位」；' % (c7[2] - c7[0], c7[3] - c7[1], c7s[2] - c7s[0], c7s[3] - c7s[1]),
      '  - 「查看新订单」灰 → 亮；「启航 C」灰字 → 白字。灰字与白字底色相同（亮度 %.0f），只差字的亮度：灰 %.0f–%.0f，白 %.0f。' % (tp['parked:rowB'][1], tp['final-return:rowA'][0], tp['final-return:rowB'][0], tp['parked:rowB'][0]),
      '  - 实拍在第 2 张点过「查看新订单」，不响应，仍是 BR-002。',
      '- **② 已接单，还没装货**（第 7、8 张）：详情多一行「已接单」，同一按钮从「接取委托」换成「一键装货」；记录里在船仍 4 U、已装 0。保存退出重开后不变。装货保存成功才切到作业台，货位 1「转运中」（第 10 张）。',
      '- **③ 写盘失败，原位重试**（第 4、9 张；启航见第 13 步）：页面不换，同一位置的按钮改成「重试刷新订单」「重试装货」，顶部一条原因。逐像素比较，除按钮文字、顶部原因和「限速」外没有变化；刷新失败时货位、收货区、归位点都不变。',
      '', '## 离港三时刻（MAIN310，现装源码）', '',
      '| 时刻 | 规则 | 源码 |', '|---|---|---|',
      '| ④ 最后一车已上船 | 搬运车回程时按 C 不启航，提示「搬运车归位后可启航。」，作业台保留 | %s、%s |' % (sl('dep.cause'), sl('dep.refuse')),
      '| ⑤ 搬运车归位 | 「启航 C」亮起（第 11 张实拍） | — |',
      '| 启航写盘失败 | 留在泊位，作业台不切走；同一按钮改「重试启航 C」，单条提示「启航未保存，仍在泊位。」 | %s、%s、%s |' % (sl('dep.toHelm'), sl('dep.retryLabel'), sl('dep.notice')),
      '| ⑥ 成功离港 | 离开泊位且巡航开启，作业台才切回航行台，让出前窗 | %s |' % sl('dep.leave'),
      '| 途中 F3 | 主动按 F3 可再打开作业台，显示冷却泵组 | %s |' % sl('dep.f3InFlight'), '',
      '## 给 Codex 的观察（不在样板里改游戏画面）', '',
      '1. **「限速」挂在作业台标签上**（第 4、9 张）：`CargoBadge()` 在 `UI.Limited` 时显示「限速」（%s），而写盘失败也算 Limited（%s）。停靠中刷新或装货写盘失败时，玩家会读成航速受限。交付失败已用 `ShowDeliveryRetry()` 排除，这两处没有。' % (sl('badge'), sl('limited')),
      '2. **灰键和白字次按钮只差字的亮度**（见 ①）；搬运车回程在画面上只剩 %d × %d px 的车标（1080p）。减少动态时，这一刻主要靠右栏状态行和两键灰 / 亮区分。' % (c7[2] - c7[0], c7[3] - c7[1]),
      '3. **第 14 张的「当前条件不满足。」**：录制脚本卸完后又调用一次交付（`!G.Act("deliver")`），被拒文案经 %s、%s 进了通知；正常游玩不会出现。' % (sl('refused'), sl('actMessage')),
      '4. **重开后列表「合作社收成回运」一行偏亮**（第 8、9 张）：这是鼠标停在画面中央 (960, 540) 的悬停底色，不是选中；右栏仍是工程物资。悬停和选中的样子接近，可能被读成换了单。',
      '5. **第 10 张的「还要装 20 U。」小框**：是实拍在装货中按 C 的拒绝原因（`DepartureCause`），不是常驻读数。', '']
open(os.path.join(W, 'return-states.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(T) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
for k, v in (('@CHECKS@', str(check['checks'])), ('@PIXEL@', str(pix['shots'])), ('@MASK@', '%.1f' % (pix['maskedFraction'] * 100))):
    assert readme.count(k) == 1, k; readme = readme.replace(k, v)
# ---------- files ----------
files = {'return-sample.html': os.path.join(W, 'return-sample.html'), 'return-states.md': os.path.join(W, 'return-states.md'), 'frames.json': os.path.join(W, 'frames.json'),
         'return-check.json': os.path.join(S, 'return-check.json'), 'pixel-check.json': os.path.join(S, 'pixel-check.json'), 'overlay.json': os.path.join(S, 'overlay.json'),
         'clips/11-return-order.mp4': os.path.join(W, 'clips', '11-return-order.mp4'), 'clips/steps.json': os.path.join(S, 'clip', 'steps.json')}
for p in glob.glob(os.path.join(W, 'return-0*.png')):
    files[os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
count = lambda pre: sum(k.startswith(pre) for k in files)
assert (count('keyframes/'), count('reduced/'), count('return-0'), count('clips/')) == (28, 28, 3, 2), 'unexpected file counts'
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
print('SAMPLE', sha(os.path.join(PKG, 'return-sample.html')))
