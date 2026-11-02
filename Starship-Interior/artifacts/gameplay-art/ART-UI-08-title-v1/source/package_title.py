# ART-UI-08-TITLE (Claude, MAIN315): freezes staging-p0 - the sample with its key art, the 720p / 1080p player images (keyframes) and
# reduced-motion end states, the sheet, title.json, the checks, the field sources title-fields.md (written here) and SHA256SUMS.txt -
# and verifies it. The font stays the repository's file, which the page reaches at ../../../../Assets/fonts/NotoSansSC.ttf.
# Usage: python package_title.py <ART-UI-08-title-v1 dir>
import sys, os, re, json, glob, shutil, hashlib
K = sys.argv[1]; W = os.path.join(K, 'work'); S = os.path.join(W, 'shots'); PKG = os.path.join(K, 'staging-p0')
if os.path.exists(PKG):
    sys.exit('staging-p0 already exists: a frozen package is never rewritten; open a new revision directory')
check = json.load(open(os.path.join(S, 'title-check.json'), encoding='utf-8'))
assert check['passed'] and not check['pageErrors'] and check['checks'] == len(check['run']) and all(check['run'].values()), 'title check did not pass'
D = json.load(open(os.path.join(W, 'title.json'), encoding='utf-8')); C = D['copy']
sl = lambda *ks: '、'.join('`%s:%d`' % (D['source'][k][0].split('/')[-1], D['source'][k][1]) for k in ks)
A = D['keyArt']
L = ['# 字段出处 · 逐光：边境航线 开始页（MAIN315）', '', '本文件由 `package_title.py` 按 `title.json` 写出；`ts_prep.py` 在现装源码上逐条核对文案与读档结果，下表给出处行号。', '',
     '## 复用的素材', '', '| 项 | 来源 |', '|---|---|',
     '| 主视觉 | `Starship-Unreal-Lab/%s`（SHA256 `%s`）：引擎在启明港货运机库的固定机位采样，%s，%d×%d，机位 %s cm，FOV %d。未加工，只在左侧加暗部渐变。原记录注明：%s |' % (
         A['file'], A['sha256'], A['renderer'], A['size'][0], A['size'][1], A['eyeCm'], A['fov'], A['limitation']),
     '| 字体 | `%s`（SHA256 `%s`，%s）。游戏界面字体为 %s，所以样板用仓库里的 Noto Sans SC；它也是现装启动错误框的字体（%s）。 |' % (
         D['font']['file'], D['font']['sha256'], D['font']['license'], D['font']['installed'], sl('errorFont')),
     '| 减少动态 | 现装开关「减少动态效果：开 / 关」（%s）。开时菜单不淡入，关时淡入 0.6 秒后静止；首次打开跟随系统的减少动态设置。 |' % sl('menuMotion'), '',
     '## 读档结果与玩家看到的（按 MAIN316 接入约定）', '',
     '约定：首页只读 LoadKind / ReadOnly / Warning 和已加载的会话（%s）；受保护存档退出在先，保留预览须写「只读预览」（%s）；有效备份附恢复提示一行（%s）；正常续玩附一行停靠港或在途状态（%s）；字体声明放在制作信息（%s）。' % (
         sl('contractFields'), sl('contractProtected'), sl('contractBackup'), sl('contractNormal'), sl('contractCredits')), '',
     '| 状态 | 现装依据 | 主动作 | 一行信息 | 其余操作 |', '|---|---|---|---|---|',
     '| 首次游玩 | LoadKind new（%s） | 开始游戏 | — | 减少动态效果、报告问题 F8、制作信息、退出游戏 |' % sl('loadNew'),
     '| 正常续玩 | LoadKind primary（%s） | 继续航程 | 下：「%s」 | 同上 |' % (sl('loadPrimary'), C['situation']),
     '| 有效备份 | LoadKind backup（%s） | 继续航程 | 下：「%s」 | 同上 |' % (sl('loadBackup'), C['backup']),
     '| 受保护 · 较新版本 | protected / newer（%s） | 退出游戏 | 上：「%s」 | 只读预览、减少动态效果、报告问题、制作信息 |' % (sl('loadNewer'), C['newer']),
     '| 受保护 · 无法校验 | protected / unverified（%s） | 退出游戏 | 上：「%s」 | 同上 |' % (sl('loadUnverified'), C['unverified']),
     '| 启动错误 | StartupError 弹框（%s） | 退出游戏 | 上：「%s」 | — |' % (sl('startupModal'), C['startup']), '',
     '- **停靠港那一行**：现装只在正常主档或备份载入时记下 LastLoadedSituation（%s）。按约定，有效备份那一行改为恢复提示；受保护存档没有有效航程，不显示地点、余额或进度。' % sl('situation'),
     '  - 示例取 MAIN314 实拍：远望载入后的通知为「已载入 · %s」（`Starship-Unreal-Lab/%s`，SHA256 `%s`）。' % (C['situation'], D['flight314'], D['flight314Sha256']),
     '  - 格式为现装「{port} · 已停靠」（%s）。' % sl('docked'),
     '- **只读预览**：受保护存档载入的是空白初始进度，现装进入后提示「%s」（%s）。所以退出排在第一；预览排第二，按钮写明「只读预览」。' % (C['readOnlyResume'], sl('readOnlyResume')),
     '- **制作信息**：HarmonyOS Sans 字体声明（%s）移进「制作信息」弹层，Esc 或「关闭」返回，焦点回到「制作信息」。' % sl('menuFont'),
     '- **启动错误**：代码 %s 对应第一项「运行场景缺少船体或空间站绑定」（%s、%s）。这时机库场景本身起不来，所以不显示主视觉。' % (C['startupCode'], sl('startupFirst'), sl('startupCode')), '',
     '## 和现装的差别（建议，玩家图里不标）', '',
     '| 现装 | 样板 | 理由 |', '|---|---|---|',
     '| 「进入游戏」，新旧存档同一个字（%s） | 新玩家「开始游戏」，有可恢复记录「继续航程」 | MAIN315。判断依据已有：LoadKind 为 primary 或 backup 时 LoadedResumeNoticePending 为真（%s）。 |' % (sl('menuResume'), sl('situation')),
     '| 「上次：{situation}」（%s） | 只写状况，如「%s」 | 位置紧贴「继续航程」，「上次」两字可省。 |' % (sl('lastLine'), C['situation']),
     '| 「保存并退出」（%s） | 「退出游戏」 | 开始页还没有进度要保存；仍是同一个 quit 命令。 |' % sl('menuQuit'),
     '| 「报告问题 · F8」 | 「报告问题」，右侧键位 F8 | 现装新文案已是「报告问题」；用间隔号串起的碎句按必读拆开。 |',
     '| 读档警告作为进入后的通知（%s） | 首页一行：受保护在主动作上方，备份在「继续航程」下方 | 必读：原因放在动作旁。 |' % sl('situation'),
     '| 受保护存档也是「进入游戏」，进入后才说只读 | 「退出游戏」在先，「只读预览」第二 | MAIN316 约定；预览的是空白初始进度。 |',
     '| 启动错误弹框四行、没有按钮（%s） | 一行原因 + 「退出游戏」 | 必读：给一个可执行的出口；「详细原因已写入日志」留在日志。 |' % sl('startupModal'), '',
     '| 字体声明在首页（%s） | 移进「制作信息」 | MAIN316 约定。 |' % sl('menuFont'), '',
     '## 键盘与鼠标', '', '- ↑ ↓ 或 Tab 移动焦点（循环）；回车或空格执行；F8 报告问题；Esc 关闭制作信息。鼠标点击同样可用。',
     '- 打开时焦点在主动作。焦点环 3 px（720p 为 2 px）青色描边，外扩 4 px。', '- 启动错误页只有「退出游戏」，F8 不响应。', '',
     '## 分层资源', '', '`layers/1080`、`layers/720`，都是透明底 PNG：',
     '- `L0-art.png`：主视觉按卡片尺寸铺满（原图 1600×900，放大到 1920×1080 或缩小到 1280×720）。',
     '- `L1-shade.png`：左侧暗部与游戏名后的局部暗部。',
     '- `L2-ui-<状态>.png`：每个状态的游戏名、提示行和按钮（含焦点环）。', '叠放顺序 L0 → L1 → L2；启动错误不用 L0、L1。', '',
     '## 接口与观察（给 Codex）', '',
     '1. 开始页要区分「开始游戏 / 继续航程」，需要把 LoadKind 交给首页。现在菜单只看 G.Started，开始前恒为「进入游戏」；暂停页仍保留「继续游戏」「保存并退出」，与首页分开布局。',
     '2. 读档警告（备份、较新版本、无法校验）现在要等进入后才作为通知出现，首页上看不到，需要读 Save->Warning 或 StatusCode。',
     '3. 启动错误框没有按钮。退出不依赖运行时，可以直接接入。',
     '3a. 「制作信息」是新增入口，只显示字体声明，不读写存档。',
     '4. 主视觉用的是 10-24 现行灯光下的机库静帧，墙上写「启明港 · 货运机库」。新玩家确实从启明港出发；存档停在别的港时仍显示这张，样板按「固定主视觉」处理。若改用实时场景，需另录一张。',
     '5. 游戏界面字体 HarmonyOS Sans 在仓库里只有 uasset，样板以 Noto Sans SC 代替。接入时用现装字体即可，字号和位置照样板。',
     '6. 背景长片按 MAIN315 排在交互通过之后，本包不做。', '']
open(os.path.join(W, 'title-fields.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
readme = open(os.path.join(W, 'README-package.md'), encoding='utf-8').read()
assert readme.count('@CHECKS@') == 1; readme = readme.replace('@CHECKS@', str(check['checks']))
files = {'title-sample.html': os.path.join(W, 'title-sample.html'), 'img/hangar-overview.png': os.path.join(W, 'img', 'hangar-overview.png'),
         'title-fields.md': os.path.join(W, 'title-fields.md'), 'title.json': os.path.join(W, 'title.json'), 'title-check.json': os.path.join(S, 'title-check.json'),
         'title-01-读档结果.png': os.path.join(W, 'title-01-读档结果.png')}
for sub in ('keyframes/1080', 'keyframes/720', 'reduced/1080', 'reduced/720', 'layers/1080', 'layers/720'):
    for p in glob.glob(os.path.join(S, *sub.split('/'), '*.png')):
        files['%s/%s' % (sub, os.path.basename(p))] = p
assert sum(k.startswith('keyframes/') for k in files) == 16 and sum(k.startswith('reduced/') for k in files) == 16 and sum(k.startswith('layers/') for k in files) == 18
os.makedirs(PKG)
for rel, src in files.items():
    dst = os.path.join(PKG, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(PKG, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); files['README.md'] = None
assert os.path.isfile(os.path.join(PKG, '..', '..', '..', '..', 'Assets', 'fonts', 'NotoSansSC.ttf')), 'the page reaches the repository font'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
assert sha(os.path.join(PKG, 'img', 'hangar-overview.png')) == A['sha256']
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
print('SAMPLE', sha(os.path.join(PKG, 'title-sample.html')))
