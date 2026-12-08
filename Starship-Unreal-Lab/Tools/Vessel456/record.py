"""Record the isolated robot result and the bounded cargo-lift repair."""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
E = LAB / 'Automation/Evidence/Vessel456'
T = LAB / 'Tools/Vessel456'
sys.path.insert(0, str(LAB / 'Tools'))
from Session370.capture import read, write, sha, sources
from Workflow.shared_markdown import replace_section, insert_before
from Workflow.plan import create

def ref(p):
    return dict(path=str(p), sha256=sha(p))

current = read(E / 'native-current.json')
assert current['passed'] and current['productionSourceHashes'] == sources()
N = Path(current['folder'])
R = E / 'native/20261111-141624-192196'
n, prior = read(N / 'native.json'), read(R / 'native.json')
assert n['passed'] and n['writes'] == 0
assert [x['name'] for x in prior['checks'] if not x['passed']] == ['return stows again at same berth']
old = read(R / 'input-hashes.json')['candidate']
changed = 'candidate/Private/WayfarerEngineerPawn.cpp'
after = (T / changed).read_bytes()
new = (b'        // The 70cm berth has only 1cm margin around the measured flat footprint.\n'
       b'        // Approach its centre with the swept mover; do not snap or relax clearance.\n'
       b'        AdvanceWalk(Dt,FVector::DistSquared2D(Destination,StandbyFeet())<.01?.25:4.);')
assert after.count(new) == 1
assert hashlib.sha256(after.replace(new, b'        AdvanceWalk(Dt);')).hexdigest() == old[changed]
for name, digest in current['inputs']['candidate'].items():
    assert sha(T / name) == digest
    if name != changed:
        assert old[name] == digest

safety = []
for folder in sorted((E / 'native').iterdir()):
    assert read(folder / 'host-restored.json')['passed']
    for phase in ('compile', 'robot'):
        p = folder / (phase + '-safety.json')
        d = read(p)
        assert d['windows'] == d['endpoints'] == 0
        safety.append(dict(evidence=ref(p), exitCode=d['exitCode']))
for p in sorted((E / 'support-native').rglob('*safety.json')):
    d = read(p)
    assert d['windows'] == d['endpoints'] == 0
    safety.append(dict(evidence=ref(p), exitCode=d['exitCode']))
current.update(hostRestored=True, noBackgroundTests=True)
write(E / 'native-current.json', current)

cpu = read(E / 'support-cpu.json')
geometry = read(E / 'support-native/geometry-review.json')
transform = read(E / 'support-native/transform-r1/transforms.json')
clearance = read(E / 'support-clearance.json')
assert cpu['identityVerified'] and geometry['passed'] and transform['passed'] and clearance['passed']
assert all(not x['proposedBottomTrimHits'] for x in clearance['beamCrossing'])
assert len(clearance['supportPiercesClosedBeamAt075']) == 4
P = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support'
assert sha(P / 'SHA256SUMS.txt') == cpu['packageSha256sums']
contract = LAB / 'Docs/ArtContracts/ART-SHIP-C03-lift-support-repair-main456.json'
cleanup = read(E / 'cleanup.json')

review = dict(
    task='MAIN456', status='Robot C03 transit accepted in isolation. Eight lift support imports and native transform composition accepted; carriage repair required before full integration.',
    robot=dict(native=ref(N / 'native.json'), prior=ref(R / 'native.json'),
        accepted=['four work-site routes', 'fold and unfold', 'overhead block', 'pause', 'player yield', 'return and stow at original berth'],
        reuse=[x['name'] for x in prior['checks'] if x['passed']],
        reuseProof='Exact reverse of the final home-target tolerance edit reproduces the prior EngineerPawn SHA; all other candidate files unchanged.',
        change='Home-target swept approach tolerance 4 -> 0.25cm; no teleport or reduced flat-footprint clearance.',
        reason='70x70cm raised berth, radius34cm footprint; 2.65cm off-centre stop previously prevented folding.',
        finalFrames=n['frames'], finalTravelCm=n['travelCm'], sampledMaxWheelGapCm=n['maxWheelGapCm'], writes=n['writes'],
        scope='Installed 21-bone robot and actual C03 triangle ground in a transient native world; independent wheel evidence sampled every 0.5s. Not a repair work-order/contact animation or full-game save test.'),
    support=dict(package=ref(P / 'SHA256SUMS.txt'), files=29, meshes=8, triangles=904,
        registration=ref(E / 'support-cpu.json'), geometry=ref(E / 'support-native/geometry-review.json'),
        transforms=ref(E / 'support-native/transform-r1/transforms.json'), assets=ref(E / 'support-native/assets.json'),
        maxPositionCm=geometry['maxPositionCm'], maxNormalDegrees=geometry['maxNormalDegrees'],
        maxParentMatrixCm=transform['nativeMatrixMaxCm'], maxJointMismatchCm=transform['nativeJointMismatchMaxCm'], samples=221,
        accepted=['two UV layers', 'slot mapping', 'winding/normals', 'import/reopen', 'native Transform parent composition', 'paired joint centres'],
        scope='Native Transform composition is not a full attached-scene sweep. Author 26 checks reused by scope, not rerun.',
        blockers=['E456-01 closed carriage beams pierced by unfolding support', 'E456-02 old carriage underside crosses sill hull/liner'],
        clearance=ref(E / 'support-clearance.json'), replacement='SM_C03_CargoLift_Carriage.fbx only',
        existingVisualConnectionToleranceCm=.1, acceptedExistingGapCm=.05,
        thinArms='Keep engineering greybox section 2x1.8cm. No final appearance or load-bearing claim.', collision='Display-only support; unchanged original movement/collision rules.'),
    repairedHarnessIssues=[
        dict(folder='20261111-141318-517431', issue='BeginPlay re-enabled synthetic runtime tick without a campaign scene; exit3. Disable runtime/player ticks after BeginPlay. This run is not accepted.'),
        dict(folder='support-native/reload', issue='Unreal Python Transform expects Rotator rather than Quat; geometry export/reopen completed, composition failed. Fixed q.rotator() and reran only transforms, not imports.')],
    unresolved=['One carriage mesh repair', 'C03 robot contact poses and work orders', 'Actual port and whole-ship clearance', 'Safe vessel selection/restore', 'Ordinary Shipping and GPU acceptance'],
    authorNext=ref(contract), prompt=ref(E / 'claude-prompt.txt'), images=read(E / 'figures/index.json'),
    safety=safety, cleanup=ref(E / 'cleanup.json'), cleanupBytes=int(cleanup['bytes']),
    installed=False, gpuVerified=False, playableShip=False, desktop=448, editor=448,
    personalSaveAccessed=False, unityChanged=False, frozenPackagesChanged=False,
    productionSourceUnchanged=True, hostRestored=True, noBackgroundTests=True)
write(E / 'review.json', review)
receipt = LAB / 'Docs/ArtContracts/ART-SHIP-C03-robot-and-lift-main456-review.json'
write(receipt, review)
registry = LAB / 'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--candidate-p2-lift-support.json'
entry = read(registry)
entry.update(engineeringReceipt=str(receipt), engineeringReceiptSha=sha(receipt),
             engineeringStatus='Eight imports/native parent transforms accepted; E456-01/02 require one carriage replacement. No runtime install.', allowedNext=str(contract))
write(registry, entry)

block = f'''## MAIN456 · 雪鸮机器人停放与船型路径（Codex，2026-11-11，隔离原生通过；货梯一件待修）

Tools/Vessel456隔离适配按船型提供停放点、导航范围、地面高度带；复用安装的21骨机器人、47.89cm/s移动、实际C03网格地面、四轮贴地和现装收展/让行。两制冷柜、两推进工位路线通过；顶上受阻不展开/不移动，暂停冻结，玩家接近让行后回原泊位。到达不授予维修进度、不冒称接触动画或正式抢修完成。

发现并修复真实归位问题：70×70cm停放台只比半径34cm平地检测多1cm余量，旧4cm到点容差会停偏2.65cm而无法收起。只把返回原泊位的实际扫掠移动容差改为0.25cm，不瞬移、不放松净空。此前全路线成功项复用；最终只复测受影响的左推进往返、让行和归位收起，1028帧/43.973m，采样轮底差最大1cm、写盘0。该一处改动反向还原后SHA等于原路线测试候选，其余候选文件SHA一致。

本轮收到candidate-p2-lift-support（60bc8fbc…，29文件），8件904面只导入Inspection456/C03Support。双UV/槽/绕序/法线及跨进程重开通过，位置差0.000091553cm。原生Transform父子组合221位置，矩阵差0.000010108cm、配对铰点差0.000017945cm；这是原生变换验证，不是完整绑定场景扫掠或GPU观感。作者26项按范围复用，不重复出包。

两阻断已独立复现：E456-01支承从封闭实心边梁穿出（t=.75四件真实三角命中）；E456-02既有滑架外移穿门槛船壳/内衬。只返修SM_C03_CargoLift_Carriage.fbx，按ART-SHIP-C03-lift-support-repair-main456.json开真实机构槽并把边梁底从Z−30内收到≥−28.5、顶面−22不变；101位置局部方案对门槛交叠0，仍需作者成件后复验。接受现有0.05cm视觉装配缝（容差0.1cm）和工程灰模细杆，最终观感待实拍，不要求本轮载荷计算。

完整Claude提示词已先在聊天给出；主要阶段一件滑架修订，≤600面/0贴图/2图/2次尝试，八支承件和既有机构原样引用。备用两制冷柜复用现有机器人作业动作的接触位，只测站位±40cm/朝向及扫掠，不自制新动作。N374-01仍留实际UI11。

工程失败留证：首次临时世界BeginPlay重新启用运行时Tick造成缺场景退出，随后在BeginPlay后关闭该Tick；支承重开后Python Transform误传Quat，已改Rotator、只重跑矩阵部分。前者不当通过，后者复用已完成的网格导出检查。所有宿主已恢复，窗口/端点0；未用GPU或OS输入、未访问个人档，Unity/源包/冻结包保持。清理{int(cleanup['bytes'])}字节同SHA构建重复备份，唯一回退与日志保留。

回执Vessel456/review.json；两张CPU原生数据图，非游戏实拍。桌面/编辑器仍448。下一工程为修后货梯装卸联动、港口整船净空和安全换船，再做完整Shipping验收；不重验未变的UI/经济/路线。

'''
for path in [LAB / 'Docs/ArtRequests.md', ROOT / 'Starship-Interior/docs/并行开发.md']:
    text = path.read_text(encoding='utf-8-sig')
    a = text.index('## MAIN456 · 雪鸮机器人停放与船型路径')
    b = text.index('## MAIN455 · 雪鸮实物装卸与坡边联动', a)
    assert text[a:b].count('\n## ') == 0, 'Concurrent entry: merge explicitly'
    replace_section(path, '## MAIN456 · 雪鸮机器人停放与船型路径', '## MAIN455 · 雪鸮实物装卸与坡边联动', block)
replace_section(LAB / 'Docs/美术资源与优化清单.md', 'MAIN455当前作者任务：', 'MAIN449当前作者任务：', '''MAIN456当前作者任务：8件货梯支承原生导入/父子矩阵通过，仅滑架实心边梁容纳与擦门槛阻断。按ART-SHIP-C03-lift-support-repair-main456.json另目录只修SM_C03_CargoLift_Carriage.fbx，原8件/平台/坡边/行程复用，≤600面/0贴图/2图/2次尝试。备用两制冷柜复用现有机器人动作的接触位与空间核对，不重做模型/动作。此前MAIN449等“当前”均属历史，不重开。

''')
insert_before(LAB / 'Docs/总体策划.md', '**MAIN455当前状态', '''**MAIN456当前状态（2026-11-11）**：C03机器人四工位到达、让行、返回收起在实际网格隔离原生环境通过，修复停放台到点容差；未接维修动作。8件货梯支承导入和父子变换通过，整套待一件滑架开槽/收底返修。仍需港口净空、安全换船、完整Shipping/GPU；桌面/编辑器448。

''', identity='**MAIN456当前状态')
write(E / 'test-plan-final.json', create([p.relative_to(LAB).as_posix() for p in T.rglob('*') if p.is_file()],
    task='MAIN456', test_only=True, impacts=('navigation',),
    scope_review='Isolated candidate/native engineering evidence only. Client visual/flight checks deferred until carriage repair and playable C03 integration; no production publication. Reuse unchanged route checks; final targeted return regression only.'))
print(dict(receipt=str(receipt), robot='isolated-native-pass', support='imports-transforms-pass; carriage-repair-required', desktop=448, cleanupMiB=round(cleanup['bytes']/1048576, 2)))
