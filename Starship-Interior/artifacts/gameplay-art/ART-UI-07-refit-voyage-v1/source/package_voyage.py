# ART-UI-07-REFIT-VOYAGE (Claude): freezes staging-p0 - the sample with its helm images (img/), the 720p / 1080p player images
# (keyframes) and reduced-motion end states, the sheet, the clip, voyage.json / helm.json, the checks, the helm pixel check, the
# field sources voyage-fields.md (written here from the json files) and SHA256SUMS.txt - and verifies it.
# Usage: python package_voyage.py <ART-UI-07-refit-voyage-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'voyage-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'voyage check did not pass'
pix = json.load(open(os.path.join(S, 'helm-pixel-check.json'), encoding='utf-8')); assert pix['passed']
D = json.load(open(os.path.join(W, 'voyage.json'), encoding='utf-8')); H = json.load(open(os.path.join(W, 'helm.json'), encoding='utf-8'))
N, F = D['normal'], D['fault']; g0, g1 = F['grade0'], F['grade1']
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
L = ['# 字段出处 · 改装后的首趟医疗运输（BR-004 远望 → 启明港）与独立故障样本', '',
     '本文件由 `package_voyage.py` 按 `voyage.json`、`helm.json` 写出。玩家图（`keyframes/`、`reduced/`）不带标注，说明都在这里和 README。', '',
     '## 起点与来源', '', '| 项 | 内容 | 出处 |', '|---|---|---|',
     '| 起点 | 改装后在远望已接医疗专送：隔热 Mk.1，余额 2,233 CR，下一航次故障率 0%%，故障升温 0.12 °C/s | Codex 的 Shipping 实拍 `Starship-Unreal-Lab/%s` 720p `accepted`（SHA256 `%s`）；1080p 那趟装的是可靠性（2,133 CR），本样板沿 720p 的隔热路线 |' % (D['business313'], D['business313Sha256']),
     '| 同航线控件 | 装货、归位、出港、途中 F3、到港、结算卸货、入库的屏上文字 | `Starship-Unreal-Lab/%s`（远望 → 启明港，SHA256 `%s`），逐条断言 |' % (D['departure310'], D['departure310Sha256']),
     '| 驾驶座底图 | 出港、到港为 Departure310 原图；故障两张为 MAIN314 坐姿正视量子巡航原图（启明港 → 远望站） | 见下表「驾驶座玩家图」 |', '',
     '取数时的源码 SHA256：', '']
L += ['- `%s`：`%s`' % (rel.split('/')[-1], h) for rel, h in D['sourceSha256'].items()]
L += ['', '## 本趟（正常航程）', '',
      '上一程（BR-003）出过泵故障。接单时 Fresh 把它带进本趟（%s），故障率为 0（%s），计划必为「无故障」（%s）。所以本趟只有正常出港，不让同一趟出故障。' % (sl('acceptPlan'), sl('chance'), sl('plan')), '',
      '| 状态 | 玩家此刻 | 屏上 | 可按 | 出处 |', '|---|---|---|---|---|',
      '| n01 已接单（F2 委托） | 装货 | 医疗专送：启明港、4 U、冷藏、报酬 900、服务费 −70、净收入上限 830、已接单 | 一键装货 | 与实拍 accepted 逐字一致；不画「委托已接取，可一键装货。」通知 |',
      '| n02 装货（F3 装卸） | 等装完 | 货位 1 转运中，货位 4 8 / 8 U，货位 3、5 未安装；在船 8 / 24 U；还要装 4 U | 启航 C（灰） | 合同货从货位 1 起装 %s；货位容量 %s；文字 %s |' % (sl('bayOrder'), sl('bayCapacity'), sl('holdLine', 'loadLine')),
      '| n03 已归位 | 启航 | 货位 1 4 / 8 U；在船 12 / 24 U；已归位 | 启航 C | 装货后准备离港 %s、%s；按钮 %s |' % (sl('load'), sl('prepare'), sl('travel')),
      '| n04 出港（F1） | — | 窗外与主仪表（自动离站 6 m/s、启明港、导航接管），右上航线与船务 / 离座 · E / 制动 · X | — | Departure310 `departed` 原图，未改（逐像素比对差 0）；离港预留轮机员工资 %d（%s），余额 %s |' % (N['wage'], sl('wageReserve'), format(N['cash']['departed'], ',')),
      '| n05 途中 F3（维修） | — | 冷却泵组 C-02 正常、推进 正常、冷藏货柜 %.1f °C | — | %s；正常冷却目标 4 °C（%s） |' % (N['temperature'], sl('workDevices', 'workCold'), sl('target')),
      '| n06 到港（F1） | 交付 | 停靠 启明港、货舱 %d / %d U、交付并卸货；通知「已停靠 · 可卸货结算」 | 交付并卸货 | Departure310 `arrived` 原图，只把铭牌货舱数改为本趟的 12 / 24 U（%s、%s；数字用 Slate 默认的 Roboto Bold，字迹交并比 1080p %.3f、720p %.3f）；到港结清工资 %s |' % (
          N['loaded'], N['capacity'], sl('plateHold'), sl('plateDeliver'), H['calibration']['1080'], H['calibration']['720'], sl('wagePaid')),
      '| n07 结算卸货（F3） | 等卸完 | 通知「结算 +830 CR · 卸货中」；本次卸货、空车取货、还要卸 4 U · 1 个货位、● 货位 1 4 U | 查看新订单（灰）、启航 C（灰） | %s、%s；结算 %s |' % (sl('unloadLine'), sl('bayLine'), sl('deliver')),
      '| n08 账本（F2） | 下一步 | 启明港 · 最近结算：委托净收 830、已实现 830；BR-004 结算：报酬 +900、服务费 −70；现金：期间净变动 +50、改装投入 −700、当前余额 2,983、在船成本 572 | 展开历史流水 | %s、%s；账单 %s |' % (sl('ledgerJustPaid'), sl('ledgerInvestment'), sl('invoice')), '',
      '余额：2,233 → 启航预留工资 −80 → 2,153 → 到港结清（0）→ 结算 +830 → **2,983 CR**。BR-004 净收 830 = 900 − 70（无泵芯、无货损，品质 100）。「最近结算」从 BR-003 之后算起：改装 −700、工资 −80、运单 +830，期间净变动 +50。', '',
      '## 正常时不加提示', '',
      '- n04 出港：原图未改，只有分页标签和右上三个现装按钮，没有冷链说明条，也没有「下一航次故障率」之类的话。',
      '- n05 途中 F3：只读数，没有按钮，没有通知。',
      '- 提示只出现在要玩家决定的地方：一键装货、启航 C、交付并卸货、查看新订单。', '',
      '## 独立故障样本（不是本趟）', '',
      '样本是 RepairResume312 的真实泵故障：BR-003，启明港 → 远望站，等级 0，上一程无事故，故障率 40%%，泵故障 18 s 触发；phase-1 SHA256 `%s`，phase-2 SHA256 `%s`。用引擎规则 WFCold::Advance（%s、%s、%s）以 0.01 s 步长回放，先在原等级上与实录对上，再在同一条时间线上换成隔热 Mk.1（%s）。' % (
          F['phase1Sha256'], F['phase2Sha256'], sl('trigger'), sl('target'), sl('damage'), sl('warm')), '',
      '| | 实录（等级 0） | 回放（等级 0） | 隔热 Mk.1（同一时间线） |', '|---|---|---|---|',
      '| %.2f s 柜温 | %.3f °C | %.3f °C | %.3f °C |' % (F['snapshot']['elapsed'], F['snapshot']['temperature'], g0['at'][0], g1['at'][0]),
      '| %.2f s 品质 | %.3f%% | %.3f%% | %.3f%% |' % (F['snapshot']['elapsed'], F['snapshot']['quality'], g0['at'][1], g1['at'][1]),
      '| 越过 8 °C | — | %.2f s | %.2f s |' % (g0['cross8'], g1['cross8']),
      '| 最高柜温 | — | %.2f °C | %.2f °C |' % (g0['peak'], g1['peak']),
      '| 最终品质（%.2f s） | %.3f%% | %.3f%% | %.3f%%（取整 %d） |' % (F['end']['elapsed'], F['end']['quality'], g0['quality'], g1['quality'], g1['qualityInt']),
      '| 货损 | 85 | 85 | %d |' % g1['loss'],
      '| 净收 | 625 | 625 | %d |' % g1['net'], '',
      '复测时刻按「最终品质等于实录」反推为 %.2f s（实录 82.75 s 时已换上泵芯）。货损 = floor(900 × (100 − 品质) × 50 / 10000)（%s），医疗专送的 50%% 由两张 BR-003 账单（品质 81 → 85、品质 72 → 126）验证。' % (F['retestAt'], sl('loss')), '',
      '玩家图只给异常时眼下要做的事：',
      '- f01：巡航中分页标签旁出现现装 ⚠（%s），通知条为引擎原话「冷链警报：冷却泵异常。可离席维修，巡航继续。」（%s）。' % (sl('badge'), sl('faultNote')),
      '- f02：F3 冷却泵组 C-02 故障、冷藏货柜 4.0 °C，只有「离座检修」（%s）。' % sl('workEntry'),
      '- f03：%.0f 秒通知「柜温超过 8°C，货物品质开始下降。」（%s）；没装隔热时是 %.0f 秒。' % (g1['cross8'], sl('warnNote'), g0['cross8']),
      '- f04：F3 冷藏货柜 8.0 °C，仍只有「离座检修」。维修流程见冷链维修样板 `5f16da6b`。', '',
      '## 驾驶座玩家图', '', '| 图 | 原图 | 原图 SHA256 | 改动 |', '|---|---|---|---|']
for r in ('1080', '720'):
    o = H['originals'][r]
    L += ['| helm-departed-%s | `%s` | `%s` | 无 |' % (r, o['departed'][0], o['departed'][1]),
          '| helm-arrived-%s | `%s` | `%s` | 铭牌货舱数 24 / 24 U → 12 / 24 U |' % (r, o['arrived'][0], o['arrived'][1]),
          '| helm-fault-%s、helm-over8-%s | `%s` | `%s` | 加现装 ⚠ 与通知条 |' % (r, r, o['quantum'][0], o['quantum'][1])]
L += ['', '字体：中文 NotoSansSC（`%s`），铭牌数字 Roboto Bold（`%s`），⚠ 为 Segoe UI Symbol（`%s`）。样板里四张驾驶座截图与这些图逐像素相同（helm-pixel-check.json）。' % (H['fonts']['NotoSansSC.ttf'][:12], H['fonts']['Roboto-Bold.ttf'][:12], H['fonts']['seguisym.ttf'][:12]), '',
      '## 接口清单（请 Codex 补）', '',
      '1. **BR-004 改装后整趟实拍**：从 Business313 的 `accepted` 接着录，两档各一套：一键装货、搬运车归位、出港、途中 F3（冷藏货柜 4.0 °C）、到港（货舱 12 / 24 U）、交付并卸货、入库、账本「最近结算」。本包的 n02、n03、n05、n07、n08 为重绘，n06 改过铭牌数字，收到后逐张替换。',
      '2. **装隔热 Mk.1 后自然掷出的真实故障实录**：上一程无事故（故障率 40%），不强制掷骰。请记下触发时刻、柜温序列、越过 8 °C 的时刻、复测时刻、最终品质和货损，用来替换本包按 RepairResume312 时间线做的重算。',
      '3. 故障时 F3 右栏维修卡（RepairPanel）的标题和状态没有实拍文字，本包右栏只画「离座检修」。',
      '4. 铭牌数字字体是按像素比对推断的 Roboto Bold，请确认 Slate 实际用的字体。', '']
open(os.path.join(W, 'voyage-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'voyage-sample.html': os.path.join(W, 'voyage-sample.html'), 'voyage-fields.md': os.path.join(W, 'voyage-fields.md'), 'voyage.json': os.path.join(W, 'voyage.json'),
         'helm.json': os.path.join(W, 'helm.json'), 'voyage-check.json': os.path.join(S, 'voyage-check.json'), 'helm-pixel-check.json': os.path.join(S, 'helm-pixel-check.json'),
         'voyage-01-关键状态.png': os.path.join(W, 'voyage-01-关键状态.png'), 'clips/14-refit-voyage.mp4': os.path.join(W, 'clips', '14-refit-voyage.mp4'),
         'clips/steps.json': os.path.join(S, 'clip', 'steps.json')}
for p in glob.glob(os.path.join(W, 'img', '*.png')):
    files['img/' + os.path.basename(p)] = p
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('keyframes/') for k in files) == 24 and sum(k.startswith('reduced/') for k in files) == 24 and sum(k.startswith('img/') for k in files) == 8
os.makedirs(PKG)
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
for n, v in H['images'].items():
    assert sha(os.path.join(PKG, 'img', n)) == v['sha256'], n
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
print('SAMPLE', sha(os.path.join(PKG, 'voyage-sample.html')))
