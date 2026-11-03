# ART-GP-006-ROBOT-bench-work (Claude): freezes the bench-work samples into staging-p0 - the author blend with the three actions (links the
# MAIN325 reference), bench-work.json (phase map, per-frame distances), the keyframe renders, four review boards, bench-work.md, README,
# source and SHA256SUMS - then verifies. Refuses if an input moved since the build, or if staging-p0 already exists.
# Usage: python bw_package.py <游戏 root> <package dir>
import sys, os, json, shutil, hashlib, time
ROOT, K = sys.argv[1:3]; W = os.path.join(K, 'work'); SRC = os.path.join(K, 'source'); PKG = os.path.join(K, 'staging-p0')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rp = lambda rel: os.path.join(ROOT, *rel.split('/'))
INPUTS = ['Starship-Unreal-Lab/Automation/Evidence/RobotBench325/K01-maintenance-bench.blend', 'Starship-Unreal-Lab/Automation/Evidence/RobotBench325/station-fit.json',
          'Starship-Unreal-Lab/Automation/Evidence/RobotBench325/station-capsule.json', 'Starship-Unreal-Lab/Docs/ArtContracts/工程检修台机械臂-main325.md', 'Starship-Unreal-Lab/Docs/ArtRequests.md',
          'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1/source/Robot_P1_source.blend',
          'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1/reports/motion.json',
          'Starship-Interior/artifacts/gameplay-art/ART-GP-006-ROBOT-engineer-v1/staging-p1/reports/rig.json']
FP = {rel: sha(rp(rel)) for rel in INPUTS}
D = json.load(open(os.path.join(W, 'data', 'bench-work.json'), encoding='utf-8'))
assert D['benchSha256'] == FP[INPUTS[0]] == 'f931528dd9001a4731cadbc15bc83116c35db6ccbf3d28b8bb6876858b23d55c', 'reference moved'
C = D['clips']; n, t, h = C['normal'], C['takeover'], C['takeover_hold']
for k, s in C.items():
    assert all(v == 0 for v in s['overlaps'].values()), (k, 'overlap')
    assert not s['wheelsMovedWhileArmOrMastOut'], (k, 'wheels moved with the arm or mast out')
    assert s['minProbeCm'] >= 0.199, (k, 'probe closer than 2 mm')
assert abs(n['minProbeCm'] - 0.2) < 0.005 and abs(h['minProbeCm'] - 0.2) < 0.005, 'the probe must reach the 2 mm stop when the work runs'
sec = lambda f: '%.2f' % (f / D['fps'])
E, T, H = n['events'], t['events'], h['events']
md = ['# 四轮轮机员 · 工程检修台动作样板（staging-p0）', '',
      '依据 MAIN325《工程检修台机械臂》、MAIN326 与 ART-GP-006-ROBOT P1（冻结骨架、`reports/motion.json`）。冻结源 `Robot_P1_source.blend` 只读打开，另存为 `blend/RobotA_bench_work.blend`；检修台参照 `K01-maintenance-bench.blend`（SHA `f931528d…`）以**链接**方式引用，没有拷贝或改动。', '',
      '## 对位', '',
      '- 机器人骨架原点放在 `RobotRoot_work`（参照文件已换成以它为原点的作者厘米坐标：+X 前、+Y 左、+Z 上），缩放 1。',
      '- 探头沿 +X 接近 `Contact_control_module`（50.2, −21.2, 124.0），落在 `%s` 外表面，停在 **0.20 cm** 处（%s）。' % (D['reference']['housing'], '正常完工第 %d 帧起保持' % n['minProbeFrame']),
      '- 手臂路径用 P1 已验收的机构候选 `A_work`（第 %.2f–70 帧，臂三节 + 抽屉 2），按关节空间弧长重排成作业量 W∈[0,1]；桅杆和传感头（观察）用 `A_work` 第 0–60 帧，作观察量 M∈[0,1]。没有新骨骼、没有新网格。' % D['armPath']['aWorkFrames'][0],
      '- 驶入路径：从 MAIN324 等候点 (%.2f, %.2f) 沿 %.1f cm 曲线到工位，起点朝向 %.1f°、终点 0°；轮角按实际位移（`motion.json`：(dx ∓ 13·dyaw) / 12.1951 cm）。' % (
          D['path']['from'][0], D['path']['from'][1], D['path']['lengthCm'], D['path']['startYawDeg']), '',
      '## MAIN327 关键帧标记（30 fps）', '',
      '| 标记 | 正常完工 | 伸臂途中接管 | 保持段接管 |', '|---|---|---|---|',
      '| 到岗（停稳） | %d | %d | %d |' % (E['settled'], T['settled'], H['settled']),
      '| 授权（开工事件，臂仍收起） | %d | %d | %d |' % (E['workStart'], T['workStart'], H['workStart']),
      '| 伸臂 | %d–%d | %d–%d（接管） | %d–%d |' % (E['workStart'], E['contact'], T['workStart'], T['interrupt'], H['workStart'], H['contact']),
      '| 探头接触（0.20 cm） | %d | 未接触 | %d |' % (E['contact'], H['contact']),
      '| 接管 | — | %d | %d |' % (T['interrupt'], H['interrupt']),
      '| 完全收臂（臂与抽屉到位） | %d | %d | %d |' % (E['armIn'], T['armIn'], H['armIn']),
      '| 收妥（臂与桅杆都到位） | %d | %d | %d |' % (E['stowed'], T['stowed'], H['stowed']),
      '| **车轮最早可动** | **%d** | **%d** | **%d** |' % (E['movable'], T['movable'], H['movable']), '',
      '## 两段短样（30 fps）', '',
      '| 阶段 | 正常完工（帧 / 秒） | 舰长中途接管（帧 / 秒） |', '|---|---|---|',
      '| 驶入 → 停稳 | 0–%d / %s | 同左 |' % (E['settled'], sec(E['settled'])),
      '| 观察（升桅、传感头对准设备，臂收起） | %d–%d | 同左 |' % (E['observeStart'], E['observeDone']),
      '| 等待授权（臂收起，不动轮） | %d–%d | 同左 |' % (E['observeDone'], E['workStart']),
      '| 开工事件 → 伸臂 | %d → %d（%s 秒到接触） | %d → 接管时 W = %.2f |' % (E['workStart'], E['contact'], sec(E['contact'] - E['workStart']), E['workStart'], t['maxW'] if t['maxW'] < 1 else 1.0),
      '| 保持探测（探头 0.20 cm，传感头小幅扫视） | %d–%d | — |' % (E['contact'], E['workEnd']),
      '| 完工 / 接管事件 | 完工 %d | 接管 %d：4 帧内刹停（最多再伸到 W = %.3f），再从停住处平顺收回 |' % (E['workEnd'], T['interrupt'], t['maxW']),
      '| 臂收回到位 | %d | %d |' % (E['armIn'], T['armIn']),
      '| 降桅 | %d–%d | %d–%d |' % (E['mastDownStart'], E['stowed'], T['mastDownStart'], T['stowed']),
      '| **收妥** | **%d**（%s 秒） | **%d**（%s 秒） |' % (E['stowed'], sec(E['stowed']), T['stowed'], sec(T['stowed'])),
      '| **最早可离岗（车轮可动）** | **%d** | **%d** |' % (E['movable'], T['movable']),
      '| 倒车离岗到等候点 | %d–%d | %d–%d |' % (E['movable'], E['away'], T['movable'], T['away']), '',
      '另测「保持段接管」（第 %d 帧接管，不出图）：收妥 %d，最早可离岗 %d。' % (H['interrupt'], H['stowed'], H['movable']), '',
      '## 间距与安全', '',
      '| 量 | 正常完工 | 舰长中途接管 | 保持段接管 |', '|---|---|---|---|',
      '| 探头到机壳最小 | %.2f cm（第 %d 帧） | %.2f cm（第 %d 帧，未到接触） | %.2f cm（第 %d 帧） |' % (n['minProbeCm'], n['minProbeFrame'], t['minProbeCm'], t['minProbeFrame'], h['minProbeCm'], h['minProbeFrame']),
      '| 手臂与抽屉到机壳最小 | %.2f cm | %.2f cm | %.2f cm |' % (n['minArmHousingCm'], t['minArmHousingCm'], h['minArmHousingCm']),
      '| 手臂与抽屉到其他部件最小 | %.2f cm（第 %d 帧，%s） | %.2f cm（%s） | %.2f cm |' % (n['minArmOtherCm'], n['minArmOtherFrame'], n['minArmOtherPart']['part'], t['minArmOtherCm'], t['minArmOtherPart']['part'], h['minArmOtherCm']),
      '| 车身到参照件最小（含行驶） | %.2f cm（%s） | %.2f cm（%s） | %.2f cm |' % (n['minBodyCm'], n['minBodyPart']['part'], t['minBodyCm'], t['minBodyPart']['part'], h['minBodyCm']),
      '| LOD0 / LOD1 / LOD2 与参照三角形相交 | %s | %s | %s |' % ('/'.join(str(v) for v in n['overlaps'].values()), '/'.join(str(v) for v in t['overlaps'].values()), '/'.join(str(v) for v in h['overlaps'].values())),
      '| 臂或桅杆未收妥时车轮 / 车身移动 | 无 | 无 | 无 |', '',
      '车身最小值在接触保持时出现，即探头本身；地板件（%s）只查相交，不计间距（车轮离地 0.08 cm）。' % '、'.join(D['floorParts']), '',
      '## 给工程的阶段映射', '',
      '- **到岗**（`CrewPresent`）= 停稳。之后只升桅观察，臂保持收起，直到真实开工事件（授权后进入隔离 / 旁路）才让 W 从 0 走到 1；演练的隔离 2 秒、旁路 4 秒只用于预览，保持段长度按工单实际结束。',
      '- **完工**（工单结束）：W 1 → 0（66 帧），W ≤ 0.25 时开始降桅（36 帧）；W 和 M 都为 0 才允许移动。',
      '- **舰长接管**（`OperatorAtConsole` / 中断）：W 以当前速度在 4 帧内匀减速停住，再从停住处平滑收回（时长 66·W 帧，至少 12 帧）；不重播、不跳帧。M 同上规则。',
      '- **暂停**：W、M、轮角定格。**恢复 / 读档**：按工单阶段直接重建——授权前 W = 0、M = 1；作业中 W = 1、M = 1（不补播伸臂）；完工或接管后按收回规则从当前值继续。',
      '- 美术引用名 `engineering.drive_service_probe` 只用于对位；运行时仍只认 `engineering`。没有套到左右推进舱外壳。', '',
      '## 文件', '',
      '- `blend/RobotA_bench_work.blend`：P1 机器人 + 三个动作 `A_bench_normal`、`A_bench_takeover`、`A_bench_takeover_hold`；检修台为链接引用（相对路径，与 work/ 同深度）。',
      '- `kf-01-正常.png`、`kf-02-接管.png`：侧面 / 斜后方关键帧拼板（到岗、等待授权、伸臂、接触保持、收妥且车轮可动、离岗；接管段为接管、刹停、收回中、收妥、离岗；附 W / M、探头间距）。MAIN327 的精确标记帧见上表，保持段接管只测量、不出图。`kf-03-接触特写.png`；`kf-04-间距.png`：逐帧探头距离。',
      '- `renders/`：拼板用的原始渲染（1280×720，Cycles CPU）。`data/bench-work.json`：逐帧位置、W、M、轮角、各项间距与相交数。', '',
      '## 仍需工程实测', '',
      '- 连续运动、玩家挡路、门口避让、正式客户端里的轮子打滑与工具对准（MAIN325 已列）。本样板的相交与间距只对静态参照件。']
open(os.path.join(W, 'bench-work.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
readme = '\n'.join(['# ART-GP-006-ROBOT · 工程检修台作业动作（staging-p0）', '',
    '四轮轮机员在工程检修台的两段可打断短样：正常完工（到岗 → 观察 → 等授权 → 伸臂 → 保持探测 → 收臂 → 离岗）与舰长中途接管（伸臂途中刹停，从当前姿势收回，收妥才动轮）。对位 `RobotRoot_work` / `Contact_control_module`，探头停在机壳外 0.20 cm。没有覆盖 Unreal，冻结的 P1 包与 MAIN325 参照均未改动。', '',
    '- 正常完工：停稳第 %d 帧，接触第 %d 帧，收妥第 %d 帧，**最早可离岗第 %d 帧**。' % (E['settled'], E['contact'], E['stowed'], E['movable']),
    '- 舰长中途接管：接管第 %d 帧，收妥第 %d 帧，**最早可离岗第 %d 帧**。' % (T['interrupt'], T['stowed'], T['movable']),
    '- 探头到机壳最小 %.2f cm；三档模型全程与参照件无相交；臂或桅杆未收妥时车轮从不转动。' % n['minProbeCm'], '',
    '详见 `bench-work.md`。'])
open(os.path.join(W, 'README-package.md'), 'w', encoding='utf-8', newline='\n').write(readme)
files = {'README.md': os.path.join(W, 'README-package.md'), 'bench-work.md': os.path.join(W, 'bench-work.md'), 'data/bench-work.json': os.path.join(W, 'data', 'bench-work.json'),
         'blend/RobotA_bench_work.blend': os.path.join(W, 'blend', 'RobotA_bench_work.blend')}
for nme in ('kf-01-正常.png', 'kf-02-接管.png', 'kf-03-接触特写.png', 'kf-04-间距.png'): files[nme] = os.path.join(W, nme)
for r in D['renders']: files['renders/' + r['file']] = os.path.join(W, 'renders', r['file'])
for nme in sorted(os.listdir(SRC)):
    if os.path.isfile(os.path.join(SRC, nme)): files['source/' + nme] = os.path.join(SRC, nme)
json.dump({'inputs': FP, 'generator': 'bw_package.py'}, open(os.path.join(W, 'data', 'inputs.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); files['data/inputs.json'] = os.path.join(W, 'data', 'inputs.json')
assert not os.path.exists(PKG), 'staging-p0 exists'
tmp = PKG + '.partial'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
for rel, src in files.items():
    dst = os.path.join(tmp, *rel.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)
open(os.path.join(tmp, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(tmp, *r.split('/'))), r) for r in sorted(files)))
for i in range(6):
    try: os.rename(tmp, PKG); break
    except OSError: time.sleep(3)
for line in open(os.path.join(PKG, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines():
    hh, rel = line.split('  ', 1); assert sha(os.path.join(PKG, *rel.split('/'))) == hh, rel
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(PKG) for f in fs)
print('PACKAGE', PKG, 'files', len(files) + 1, '%.1f MB' % (size / 1e6), 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
