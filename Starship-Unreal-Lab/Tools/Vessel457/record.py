"""Combine targeted accepted evidence without rewriting failed runs."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel457';T=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,insert_before
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
def run(n):return E/'native'/n
A=run('20261111-144900-987110'); B=run('20261111-145047-939101')
C=run('20261111-145658-958189'); D=run('20261111-145905-675871')
a,b,c,d=[read(p/'native.json') for p in (A,B,C,D)]
assert [x['name'] for x in a['checks'] if not x['passed']]==[k+' imported contacts agree with source placement' for k in ['outer_hub','belt_mine','silent_relay']]
assert b['passed'] and d['passed']
assert [x['name'] for x in c['checks'] if not x['passed']]==['one bay loaded with repaired carriage and all support parts']
assert c['contacts']==[] and c['supportJointMaxCm']<.01 and c['maxWheelGapCm']<1
ia,ib,ic,id=[read(p/'input-hashes.json') for p in (A,B,C,D)]
assert [k for k in ic if ic[k]!=id[k]]==['harness']
assert set(k for k in ia if ia[k]!=ib[k])=={'ports','harness'}
# Added forcedLod only changes the display-bounds comparison. The native full
# collision bounds are preserved byte-for-number in the two recorded reports.
for p in b['ports']:
 old=next(x for x in a['ports'] if x['id']==p['id'])
 assert old['contacts']==p['contacts']
for pointer in ['native-current.json','cargo-native-current.json']:
 r=read(E/pointer);assert r['passed'] and r['productionSourceHashes']==sources()
 r.update(hostRestored=True,noBackgroundTests=True);write(E/pointer,r)
for k,v in id['candidate'].items():assert sha(T/k)==v
safety=[]
for f in sorted((E/'native').iterdir()):
 assert read(f/'host-restored.json')['passed']
 for p in sorted(f.glob('*-safety.json')):
  s=read(p);assert s['windows']==s['endpoints']==0;safety.append(dict(evidence=ref(p),exitCode=s['exitCode']))
for p in sorted((E/'carriage-native').rglob('*safety.json')):
 s=read(p);assert s['windows']==s['endpoints']==0;safety.append(dict(evidence=ref(p),exitCode=s['exitCode']))
cpu=read(E/'carriage-cpu.json');geo=read(E/'carriage-native/geometry-review.json');clr=read(E/'carriage-clearance.json')
assert cpu['identityVerified'] and geo['passed'] and clr['passed']
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1'
assert sha(P/'SHA256SUMS.txt')==cpu['packageSha256sums']
cleanup=read(E/'cleanup.json')
contract=LAB/'Docs/ArtContracts/ART-SHIP-C03-cockpit-surfaces-main457.json'
receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-berth-and-carriage-main457-review.json'
review=dict(task='MAIN457',status='Isolated native berth and repaired cargo lift accepted; full playable ship not yet integrated',
 ports=dict(fullRun=ref(A/'native.json'),placementCorrection=ref(B/'native.json'),
  acceptedChecks=[x['name'] for x in a['checks'] if x['passed']]+[x['name'] for x in b['checks'] if x['passed']],
  reuseProof='Candidate code unchanged. Display LOD bounds corrected; recorded native collision bounds identical for all105 outer contacts. Collision sweep not rerun.',
  summary=[dict(id=x['id'],cases=x['cases']) for x in a['ports']],
  contacts=498,hangars=3,pads=5,hangarFloorCm=-163.49998569488525,hangarOffsetCm=98.50001430511475,
  padFloors='Both current allowed endpoints -185/-165cm, not a measurement of an active campaign port. Runtime must supply actual floor.',groundClearanceCm=2,
  scope='Installed port contacts and Vessel455 deployed/expanded scene. Two-end hangar ingress, pad ascent/descent and high turn, 50-position door/ramp/lift envelope; no complete campaign approach or vessel switching.'),
 carriage=dict(package=ref(P/'SHA256SUMS.txt'),files=24,triangles=180,geometry=ref(E/'carriage-native/geometry-review.json'),clearance=ref(E/'carriage-clearance.json'),
  collision='Replace two obsolete solid beams with20 axis-aligned convex channel boxes;360 occupancy cells agree with raw FBX parity. Original bridge retained.',
  integrationScene=ref(E/'support-scene.json'),originalEightSupports='Reuse Inspection456/C03Support and its native geometry receipt, no reimport',
  closedIssues=['E456-01','E456-02'],roofCm=.18,roofDecision='Accept engineering-greybox geometry; no structural strength or final appearance certification',
  oldSolidBeamControl=clr['oldSolidBeamIntersectionsAt075'],authorChecksReused=21,authorChecksRerun=False),
 cargo=dict(fullRun=ref(C/'native.json'),loadingCorrection=ref(D/'native.json'),
  acceptedChecks=[x['name'] for x in c['checks'] if x['passed']]+[x['name'] for x in d['checks'] if x['passed']],
  reuseProof='All candidate, scene and input hashes identical; only harness corrected self-owned cargo expected last bay and added load-only exit. Unload/blocked/resume/return checks reused.',
  fullCycleFrames=c['frames'],supportJointMaxCm=c['supportJointMaxCm'],wheelGapMaxCm=c['maxWheelGapCm'],maxTiltDegrees=c['maxTiltDegrees'],geometryContacts=c['contacts'],
  scope='One8U own-cargo cycle with actual rover, lift, channel collision and eight attached support components; prior four-bay routing evidence retained.'),
 robotContact=dict(proposal=ref(P/'data/robot-contact-sites.json'),status='received only; work-pose native verification pending',standDeltaYcm=6.8,newMotionRequired=False),
 repairedTestIssues=['Initial AABB corner/door-count/high-turn test assumptions corrected before accepted port run',
  'Port manifest bounds use displayed LOD while collision retains LOD0; only metadata check rerun',
  'SupportPivot shadowing compile error fixed',
  'Own-trade loads from last bay; initial harness assumed first bay. Only loading assertion rerun'],
 safety=safety,cleanup=ref(E/'cleanup.json'),cleanupBytes=int(cleanup['bytes']),images=read(E/'figures/index.json'),
 authorNext=ref(contract),prompt=ref(E/'claude-prompt.txt'),
 remaining=['Ship-specific screen/widget integration','Robot contact action native adaptation','Safe vessel selection and save/restore','Complete Shipping sailing and GPU acceptance'],
 installed=False,gpuVerified=False,playableShip=False,desktop=448,editor=448,personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,productionSourceUnchanged=True,hostRestored=True,noBackgroundTests=True)
write(E/'review.json',review);write(receipt,review)
registry=Path(cpu['registry']);entry=read(registry);entry.update(engineeringReceipt=str(receipt),engineeringReceiptSha=sha(receipt),engineeringStatus='Carriage and eight-support actual cargo linkage accepted in isolated native scene; E456-01/02 closed. No production install.',allowedNext=str(contract));write(registry,entry)
block=f'''## MAIN457 · 雪鸮港口停泊基准与净空（Codex，2026-11-11，隔离原生通过）

现装港口不挪地面，新增隔离WayfarerVesselBerth按C03部署基准Z−260求停泊偏移，保留2cm地面余量。3机库393接触件、外港105接触件及5港坪现装盒进入原生查询；机库地面实测−163.50，船原点偏移+98.50cm。闭门阻挡、开门后双端各120m进出通过；五港坪起降及25m高处逐度转向通过，门梯/货梯50位置展开无阻挡。港坪地面只测现行允许范围−185/−165两端，不冒称已读取正式航次实际高度。

作者滑架r1（1df26bc3…24文件）已到，仅一件180面导入Inspection457/C03Carriage并重开；两UV/原槽/法线通过，位置差0.000091553cm。开口槽改成20个真实实体凸盒，360格占用与原FBX射线一致，原桥板不动。101位置支承非固定件交叠0，旧实心梁t=.75阳性236处；门槛/内衬局部扫掠0。E456-01/02关闭。顶板0.18cm接受工程灰模，不称承载计算或最终观感通过；0.05cm装配缝沿MAIN456。

8支承原件复用原生导入，只由cargo_lift t驱动实际父子组件。完整8U装卸3673帧：受阻冻结/恢复、入库后等归位、全部收妥通过，实际车货对场景采样交叠0，轮底差最大0.031442cm、铰点差0.001148cm。测试误把自营货预期到第一位，已按现装后部优先规则更正到末位并额外核BayVisible，仅补1651帧装入段；卸出成功证据不重复。原四货位路径仍复用MAIN455。

检查工具问题如实留证：首轮旋转包围盒空角/门接触数量/高空瞬转假设不当；随后实际顶点和逐度转向通过。外港清单是显示LOD包络，原生碰撞仍是完整LOD0，3处记录误差仅重跑显示口径核对，前后105件原生碰撞边界逐数相同。一次C++局部变量遮蔽编译失败已修。不更改失败记录、不放松碰撞条件。

机器人接触位作为待接入提案收下，A/B站位Y+6.8cm、原动作复用；未称接触作业/中断/货物避让实测通过。下一工程为该接触位、驾驶屏接入和安全换船，随后完整Shipping/GPU，不重跑旧UI/经济流程。

给Claude的完整提示词已先在聊天给出，落盘Vessel457/claude-prompt.txt与ART-SHIP-C03-cockpit-surfaces-main457.json：主要三块2:1驾驶屏安装面及必要支架，固定原相机/座椅，不重画UI或改轮廓；备用两制冷柜设备屏挂点，避开机器人接触空间。≤600新增面/0贴图/2图/2次尝试，一次局部完整交付，无需再改滑架或重包。N374-01留实际UI11。

回执Vessel457/review.json，2张CPU数据图非游戏实拍。全部宿主恢复、零窗口/端点、无GPU/输入、未访问个人档；Unity/冻结包/生产保持。清理{int(cleanup['bytes'])}字节同SHA重复构建备份，唯一回退/源/证据保留。桌面/编辑器仍MAIN448，雪鸮尚未成为可选可玩船。

'''
for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
 text=p.read_text('utf-8-sig');start='## MAIN457 · 雪鸮港口停泊基准与净空';end='## MAIN456 · 雪鸮机器人停放与船型路径'
 section=text[text.index(start):text.index(end)]
 assert section.count('\n## ')==0,'Concurrent entry: merge explicitly'
 replace_section(p,start,end,block)
replace_section(LAB/'Docs/美术资源与优化清单.md','MAIN456当前作者任务：','MAIN449当前作者任务：','''MAIN457当前作者任务：滑架r1已原生装卸通过，E456-01/02关闭，不重做。按ART-SHIP-C03-cockpit-surfaces-main457.json做三驾驶屏2:1安装面及必要支架（固定原相机/座椅/轮廓、复用现装Slate）；备用两制冷柜设备屏挂点，避开已提议机器人接触位。≤600新增面/0贴图/2图/2次尝试。旧“当前”条目为历史。

''')
insert_before(LAB/'Docs/总体策划.md','**MAIN456当前状态','''**MAIN457当前状态（2026-11-11）**：C03三机库/五港坪的隔离原生停泊净空通过，滑架开槽返修与8支承实际8U装卸联动通过；原机器人通行证据复用。尚需驾驶屏、机器人接触动作、安全换船、完整Shipping/GPU，桌面/编辑器448。作者下一阶段仅驾驶仪表物理安装面和必要支架，备用制冷柜屏挂点，不改现装UI。

''',identity='**MAIN457当前状态')
write(E/'test-plan-final.json',create([p.relative_to(LAB).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN457',test_only=True,impacts=('navigation',),scope_review='Isolated berth/carriage linkage engineering. Accepted unchanged collision and unload checks reused; current task not a playable-ship publication. Full Shipping/GPU remains pending.'))
print(dict(receipt=str(receipt),accepted='berth/carriage/cargo native only',desktop=448,cleanupMiB=round(cleanup['bytes']/1048576,2)))
