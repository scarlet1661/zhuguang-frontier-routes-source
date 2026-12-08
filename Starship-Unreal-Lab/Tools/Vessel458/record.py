"""Record measured service contact without claiming a completed campaign job."""
import hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel458';T=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,insert_before
from Workflow.plan import create
def ref(p):return dict(path=str(p),sha256=sha(p))
A=E/'native/20261111-151646-934182';B=E/'native/20261111-151806-671862'
a,b=read(A/'native.json'),read(B/'native.json');ia,ib=read(A/'input-hashes.json'),read(B/'input-hashes.json')
assert [x['name'] for x in a['checks'] if not x['passed']]==['cooling_a authorized probe begins smooth extension']
assert b['passed'] and a['writes']==b['writes']==0 and a['movingVertexContacts']==[]
assert [k for k in ia if ia[k]!=ib[k]]==['harness']
assert len(a['sites'])==2 and all(.1<x['panelGapCm']<.3 and x['localTipErrorCm']<.02 for x in a['sites'])
compiled=read(E/'compile-current.json');assert compiled['passed'] and compiled['productionSourceHashes']==sources()
old=b'        YieldToPlayer(Dt);\n        const bool Ready=!Yielding&&AdvanceToDriveConsole(Dt,false,WFDriveDamage::HasFieldJob(G.Session.Data()));'
new=b'        // The shared service mover owns yield/recovery; advance it once per tick.\n        const bool Ready=AdvanceToDriveConsole(Dt,false,WFDriveDamage::HasFieldJob(G.Session.Data()));'
p=T/'candidate/Private/WayfarerEngineerPawn.cpp';data=p.read_bytes().replace(b'\r\n',b'\n');assert data.count(new)==1
# Original copied file is CRLF. apply_patch kept that form; prove both exact-byte
# encodings, then record the one which matches the native run input.
prior=data.replace(new,old)
assert ib['candidate']['candidate/Private/WayfarerEngineerPawn.cpp'] in [hashlib.sha256(prior).hexdigest(),hashlib.sha256(prior.replace(b'\n',b'\r\n')).hexdigest()]
assert sha(T/'candidate/Public/WayfarerEngineerPawn.h')==ib['candidate']['candidate/Public/WayfarerEngineerPawn.h']
for k,v in compiled['inputs']['candidate'].items():assert sha(T/k)==v
safety=[]
for d in sorted((E/'native').iterdir()):
 assert read(d/'host-restored.json')['passed']
 for p in sorted(d.glob('*safety.json')):
  r=read(p);assert r['windows']==r['endpoints']==0;safety.append(dict(evidence=ref(p),exitCode=r['exitCode']))
cleanup=read(E/'cleanup.json')
current=read(E/'native-current.json');current.update(hostRestored=True,noBackgroundTests=True,finalCompile=ref(Path(compiled['folder'])/'input-hashes.json'),reuseProof='Only old drive caller changed after native work scenarios: shared mover owns yield once, exact reverse recovers native-input SHA. Shared service body and header unchanged.')
write(E/'native-current.json',current)
receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-service-contact-main458-review.json'
review=dict(task='MAIN458',status='Two cooling service contact placements accepted in isolated native scene; no campaign repair integration claim',
 fullNative=ref(A/'native.json'),recoveryNative=ref(B/'native.json'),finalCompile=ref(E/'compile-current.json'),
 accepted=[x['name'] for x in a['checks'] if x['passed']]+[x['name'] for x in b['checks'] if x['passed']],
 sites=a['sites'],input=ref(E/'sites.json'),framesFull=a['frames'],framesTargeted=b['frames'],movingVertexContacts=a['movingVertexContacts'],
 sourceChanges=['AdvanceAtService accepts ship-local feet/contact/yaw; no serialized visual progress',
  'Obstruction or player arrival retracts probe before movement; freeze rules remain respected',
  'Old drive wrapper retains original K01 pose and delegates to shared mover; old outer yield removed to avoid double ticking',
  'Precise work-stop .05cm; original home-stop .25cm inherited from MAIN456'],
 reuseProof=current['reuseProof'],
 scope='Installed21-bone mesh and existing action. Native route to both new poses, full extension, authorization wait, blocked contact, pause, player takeover, withdrawal, return and fold. Swept skinned vertices against nearby visible native cabin faces while stationed; not an arbitrary continuous triangle-volume proof.',
 authorTriangles='Author 364-frame full mesh sweep reused by identity; no new model/action required',
 limitations=['No actual cold-chain/drive work-order or repair result committed on C03 yet','No GPU appearance or ordinary client validation','Old drive caller compiled, complete campaign repair regression deferred to vessel integration'],
 repairedHarnessIssues=['TCHAR dynamic key passed to const-char helper failed compilation; switched to GetObjectField',
  'Recovery test assumed first blocked frame already Releasing and a fixed delay. Now waits for real withdrawal/reacquisition, then starts authorized extension; only this branch rerun'],
 authorTask='MAIN457 cockpit surfaces unchanged; source-p3-cockpit/work-p3 found but no frozen candidate yet. No new author rework requested.',
 authorContract=ref(LAB/'Docs/ArtContracts/ART-SHIP-C03-cockpit-surfaces-main457.json'),images=read(E/'figures/index.json'),
 safety=safety,cleanup=ref(E/'cleanup.json'),cleanupBytes=int(cleanup['bytes']),
 installed=False,gpuVerified=False,playableShip=False,desktop=448,editor=448,personalSaveAccessed=False,unityChanged=False,frozenPackagesChanged=False,productionSourceUnchanged=True,hostRestored=True,noBackgroundTests=True)
write(E/'review.json',review);write(receipt,review)
block=f'''## MAIN458 · 雪鸮机器人检修接触适配（Codex，2026-11-11，隔离原生通过）

MAIN457货梯/港口通过结果复用，不重验。Tools/Vessel458候选把红隼固定检修动作入口拆成按工位传入站位/接触点/朝向的AdvanceAtService；红隼原坐标不变。到岗未授权只观察；受阻、接手或换目标先收臂，再让位/返回，暂停和只读/保存失败冻结；既有调用方移除重复让行，统一入口每Tick只推进一次。到位容差0.05cm，归位沿MAIN456的0.25cm。不写维修进度、不授权材料或自行完成工单。

两制冷柜按作者r1站位Y226.8、Yaw90原生走到/对准，原21骨工作动作直接复用。两个探头到面板均0.199992cm，本地动作见证点最大差0.000020738cm；原生站位Z−29.92来自现装地面贴合偏置。不要把作者几何探头与工程见证点的不同X/Z当成穿插：它们是同一探头的不同取点，面法向间隙一致。

完整1653帧两工位流程：无授权不伸臂、障碍阻止作业、暂停冻结、接手先收臂不移动、返回原泊位收起通过，驻站动作中原生蒙皮移动顶点对附近舱内可见面穿越0、写盘0、存档数据不变。不是完整正式维修工单/任意三角体连续证明或GPU实拍；作者全网格扫掠按身份复用。

测试时序修正只补阻挡移除分支：原脚本把首帧Blocked误当已开始Releasing，并用固定一秒判断动作；改为等真实收臂/重新到位后授权，再检半伸臂暂停，定向通过，其余两工位已过路径不重跑。先前TCHAR/char取键编译错误留记录。最终只改旧推进调用方去掉重复Yield，精确反向该两行可恢复原生输入SHA；共享工位函数不变，编译通过，不重跑整个工单。

Claude任务保持MAIN457：三驾驶屏安装面/必要支架，备用两制冷柜检修屏挂点。发现source-p3-cockpit和work-p3，未见冻结候选，不当交齐、无需重复派工或新提示词。两柜现有动作无作者返修。

回执Vessel458/review.json；两张CPU数据图非游戏实拍。所有宿主恢复、无后台测试、零窗口/端点，不使用GPU/键鼠、未访问个人档；Unity/冻结包/正式源保持。清理{int(cleanup['bytes'])}字节同SHA重复构建备份，唯一回退/证据保留。桌面/编辑器仍448。下一工程推进安全换船/运行时船型选择与仪表接入，再做完整客户端验收；不继续打磨已经通过的接触动作。

'''
for p in [LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md']:
 s=p.read_text('utf-8-sig');start='## MAIN458 · 雪鸮机器人检修接触适配';end='## MAIN457 · 雪鸮港口停泊基准与净空'
 assert s[s.index(start):s.index(end)].count('\n## ')==0,'Concurrent entry; merge first'
 replace_section(p,start,end,block)
insert_before(LAB/'Docs/总体策划.md','**MAIN457当前状态','''**MAIN458当前状态（2026-11-11）**：C03两制冷柜机器人接触表现（到位/原伸臂动作/受阻/接手收臂/返回）隔离原生通过，不产生维修进度或写档。作者驾驶屏候选制作中；下一工程为安全换船及实际船型运行组合。正式桌面/编辑器448，C03未可玩。

''',identity='**MAIN458当前状态')
write(E/'test-plan-final.json',create([p.relative_to(LAB).as_posix() for p in T.rglob('*') if p.is_file()],task='MAIN458',test_only=True,impacts=('navigation',),scope_review='Native service presentation only; reuse prior route/cargo/port. Accepted complete work-contact branches reused, only failed recovery timing rerun. Final caller compile, no publication.'))
print(dict(receipt=str(receipt),contact='isolated-native-pass',desktop=448,cleanupMiB=round(cleanup['bytes']/1048576,2)))
