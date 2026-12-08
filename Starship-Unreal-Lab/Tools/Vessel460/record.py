"""Close the native cockpit/windshield review without claiming a playable release."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel460'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,crlf
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
C=read(E/'native-current.json');N=Path(C['folder']);R=read(N/'native.json')
assert C['passed'] and R['passed'] and read(N/'host-restored.json')['passed'] and C['productionSourceHashes']==sources()
for name,digest in C['inputs']['candidate'].items():assert sha(T/name)==digest
imports={}
for name in ('cockpit-native','windshield-native'):
    d=E/name;assert read(d/'assets.json')['passed'] and read(d/'geometry-review.json')['passed']
    imports[name]=dict(assets=ref(d/'assets.json'),geometry=ref(d/'geometry-review.json'))
safety=[]
for folder in (N,E/'cockpit-native',E/'windshield-native'):
    for p in folder.glob('*-safety.json'):
        r=read(p);assert r['exitCode']==0 and r['windows']==r['endpoints']==0;safety.append(ref(p))
author=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p4-windshield'
assert sha(author/'SHA256SUMS.txt')==read(E/'windshield-registration.json')['sha256']
cov=read(author/'reports/glass-ray-coverage.json')['perHeadYaw']
for row in R['rays']:
    a=cov[f"{row['headYaw']:g}"]
    assert a['raysMeetingGlass']==row['meetingGlass'] and a['after']['clear']==row['clear'] and a['before']['clear']==row['beforeClear']
cleanup=read(E/'cleanup.json')
review=dict(task='MAIN460',status='isolated native cockpit projection and windshield accepted; complete client rendering pending',
    authorPackage=ref(author/'SHA256SUMS.txt'),authorBlockingRepairs=[],imports=imports,native=ref(N/'native.json'),inputHashes=ref(N/'input-hashes.json'),
    nativeRayCountsMatchAuthor=True,rays=[{k:v for k,v in row.items() if k!='mask'} for row in R['rays']],mounts=R['mounts'],
    changes=['Mount existing three 1024x512 Slate instruments on C03 surfaces; single shared projection/update path',
        'Cargo screen and text manifest use actual four 8U slots. K01 original five bays/unlock rules retained',
        'Native scene uses p4 Hull/Interior; other assets, mechanisms and collision geometry reused from MAIN457'],
    nativeChecks=[x['name'] for x in R['checks']],
    fixture='Accepted MAIN459 C03 state, synthetic flight telemetry and uncommitted 8U manifest stimulus through existing cargo queue. Not a new economic transaction or full flight playthrough.',
    writes=R['writes'],images=read(E/'figures/index.json'),safety=safety,cleanup=ref(E/'cleanup.json'),cleanupBytes=int(cleanup['bytes']),
    authorDecisions={'forwardLiner':'Separate MAIN460 bounded visible inner-trim work X925..984; no change to frozen p4',
       'fixedTreads':'Do not install: original stowage fails. Only articulated feasibility authorized, no collision change',
       'aperture':'Native double-sided 240x135 per view exactly reproduces author coverage; original glass and normal structural obstruction retained'},
    remaining=['Full client C03 actor/player boarding and ship-specific interaction wiring',
       'GPU fonts, primary screen lower margin, glass and smooth-lit opening seams',
       'New liner if visibly required; stair solution only after feasible articulation'],
    installed=False,gpuVerified=False,playableShip=False,desktop=448,editor=448,
    personalSaveAccessed=False,authorFlagsUnchanged=True,hostRestored=True,noBackgroundTests=True)
write(E/'review.json',review);write(L/'Docs/ArtContracts/ART-SHIP-C03-cockpit-main460-review.json',review)
C.update(hostRestored=True,noBackgroundTests=True);write(E/'native-current.json',C)
block='''## MAIN460 · 雪鸮驾驶仪表与风挡（Codex，2026-11-11，隔离原生通过）

复用MAIN459换船事务和MAIN455–458机构/路径/机器人/港口，不重跑。Tools/Vessel460将已验候选组合，三块现有Slate仪表按p3-r1的安装面接入，沿现有10Hz飞行读数与按变化刷新；货运屏和清单从固定五格改为真实船型货位，雪鸮四个8U，红隼五格及原升级条件不变。当前仍隔离候选，未接完整客户端的选船/实际登船；C03 Playable保持false。

单件p3-r1内饰原生导入/重开通过，随后收到MAIN459风挡p4（63935691…23文件）；同轮只新增导入Hull/Interior两件，材质槽、两UV、法线和绕序通过，位置最大差0.000152588cm、法线0.365721°。冻结包与作者标记不改。旧p3导入用作风挡前原生基线，没有重复出图或重验旧机构。

原生LOD0双面射线每朝向240×135，与作者逐数一致：正视玻璃14262条、通透14158（99.27%）；左右各14793条、通透12870（87.00%）；原件通透0。保留仪表/窗框遮挡，不靠背面剔除。三块屏各9点未被船体挡住，原生位置/法向/上向及随船变换通过；正视主屏下沿仅0.250745cm，GPU字体、实际视口余量及开口边缘光照仍待验。

实际CabinPresentation组件验证目的地更新、10Hz航速节拍、暂停/保存失败隐藏动态读数、四货位装卸/受阻/最后归位。输入为MAIN459有效独立档，加不提交的8U显示清单与飞行遥测；这是表现验证，不宣称新跑了实际贸易航次。写盘0，游戏状态前后不变，红隼五格回归通过。渲染Widget的像素与键鼠未验；零GPU/窗口/端点，全部宿主已恢复。个人档未访问，Unity/冻结包/生产源保持，桌面和编辑器仍448。

暂无作者阻断返修。Claude下一阶段提示词已先在聊天给出并写入window-liner-main460契约：主要X925–984可见内侧收边（只Interior，≤400新增面、0贴图、2图/2次尝试；不可见则不制）；备用12级活动踏板机构可行性，仅尺寸/驱动/收纳，不建正式网格、不改碰撞。固定踏步不能放入原包络，当前不装。N374-01留实际UI11。

回执Vessel460/review.json与ART-SHIP-C03-cockpit-main460-review.json。两张CPU原生数据说明图非实拍；清理同SHA重复构建备份，唯一回退与本轮资源/证据保留。下一工程为完整客户端船型组件/登船交互组合，再做同版画面验证，不继续重复已通过的货梯和换船事务。

'''
docs=(L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md')
for p in docs:replace_section(p,'## MAIN460 · 雪鸮驾驶仪表与四货位显示','## MAIN459 · 雪鸮停靠换船',block)
write(E/'document-check.json',dict(passed=all(p.read_bytes()==crlf(p.read_bytes()) for p in docs),files=[ref(p) for p in docs]))
write(E/'test-plan-final.json',create([p.relative_to(L).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN460',test_only=True,
    scope_review='Bounded native mesh import, aperture rays and shared cabin instrument projection accepted. No repeat of untouched fleet/core/robot/port checks; no full client or GPU claim.'))
print('MAIN460 review recorded; production remains MAIN448')
