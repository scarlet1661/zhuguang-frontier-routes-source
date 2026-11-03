# ART-COMBAT-06 (Claude): freezes 推进舱抢修 into staging-p0 - the unannotated player images (seat F1..F5, pod F1..F3, 720p / 1080p), the
# clickable sample (checked with real input), the event map with the MAIN323 checks, data, checks, README and SHA256SUMS - then verifies it.
# Refuses to freeze if a fingerprinted capture moved since the frames were composed, or if staging-p0 already exists.
# Usage: python dp_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, subprocess, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'; GA = 'Starship-Interior/artifacts/gameplay-art/'; EVD = 'Starship-Unreal-Lab/Automation/Evidence/ShippingAcceptance/'
INPUTS = [RT + 'Private/WayfarerPursuit.cpp', RT + 'Public/WayfarerPursuit.h', RT + 'Private/WayfarerClientHUD.cpp', RT + 'Private/WayfarerPatch323Audit.inl',
          RT + 'Private/WayfarerInterceptor317.inl', RT + 'Private/WayfarerInstrument225.h', 'Starship-Unreal-Lab/Docs/ArtRequests.md',
          'Starship-Unreal-Lab/Docs/舰载武器与防护.md', 'Starship-Unreal-Lab/Docs/文案评审/玩家界面文案必读.md',
          EVD + '20261102-234806-playable273-patch1080-3ef6fab8/phase-80.json', EVD + '20261102-234645-playable273-patch720-03b4a5f2/phase-80.json',
          EVD + '20261102-234806-playable273-patch1080-3ef6fab8/patch-station.png', EVD + '20261102-234806-playable273-patch1080-3ef6fab8/patch-limited.png',
          EVD + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', EVD + '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png',
          EVD + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-clear.png', EVD + '20261102-212726-playable273-encounter720-a9dd0822/intercept-clear.png',
          GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1/blend/C01_encounter_preview.blend', GA + 'ART-COMBAT-01-visual-integration-v1/source-p1/c01_common.py',
          GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix/source/k01d_design.py', GA + 'ART-GP-008-combat-feedback-v1/staging-p1/effects.json',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Regular.ttf',
          'Starship-Interior/artifacts/freight-art-v132/fonts/HarmonyOS_Sans_SC/HarmonyOS_Sans_SC_Medium.ttf']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); POD = json.load(open(os.path.join(W, 'data', 'pod.json'), encoding='utf-8'))
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); CHK = json.load(open(os.path.join(W, 'dp-check.json'), encoding='utf-8'))
for r, v in CMP['sizes'].items():
    assert FP['Starship-Unreal-Lab/' + v['seatBase']] == v['seatBaseSha256'] and FP['Starship-Unreal-Lab/' + v['chaseTabs']] == v['chaseTabsSha256'], ('capture moved', r)
assert CHK['passed'], [k for k, v in CHK['run'].items() if not v]
S = SIM['summary']; I = CMP['images']; A_ = S['A']
lg = lambda b, kind: next(e['t'] for e in S[b]['log'] if e['kind'] == kind)
DATA = {'trimBox': I['seat-F1-1080.png']['buttons']['配平推力'], 'pod': {'F1': True, 'F2': True, 'F3': True, 'F4': False, 'F5': False},
        'alt': {'F1': '左推进中弹，左推 39%，右推 100%', 'F2': '左推进已隔离，左右推力 0%，船滑行', 'F3': '临修后左推 69%，破口仍在', 'F4': '已进入巡逻区', 'F5': '未配平，错过接应区'},
        'note': {'F1': '%.2f 秒 GP007 唯一一发从正后方打进左喷口：左推 39%%，右推 100%%，推力差让船向左偏航。点卡片上的「配平推力」或按 B：配平后派轮机员、到岗授权抢修件；点「下一刻」：不配平。' % A_['hitT'],
                 'F2': '已配平（两侧都按 39%% 出力）。轮机员 %.2f 秒到岗，%.2f 秒授权；%.2f 秒左推隔离为 0%%，右推随配平也是 0%%，船靠惯性滑行。推进舱：左喷口熄灭，破口在风扇面上缘。' % (
                     lg('A', 'Permission'), lg('A', 'patch:authorize'), lg('A', 'PortIsolated')),
                 'F3': '%.2f 秒临修完成：左推回到 69%%（受损的 38.84%% 与满推之间取一半），配平后右推也是 69%%；破口仍在。' % lg('A', 'Limited'),
                 'F4': '%.2f 秒进入巡逻区（%.0f m/s）。只配平不抢修 %.2f 秒到；船长接手抢修 %.2f 秒到。' % (A_['end'], A_['endSpeed'], S['T']['end'], S['P']['end']),
                 'F5': '未配平：推力差让船一直左转，%.2f 秒越过接应区，横偏 %.0f m。轮机员照样到岗临修，但临修追不回已经偏掉的航向。' % (S['D']['end'], S['D']['gateMissM'])}}
html = open(os.path.join(SRC, 'dp-sample.template.html'), encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'dp-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
DEP = os.path.join(os.path.expanduser('~'), '.cache', 'codex-runtimes', 'codex-primary-runtime', 'dependencies')
subprocess.run([os.path.join(DEP, 'node', 'bin', 'node.exe'), os.path.join(SRC, 'dp_viewer_check.js'), os.path.join(DEP, 'node', 'node_modules', 'playwright-core'),
                'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', os.path.join(W, 'dp-sample.html'), os.path.join(W, 'dp-viewer-check.json')], check=True)
VCH = json.load(open(os.path.join(W, 'dp-viewer-check.json'), encoding='utf-8')); assert VCH['passed'], VCH['errors']
# ---------------------------------------------------------------- documents
NAME = {'A': '配平 + 派轮机员（Patch323 实测顺序）', 'T': '只配平，不抢修', 'P': '配平 + 船长接手检修台', 'N': '不配平，不抢修', 'D': '不配平 + 派轮机员', 'M': '不配平 + 船长接手（Patch323 重开路径）'}
RES = {'Patrol': '赶上接应（进入巡逻区）', 'MissedGate': '错过接应区'}
rows = ['| %s | %s | %.2f 秒 | %.1f m/s | %s |' % (NAME[b], RES[S[b]['result']], S[b]['end'], S[b]['endSpeed'], '—' if S[b]['result'] == 'Patrol' else '横偏 %.0f m' % S[b]['gateMissM']) for b in ('A', 'T', 'P', 'N', 'D', 'M')]
c = CHK['info']; ph = POD['hit']
md = ['# 推进舱抢修 · 事件与核对（staging-p0）', '',
      '依据 MAIN322、MAIN323（只核对三处）、MAIN324 与《玩家界面文案必读》。运动、来弹、受损、配平和抢修阶段逐行移植现装 `WayfarerPursuit.cpp/.h`（`practice:patch`）；时刻与 Shipping 实测一致（patch1080 3ef6fab8、patch720 03b4a5f2：到岗 %.2f、隔离完成 %.2f、限功 %.2f、进入巡逻区 %.2f 秒，速度逐项相差 < 1e-9）。' % (
          lg('A', 'Permission'), lg('A', 'PortIsolated'), lg('A', 'Limited'), A_['end']), '',
      '## MAIN323 三处核对', '',
      '| 项 | 结果 | 依据 |', '|---|---|---|',
      '| 隔离时左推为零 | 通过 | F2（%.2f 秒）：`Port = 0`，主仪表「左推 0%%」，推进舱左喷口不发光；配平时右推随 `Available()` 同为 0%%，船滑行 %.1f m/s |' % (CMP['images']['seat-F2-1080.png']['t'], CMP['images']['seat-F2-1080.png']['speed']),
      '| 临修后约 69%% | 通过 | F3：`Port = Lerp(%.4f, 1, .5) = %.4f`，主仪表「左推 69%%」，左喷口 69%% 亮度 |' % (A_['log'][0]['port'], I['seat-F3-1080.png']['outputs']['portCap']),
      '| 装甲破口仍在 | 通过 | 推进舱三帧都画破口；只在 F1 发热；`PlateIntegrity` 保持 0（Shipping 样本 `plate 0`），临修不修甲 |', '',
      '## 一发、一处破口', '',
      '- 现装来弹 %.2f 秒对准、%.2f 秒出膛、%.2f 秒命中左推进舱（`PortDrive`，入射余弦 %.3f，穿透 %.4f）：左推 1 → %.4f。' % (A_['aimHeld'], A_['fireT'], A_['hitT'], A_['incidence'], A_['through'], A_['log'][0]['port']),
      '- 冻结船体（BVH）上的实际交点：(%s) cm，法线 (%s)，在左喷口风扇面上、离中心 %.0f cm。破口候选尺寸：孔 %.0f cm、焦痕 %.0f cm（现装无损伤尺寸）。' % (
          ', '.join('%.1f' % v for v in ph['pointUe']), ', '.join('%.2f' % v for v in ph['normalUe']), ph['fromNozzleCm'], POD['breach']['holeCm'], POD['breach']['scorchCm']), '',
      '## 关键帧', '', '| 帧 | 分支 / 时刻 | 驾驶座 | 推进舱 |', '|---|---|---|---|']
for k in ('F1', 'F2', 'F3', 'F4', 'F5'):
    v = I['seat-%s-1080.png' % k]; o = v['outputs']
    md.append('| %s | %s %.2f 秒 | 「%s」；%s；%.0f m/s%s；左 %.0f%% / 右 %.0f%% | %s |' % (k, v['branch'], v['t'], v['status'], '、'.join('「%s」' % x for x in v['commands']) or '无按钮', v['speed'],
              '，上限 %.0f' % v['limit'] if v['limit'] < 180 else '', 100 * o['port'], 100 * o['stbd'], '、'.join(POD['renders'][{'F1': 'P1', 'F2': 'P2', 'F3': 'P3'}[k]]['drawn']) if k in ('F1', 'F2', 'F3') else '—'))
md += ['', '## 赶上与错过接应（同一发、同一受损）', '', '| 处置 | 结果 | 时刻 | 末速 | 偏差 |', '|---|---|---|---|---|'] + rows + ['',
       '配平决定能否赶上：只配平就能到；临修只把到达提前约 %.1f 秒（船员）或 %.1f 秒（船长接手）。不配平时临修更糟：隔离期间左推为 0、推力差最大，横偏从 %.0f m 增到 %.0f m。' % (
           S['T']['end'] - A_['end'], S['T']['end'] - S['P']['end'], S['N']['gateMissM'], S['M']['gateMissM']), '',
       '## 未编造的数', '',
       '- 隔离 2 秒、旁路 4 秒是演练写死的占位值（`TickPatch`），不是设计时长；玩家图里不显示时长。轮机员到岗时刻取 Shipping 实测（路径 %.0f cm），本样板不建步行模型。' % SIM['shipping']['crewPathCm'],
       '- 「授权使用抢修件」的价格、抢修件库存：待接，留空。',
       '- 四发连射（ART-COMBAT-04 的 P1）只是提案；现装演练由 GP007 发射一发实弹，本样板只用这一发。',
       '- 「侧推规避」：现装抢修演练不提供该按钮，本样板不出现；后续样板如需规避一律用「侧推规避」，C 保留给导航。', '',
       '## 缺少的工位挂点（单列）', '',
       '1. 左 / 右推进舱检修工位：现装站点表（`WayfarerGameplay.cpp` stations）没有推进舱工位，演练派工固定去维修区 `engineering`（`AdvanceToDrillConsole`）。',
       '2. 推进舱检修屏面：现有屏面只有 `terminal_engineering`、`terminal_pump`、`terminal_cargo`；`查看检修台` 时屏上仍显示「正常」，看不到隔离与旁路进度。',
       '3. 机器人在推进舱工位的作业姿态与站位（MAIN324：四轮折叠机器人已进演练，作业位需对应新工位）。',
       '4. 喷口破口贴花挂点（左右风扇面）与按出力调亮度的喷口材质参数：冻结 K-01 只有一种中性材质，游戏内两喷口在 39%、0%、69% 时亮度相同，且无破口。',
       '5. 主仪表分侧推力读数位：`WayfarerInstrument225.h` Index 0 左半屏 (300–488, 160–228) 的空白区；本样板用「左推 / 右推」两行候选。', '',
       '## 给 Codex 的观察', '',
       '1. 配平时 HUD 两侧都显示 `Available()`：隔离中显示「左推 0%　右推 0%」，看不出右推完好、只是被配平压住。主仪表候选把左推不可用部分染暗红、右推余量留底色，以示区别。',
       '2. Shipping patch-station / bypass 帧的检修台屏写「正常」，与隔离、旁路不符（见挂点 2）。',
       '3. 驾驶座沿用 MAIN317 实拍（遭遇中手动驾驶），结果按演练导航（C）计算；主仪表航速、速度条和「上限」按演练值重绘。']
open(os.path.join(W, 'dp-events.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join([
    '# ART-COMBAT-06 · 推进舱抢修 · 驾驶座与推进舱可点击样板（staging-p0）', '',
    '同一趟满载红隼，GP007 唯一一发打进左喷口。船长配平、派轮机员到岗隔离、授权抢修件、临修只恢复部分推力；不配平则错过接应。按 MAIN323 只核对三处：隔离时左推为零、临修后约 69%、装甲破口仍在。没有覆盖 Unreal；Blender 只读打开冻结 C01 场景。', '',
    '## 文件', '',
    '- `player/`：`seat-F1..F5`、`pod-F1..F3` × 720p / 1080p，共 16 张无标注玩家图。',
    '- `dp-sample.html`：可点击样板（与 `player/` 放在一起打开，`?r=720|1080&view=seat|pod`）。F1 点卡片上的「配平推力」或按 B 进入抢修路线；「下一刻」不配平。',
    '- `dp-events.md`：三处核对、关键帧、赶上 / 错过接应表、未编造的数、缺少的工位挂点、给 Codex 的观察。`data/`、`renders/`、`source/`。', '',
    '## 核对', '',
    '`dp-check.json`：%d 项全过；`dp-viewer-check.json`：%d 项全过，无页面错误。' % (CHK['checks'], VCH['checks']), '',
    '- 驾驶座图除窗外、卡片、追兵标记和主仪表读数外与实拍逐像素相同；窗内不为命中加光（MAIN321）。',
    '- 卡片只放现装演练在该状态提供的按钮。720p 标记位置为 1080p 的 2/3。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
# ---------------------------------------------------------------- freeze
files = {}
for k in ('F1', 'F2', 'F3', 'F4', 'F5'):
    for r in ('720', '1080'):
        files['player/seat-%s-%s.png' % (k, r)] = os.path.join(W, 'player', 'seat-%s-%s.png' % (k, r))
        if k in ('F1', 'F2', 'F3'): files['player/pod-%s-%s.png' % (k, r)] = os.path.join(W, 'player', 'pod-%s-%s.png' % (k, r))
for n in ('dp-sample.html', 'dp-events.md', 'dp-check.json', 'dp-viewer-check.json'): files[n] = os.path.join(W, n)
files['README.md'] = os.path.join(W, 'README-package.md')
for n in ('sim.json', 'pod.json', 'compose.json'): files['data/' + n] = os.path.join(W, 'data', n)
for p in ('P1', 'P2', 'P3'): files['renders/%s-pod.png' % p] = os.path.join(W, 'renders', p + '-pod.png')
for n in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, n)): files['source/' + n] = os.path.join(SRC, n)
json.dump({'inputs': FP, 'generator': 'dp_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists: frozen packages are never overwritten'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *rel.split('/'))), rel) for rel in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError:
        time.sleep(3)
entries = {}
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8-sig').read().splitlines():
    h, rel = line.split('  ', 1); entries[rel] = h; assert sha(os.path.join(PKG, *rel.split('/'))) == h, rel
actual = {os.path.relpath(os.path.join(d, f), PKG).replace('\\', '/') for d, _, fs in os.walk(PKG) for f in fs}
assert actual == set(entries) | {'SHA256SUMS.txt'}, actual ^ (set(entries) | {'SHA256SUMS.txt'})
size = sum(os.path.getsize(os.path.join(PKG, *r.split('/'))) for r in actual)
print('PACKAGE', PKG, 'files', len(actual), '%.1f MB' % (size / 1e6), 'checks', CHK['checks'], VCH['checks'], 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
