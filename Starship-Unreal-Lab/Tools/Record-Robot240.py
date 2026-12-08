"""Record MAIN240 CPU-only result; never install, publish, or edit author packages."""
from pathlib import Path
import importlib, json, hashlib

L=Path(__file__).resolve().parents[1]
O=L/'Automation/Evidence/RobotSupport240-20261030'
R=O/'runtime-20261030-142002-d27c26b0'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
v=importlib.import_module('Verify-Robot239'); frozen=v.guard()
run=read(R/'status.json'); report=read(R/'engineer-runtime-verification.json'); robot=report['robot239']
assert run['passed'] and run['productionUnchanged'] and run['pid'] is None
assert report['passed'] and robot['passed'] and len(robot['checks'])==26
snapshot=importlib.import_module('Verify-EngineerRuntime').snapshot
assert snapshot()==read(R/'production-after.json'), 'Concurrent source/content change: do not claim same-source result'
base=read(O/'runtime-20261030-135357-75d1c986/production-before.json')
now=snapshot()
protected=lambda rows:{k:h for k,h in rows.items() if k.startswith('Content/') or '/Binaries/' in k or k.startswith('Config/')}
assert protected(base)==protected(now)
cleanup=read(L/'Automation/Evidence/Cleanup-20261030-142406-604/result.json')
assert cleanup['state']=='completed'
gate=read(O/'gpu-gate.json'); assert gate['state']=='deferred-player-active' and not gate['gpuLaunched']
history=[]
for p in sorted(O.glob('runtime-*/status.json')):
    status=read(p); rr=p.parent/'engineer-runtime-verification.json'
    if rr.exists():
        x=read(rr).get('robot239',{})
        history.append(dict(evidence=p.parent.name,passed=status.get('passed',False),checksFailed=[i['name'] for i in x.get('checks',[]) if not i['passed']],movedFrames=x.get('movementFrames'),vertexOrFacePenetrationCm=x.get('nativeMaxPenetrationCm'),vertexOrFaceGapCm=x.get('nativeMaxSupportGapCm')))

result=dict(task='MAIN240',date='2026-10-30',verdict='CPU cabin-support candidate passed; GPU deferred; not installed',
    authorPackage=str(v.ART),authorManifestSha256=v.HASH,authorFiles=48,authorHashes=len(frozen),authorUnchanged=True,
    authorBlockingRevisions=[],candidateSourceUpdated=True,compiled=True,module=read(R/'module-identity.json'),
    installed=False,gpuVerified=False,desktopChanged=False,personalSaveAccessed=False,unityChanged=False,
    changes=['Robot-only exact visible-floor triangle queries, rounded tyre support and chassis pitch/roll; player collision unchanged.',
             'Shared measured wheel steering for visual pose and floor support; no root motion or authored rig changes.',
             'Flat standby footprint must pass current collision, not the planning query that ignores doors/player.',
             'Cooked CPU-buffer absence fails closed before access; explicit candidate hook only, normal human initialization unchanged.',
             'Empty-corridor audit moves its synthetic player aside and restores it; real collision is never disabled.',
             'Support acceptance now tests actual native triangle overlap as well as vertices; analytic narrow-strip/penetration/disjoint cases passed.'],
    cpu=dict(evidence=R.relative_to(L).as_posix(),robotChecksPassed=26,robotChecksTotal=26,existingRuntimeChecksPassed=59,
             pathsReached=4,movementFrames=robot['movementFrames'],threeLodWheelSurfaceSamples=robot['nativeWheelSamples'],
             homeFeetCm=robot['homeFeet'],homeFoldVertexHits=robot['homeSweepHits'],
             maxNativePenetrationCm=robot['nativeMaxPenetrationCm'],maxNativeSupportGapCm=robot['nativeMaxSupportGapCm'],
             lodPenetrationCm=robot['lodMaxPenetrationCm'],thresholds=dict(penetrationCm=.5,supportGapCm=2.25),
             oldFlow='Recruitment, original human repair, pause/save failure/reopen and transport regressions passed. This is not yet a full robot-playthrough certification.'),
    engineBlockers=[dict(id='E239-ENG01',state='CPU candidate fixed; GPU pending'),dict(id='E239-ENG02',state='CPU candidate standby sweep fixed; full-cycle GPU/edge sweep pending')],
    history=history,gpu=gate,
    remaining=['Build same-source Shipping candidate when GPU testing can proceed; MAIN239 package has old source and must not count as MAIN240 evidence.',
               'Ensure selected visible-floor vertex/index buffers survive cooking; set AllowCPUAccess only in isolated candidate assets, then verify packed runtime. Current fail-closed code is not proof that the data survives cook.',
               'Real materials/lighting, three LOD full fold/scan/hold/reverse, dynamic LOD, wheel appearance and threshold crossing.',
               'Robot-specific player yielding, repair attendance and complete task cycle; original human regression is not a substitute.',
               'Initial body overlap and continuous edge/face mechanism sweep remain distinct from sampled vertex trajectories.'],
    releasePolicy='No installed DLL, Content, config or desktop changes before same-source client acceptance; preserve current MAIN238 module and MAIN233-r2 desktop.',
    cleanup=dict(bytesRemoved=cleanup['bytesRemoved'],receipt='Automation/Evidence/Cleanup-20261030-142406-604/result.json'),
    claude='No new author blocker. Freeze robot P1; continue MAIN239 ART-UI-04-P0 after any explicitly assigned small repair; source currently present, no staging-p0 package yet.')
write(O/'review.json',result)
write(L/'Docs/ArtContracts/ART-GP-006-ROBOT-support-main240-review.json',result)
write(O/'gpu-pending.json',dict(task='MAIN240',state='deferred-player-active',noResidentWorker=True,notRunnableWithOld239Package=True,remaining=result['remaining']))
write(O/'final-protection.json',dict(passed=True,productionEntries=len(now),installedContentBinariesConfigUnchanged=True,
     candidateSourceHashes={k:h for k,h in now.items() if k.startswith('Plugins/WayfarerRuntime/Source/') and any(n in k for n in ('Robot','EngineerPawn'))},frozenP1Unchanged=True,desktopChanged=False,unityChanged=False,personalSaveAccessed=False))

def section(p,title,body):
    original=p.read_text('utf-8-sig'); s=original
    if title in s:
        start=s.index(title); end=s.find('\n## ',start+len(title)); end=len(s) if end<0 else end
        s=s[:start]+body.rstrip()+'\n'+s[end:]
    else:
        head,rest=s.split('\n',1);s=head+'\n\n'+body.rstrip()+'\n\n'+rest.lstrip('\n')
    assert p.read_text('utf-8-sig')==original, 'Shared document changed concurrently'
    p.write_text(s,encoding='utf-8')

section(L.parent/'Starship-Interior/docs/并行开发.md','## MAIN240 ·', '''## MAIN240 · 机器人支撑与收纳候选CPU通过，GPU因玩家游戏暂缓（2026-10-30）

延续MAIN239原包af53778d…88f1，48文件/47哈希未变，无新增作者返修。NIKKE PID16904仍运行，本轮无GPU/窗口/输入/UAC。候选源码新增机器人专用可视地面支撑、四轮实际转角与刚性底盘倾斜；选择平整待命位并验证实际碰撞，不固定抬整车，不改玩家碰撞或模型。正常人类初始化不启用，只在隔离审计明确接入；正式DLL MAIN238、桌面MAIN233-r2保持。

最终runtime-20261030-142002-d27c26b0：26项机器人专项、59项原运行流程通过，四条路线1656移动帧；三档3324个轮胎表面样本，最大穿入0.1683cm（门限0.5），最大支撑间隙1.6002cm（门限2.25）。合成待命点(200,-70,1.7300)，全收轮采样无盖板命中。原招聘/人类维修/读档/货运回归通过，不能替代机器人完整协作实机流程。

失败与修复保留：首轮规划查询忽略测试玩家，所选位置实际碰撞阻挡；收纳位改实际查询，空走廊测试将旧用例遗留的合成玩家移旁并恢复，不禁碰撞。转向时支撑未同步轮胎朝向，已共用实位移转角；加密圆弧采样后穿入减少。顶点离地检查将窄压板与粗LOD胎面中部接触误判成2.5441cm离地，改为原生三角形XY交叠求最小分离并用窄条/穿入/分离反例检查，保持原门限，结果1.6002cm。全部失败证据保留。

剩余：同源Shipping必须保留所需地面CPU缓冲（已加缺失失败停止，尚未封包验证）；GPU材质/动态LOD/完整收展、机器人让行/维修全程和更完整机构边面扫掠仍待验。旧MAIN239候选已过时，不能拿旧图验新代码；玩家游戏运行时不额外生成大型待用包。回执Docs/ArtContracts/ART-GP-006-ROBOT-support-main240-review.json，证据RobotSupport240-20261030。清理结束宿主3处再生缓存2.734GiB，源/资产/失败成功证据/二进制/候选保留；全部自有进程结束，无常驻待跑任务。个人档未访问，Unity/Claude源不动。

Claude继续MAIN239 ART-UI-04-P0主方案，当前仅source，尚无staging-p0交付。无明确作者阻断不重复机器人包；小返修之后立即主方案，非阻断精修最后。
''')
section(L/'Docs/ArtRequests.md','## MAIN240：','''## MAIN240：机器人舱内支撑候选CPU通过；Claude继续首次遭遇主方案

回执：[MAIN240工程结果](ArtContracts/ART-GP-006-ROBOT-support-main240-review.json)。四条路线、三档轮胎表面和新收纳位CPU检查通过；GPU仍因NIKKE运行暂缓，未安装/更新桌面。没有新增作者阻断项。不要更改机器人P1或据此把作者三个false标记改为true。

**直接给Claude：**先读本节、MAIN240回执和 `Docs/ArtContracts/ART-UI-04-encounter-guidance-main239.json`。机器人P1继续冻结，不重复出包；若后续出现明确归作者的阻断小修，另开版本修好后立即回到主任务。继续完成 **ART-UI-04-P0首次自卫遭遇指引方案**，复用GP007/008/009，覆盖发现威胁、识别、自卫/脱离、组件受损、维修衔接、结果未确认、恢复货运。区分现装/候选/缺接口，未知运行字段写null；不新增玩法、战斗数值或操作。交状态与信息归属、稳定ID短文案、字段缺口、逐资源SHA复用表、可编辑SVG/layout、4–6张1080p/720p含座舱可见带的CPU拼板、只读检查器、README/manifest/FILELIST/SHA256SUMS到约定staging-p0。保持文字简洁，HUD/屏幕/Tab不重复说明，覆盖暂停/终端/保存失败。审美由你决定，非阻断精修后排；不写Unreal、Unity、存档和冻结包，持续记录日志与改进建议，不把CPU图当实机结论。当前source已在制作，不另起同类包。
''')
section(L/'README.md','## MAIN240：','''## MAIN240：机器人支撑候选已过CPU，尚未安装

当前可运行工程仍MAIN238，桌面MAIN233-r2。机器人P1已交齐并完成原生导入；本轮修复地面/压板支撑、转向轮缘与待命收纳位置，四条路线及三档轮胎表面检查通过，未改玩家碰撞或作者模型。代码只在隔离测试启用；原角色继续可用。

NIKKE仍在运行，GPU验收未启动，也没有新实机图。下一次须生成MAIN240同源候选并确认地面CPU数据保留，再验材质/动态LOD/收展、机器人让行与维修完整流程；旧MAIN239包不能替代。个人档、Unity备用和Claude冻结源保留，已清结束缓存2.734GiB，无常驻测试。[本轮回执](Automation/Evidence/RobotSupport240-20261030/review.json) · [实机待验清单](Automation/Evidence/RobotSupport240-20261030/gpu-pending.json) · [Claude连续提示词](Docs/ArtRequests.md)。下方为历史记录。
''')
print('MAIN240 recorded; frozen package/protected production unchanged; CPU passed, no GPU/install/release.')
