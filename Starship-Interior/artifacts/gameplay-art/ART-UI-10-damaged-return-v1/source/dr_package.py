# ART-UI-10 (Claude): freezes 带伤回港 into staging-p0 - the single-file clickable sample, 24 unannotated player images (12 states x 720p /
# 1080p), the field sources with the list of unconnected interfaces and undecided prices, the checks, README and SHA256SUMS - then verifies.
# Refuses to freeze if an input moved since the build, or if staging-p0 already exists.
# Usage: python dr_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
INPUTS = [RT + 'Private/WayfarerWorkbench298.inl', RT + 'Private/WayfarerClientHUD.cpp', RT + 'Private/WayfarerEngineer.cpp', RT + 'Public/WayfarerEngineer.h',
          RT + 'Private/WayfarerMedical315.inl', RT + 'Private/WayfarerPursuit.cpp', 'Starship-Unreal-Lab/Docs/ArtRequests.md', 'Starship-Unreal-Lab/Docs/舰载武器与防护.md',
          'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md', 'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1/previews/P1-1-robot-overview.png',
          'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-06-drive-repair-v1/staging-p0/SHA256SUMS.txt',
          'Starship-Interior/artifacts/gameplay-art/ART-UI-07-post-delivery-v1/source-e313/business.template.html',
          'Starship-Interior/Assets/fonts/BarlowSemiCondensed-Regular.ttf', 'Starship-Interior/Assets/fonts/BarlowSemiCondensed-SemiBold.ttf']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
D = json.load(open(os.path.join(W, 'dr.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'dr-check.json'), encoding='utf-8'))
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
for k, v in D['facts']['robot'].items(): assert sha(rp(v['path'])) == v['sha256'], ('robot source moved', k)
S = D['states']
TITLE = {'a1': '远望站 · 补给 · 抢修包报价（买一件）', 'a2': '远望站 · 补给 · 已购入，柜满', 'a3': '航行中 · 作业 · 左推进中弹，轮机员到岗（用掉一件）', 'a4': '航行中 · 临修后左推 69%，破口待修',
         'a5': '启明港 · 船坞 · 自备件彻修报价', 'a6': '启明港 · 船坞 · 写盘失败', 'a7': '启明港 · 船坞 · 彻修完成', 'a8': '启明港 · 委托 · BR-004 已结算，再接货',
         'b1': '远望站 · 补给 · 缺件提醒（不买）', 'b2': '航行中 · 缺件，只能配平或返港', 'b3': '航行中 · 已配平', 'b4': '启明港 · 船坞 · 港供件报价'}
rows = ['| %s | %s | %s |' % (k, TITLE[k], '、'.join('「%s」%s' % (b['t'], '' if b.get('en', True) else '（灰）') for b in S[k]['right'].get('btns', [])) or '无按钮') for k in D['player']]
md = ['# 带伤回港 · 字段出处、未接接口与待定价格（staging-p0）', '',
      '依据 ArtRequests MAIN323 / MAIN324、《舰载武器与防护》第 52–77 行（MAIN323 后评审稿）、《玩家界面文案必读》。工作台按现装 `WayfarerWorkbench298.inl`（F1 航行 / F2 靠港 / F3 作业，三栏比例同 MAIN314 实拍）重绘，未实拍。', '',
      '## 两份存档、同一委托', '',
      '- 委托 BR-004 医疗专送，远望站 → 启明港；结算净收入 830 CR（`WayfarerMedical315.inl:47`）。离港预留轮机员工资 80 CR（`WayfarerEngineer.h:8`、`WayfarerEngineer.cpp`）。',
      '- **带件（A）**：备件柜抢修包 1/2（新船随船一套，评审稿第 60 行），在远望再买一个 → 2/2；购买后余额 80 CR，离港扣工资后航行中余额 0 CR。中弹后领用一个（2 → 1），零余额照样能抢修；到启明港用剩下那个作自备件彻修，然后回委托页接新货。',
      '- **带钱（B）**：抢修包 0/2，余额 2,233 CR（ART-UI-07-refit-voyage-v1 起点），不买。航行中钱买不到件：「授权使用抢修件」灰，旁边写原因，出口「配平推力」「就近返港」；到启明港只能用港供件。',
      '- 推进数值沿用 ART-COMBAT-06（Shipping patch1080 3ef6fab8）：中弹 39%，临修约 69%；破口进港彻修前一直在。', '',
      '## 买一件与用掉一件', '',
      '| | 买（a1、b1） | 用（a3；a5 自备件） |', '|---|---|---|',
      '| 页面 | 靠港 F2 · 补给，报价 | 作业 F3 · 维修 / 靠港 F2 · 船坞 |',
      '| 行名 | 「购入」 | 「领用」「自备件」 |',
      '| 柜格 | 多出一个琥珀虚线格，琥珀「+1」 | 清空一个青色斜纹格，青色「−1」 |',
      '| 金额 | 有「价格」行（空格 + CR）和「购买后余额」 | 这一行没有任何金额；航行中整页不出现 CR |',
      '| 按钮 | 「确认购买」「取消报价」 | 「授权使用抢修件」 / 「确认彻修」 |', '',
      '## 玩家图（720p / 1080p 各 12 张）', '', '| 状态 | 画面 | 按钮 |', '|---|---|---|'] + rows + ['',
      '## 字段出处', '',
      '- 现装：工作台三栏与标签、F2 在航行中不可用、F3 航行中只有「维修」、设备行「冷却泵组 / 推进 / 冷藏货柜」（`WayfarerWorkbench298.inl` 476–499）、「委托」页的「去向 / 货量 / 已结算净收入」与「查看新订单」、通知条与写盘失败的红框写法（同「改装未保存，余额和等级未变。」）。',
      '- 现装演练文案：「轮机员到岗 · 等待授权」「左推进限功运行」「左推进受损 · 已配平」「授权使用抢修件」「接手检修台」「配平推力」（`WayfarerClientHUD.cpp` 640–729）。',
      '- 评审稿（待确认）：舰用备件柜、每种两格、「泵芯 1/2」「抢修包 0/2」、危险航线缺件才提醒、零备件给「配平推力」「就近返港」、船坞分列自备件 / 港供件 / 工时、自备件抵扣材料行。',
      '- 本样板提议：F2「补给 6」「船坞 7」两项、柜格图形与 ±1 标记、船坞「检测结果」列表、「彻修未保存，余额、备件和船况未变。」「备件柜没有抢修包，航行中无法补买。」「本航线有截击风险，柜内没有抢修包。」「抢修包已购入。」「左推进已彻修。」等句。',
      '- 机器人：ART-GP-006-ROBOT P1 已验收渲染（`P1-1-robot-overview.png`）。前往与待命用收起姿态；到岗等授权用就绪姿态，伸臂只在实际维修开始时出现（ArtRequests 待办），本样板不画伸臂。', '',
      '## 未接接口', '',
      '1. 跨航次舰用库存（柜内 / 已领预留 / 已消耗）与港口补给页；现装只有 `spare` / `spare_issued` 两个布尔值，且每航次清空。',
      '2. 抢修包领用接到推进抢修工单：现装演练「授权使用抢修件」不扣件、不记账。',
      '3. 船坞：检测、报价、确认、写盘回滚——现装没有任何船坞代码。',
      '4. 航行中缺件的原因行与「就近返港」指令。',
      '5. 写盘失败在购买、领用、彻修三处各自回滚余额、库存与船况（评审稿第 77 行验收底线）。', '',
      '## 待定价格（留空）', '',
      '- 抢修包单价；港供件；工时；合计；由它们算出的「购买后余额」（B）和「修后余额」。',
      '- 现有唯一定价是冷链换泵 120 CR，本样板不涉及泵芯。', '',
      '## 核对', '',
      '`dr-check.json`：%d 项全过。每张玩家图由真实点击和按键从起点走到；按钮与可按状态、必有文字、通知、空金额格个数逐屏核对；买的画面必有「价格」行和琥珀 +1，用的画面没有 +1、领用行无金额，航行中整页无 CR；玩家图不含「样板 / 建议 / 现装 / 提案 / 未定」等注记词；所有行不出栏；两条分支与写盘失败开关可点击走通，无页面错误。' % CHK['checks']]
open(os.path.join(W, 'dr-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join([
    '# ART-UI-10 · 带伤回港 · 可点击短样与无标注玩家图（staging-p0）', '',
    '同一趟货运（BR-004 远望站 → 启明港）：靠港买抢修包 → 航行中从备件柜领用 → 带伤靠港 → 船坞报价 → 自备件彻修 → 回委托页接新货。两份存档：零余额但有件，可以抢修；有钱但没带件，只能配平返港。没有覆盖 Unreal、没开 Blender、没改工程、存档和冻结包。', '',
    '## 文件', '',
    '- `dr-sample.html`：单文件可点击样板。顶栏切存档（带件 / 带钱）、分辨率、「下一刻 N」、「确认彻修时写盘失败」、「从头 R」；卡片里的按钮和左栏「委托 / 补给 / 船坞」可点；Enter 按琥珀按钮。',
    '- `player/`：a1–a8、b1–b4 × 720p / 1080p，共 24 张无标注玩家图。',
    '- `dr-fields.md`：两份存档、买与用的区分、逐屏清单、字段出处、未接接口、待定价格。', '- `dr.json`、`dr-check.json`、`source/`。', '',
    '## 核对', '', '`dr-check.json`：%d 项全过，无页面错误。' % CHK['checks']])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'dr-sample.html': os.path.join(W, 'dr-sample.html'), 'dr-fields.md': os.path.join(W, 'dr-fields.md'), 'dr-check.json': os.path.join(W, 'dr-check.json'),
         'dr.json': os.path.join(W, 'dr.json'), 'README.md': os.path.join(W, 'README-package.md')}
for s in D['player']:
    for r in ('720', '1080'): files['player/%s-%s.png' % (s, r)] = os.path.join(W, 'player', '%s-%s.png' % (s, r))
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'dr_package.py'}, open(os.path.join(W, 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); files['inputs.json'] = os.path.join(W, 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists: frozen packages are never overwritten'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    h, rel = line.split('  ', 1); entries[rel] = h; assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
actual = {os.path.relpath(os.path.join(d, f), PKG).replace('\\', '/') for d, _, fs in os.walk(PKG) for f in fs}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
size = sum(os.path.getsize(os.path.join(PKG, *r.split('/'))) for r in actual)
print('PACKAGE', PKG, 'files', len(actual), '%.1f MB' % (size / 1e6), 'checks', CHK['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
