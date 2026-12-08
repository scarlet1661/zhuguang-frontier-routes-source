"""Record the tested P0 interior independently of the new mechanical candidate."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel453'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow')]
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import replace_section,insert_before
from handoff import record as receive
run=read(E/'native-current.json');N=Path(run['folder']);r=read(N/'native.json')
assert run['passed'] and r['passed'] and sources()==run['productionSourceHashes']
for phase in ('compile','walk'):
    safety=read(N/f'{phase}-safety.json');assert safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
restore=read(N/'host-restored.json');assert restore['passed']
scene=read(E/'scene.json');assert sha(E/'scene.json')==run['inputs']['scene']
run.update(hostRestored=True,noBackgroundTests=True);write(E/'native-current.json',run)
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0'
assert sha(P/'SHA256SUMS.txt')==scene['sourceSha256sums']
cleanup=read(E/'cleanup.json');assert cleanup['bytes']==524692884
nextPackage=P.parent/'candidate-p1-mechanisms'
nextReceipt=receive(nextPackage,sha(nextPackage/'SHA256SUMS.txt'))
nextRow=read(nextReceipt)
write(E/'discovered-mechanisms.json',dict(package=nextRow['package'],sha256sums=nextRow['manifest'],files=nextRow['total'],registry=str(nextReceipt),status='Inventory and hashes accepted only; native mechanical review remains next, not covered by P0 walking results'))
def ref(p):return dict(path=str(p),sha256=sha(p))
review=dict(task='MAIN453',packageSha256sums=scene['sourceSha256sums'],status='P0 isolated native collision and CharacterMovement walking accepted; not a playable vessel release',
    allowedNext='Review candidate-p1-mechanisms separately, bind repaired gear/lift and actual rover; then adapt robot navigation and safe ship switching.',
    native=ref(N/'native.json'),source=ref(N/'input-hashes.json'),collisionAdaptation=ref(E/'collision-adaptation.json'),
    scope=dict(meshes=16,boxes=len(scene['boxes']),convex=len(scene['convex']),linerTriangles=len(scene['liner']['triangles'])//3,
        movement='ACharacter with native CharacterMovement, controller-free internal inputs at 60 Hz; no teleport between route points',
        capsuleRadiusCm=32,capsuleHalfHeightCm=89,maxStepHeightCm=30,walkableAngleDeg=48,speedCmPerSec=200,
        ground='Synthetic flat landing ground at ship-local Z -260; not a real station berth',
        routes=[dict(route=w['route'],passed=w['passed'],seconds=w['frames']/60,finalFeet=w['finalFeet']) for w in r['walks']],
        closedInnerDoorBlocks=True,openedInnerDoorClears=True,shipMarkerTransformsOnce=True),
    actualFix='P0 collision-proposal hull slices include closed doors (source c3_check.py wall_boxes(set())). Engineering applies the same file keepOpen apertures before cooking contacts; author meshes and frozen files unchanged.',
    failuresRetained=[dict(folder='20261111-124505-646203',reason='JSON shared-string key needs explicit ToView conversion; compile failed, restored'),
        dict(folder='20261111-125045-371026',reason='Commandlet had no GameMode BeginPlay/frame-loop; no physical motion, invalid as walk evidence'),
        dict(folder='20261111-125213-380850',reason='Native boarding blocked by hull_wall_starboard_26; other routes walked, but teardown missing EndPlay crashed; not counted as final acceptance')],
    testLabelClarification='Native label says nonfinite but actually probes -1 (finite out-of-range) and unknown id. No claim of a tested NaN counterexample.',
    limits=['P0 geometry only; p1 mechanical increment separately inventoried',
        'No GPU, actual client input, rendered seat view or full voyage',
        'No player seated possession or safe vessel switch',
        'Robot home/service positions reached with matching capsule only; K01 robot navigation bounds and wheel-grounding still require vessel adaptation',
        'No real cargo-rover wheel or carried-payload sweep and no door safety interlocks',
        'No actual berth clearance, landing load or mass/centre-of-gravity verification'],
    images=read(E/'figures.json'),discoveredMechanicalCandidate=read(E/'discovered-mechanisms.json'),
    installed=False,gpuVerified=False,playableShip=False,authorValidationFlagsUnchanged=True,productionSourceUnchanged=True,
    desktop=448,editor=448,personalSaveAccessed=False,unityChanged=False,noWindowsOrInput=True,noBackgroundTests=True,
    cleanup=dict(bytes=cleanup['bytes'],retainedRollback='Manufacturing446/native/20261111-095130-368053/host-rollback',uniqueEvidencePreserved=True))
write(E/'review.json',review)
receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-interior-main453-review.json';write(receipt,review)
registry=LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--staging-p0.json';row=read(registry)
row.update(interiorReceipt=str(receipt),interiorReceiptSha=sha(receipt));write(registry,row)
block=f'''## MAIN453 · 雪鸮舱内碰撞与真实行走验证（Codex，2026-11-11，隔离原生已验）

上轮16分件导入、双UV和材质证据复用，不重验。Tools/Vessel453建立原生船型场景：157静态盒、140按原分件顶点烹制的凸体、2358三角内衬、活动门梯和21挂点；真实七阶未用隐藏斜坡替代。ACharacter/CharacterMovement按现装r32/半高89、跨阶30cm/坡度48°、200cm/s内部输入行走，无点间传送。13路通过：登船、上驾驶甲板、备件/机器人停放点、两制冷柜、两推进工位、左舷通道、四货位检修面。内门关闭阻挡、打开通行，船体位姿只应用一次。

实际修复：P0碰撞生成wall_boxes(set())把外门洞封住，登船在Y701.324/Z−201.758被hull_wall_starboard_26挡住。按同文件keepOpen声明裁分气闸与两货门的工程静态碰撞，保留活动门板关闭阻挡；网格/轮廓/冻结包未改。前次宿主未推进BeginPlay/帧计数导致不动、随后退出漏EndPlay导致崩溃，均留失败记录；最终原生exit0，零窗口/端点，所有宿主源和二进制恢复。证据Vessel453/review.json、native-current.json，回执ART-SHIP-C03-interior-main453-review.json。

范围仅独立物理场景与角色走通，不是机器人派工/轮胎贴地、实际搬运车、港口净空、安全换船或完整客户端体验。机器人导航仍有红隼坐标限制，下一步船型化；桌面/编辑器保持448，无新游戏实拍，两图明确为原生数据CPU诊断。未访问个人存档，Unity/作者源/冻结包保持。清理16份重复构建备份{cleanup['bytes']}字节，保留同SHA回退和唯一证据，无后台测试。

本轮结束前发现作者candidate-p1-mechanisms已形成完整清单：{nextRow['manifest']}，{nextRow['total']}文件，已按工作区逐项登记；仅完整性通过，19新FBX/新机构未混入本轮P0结果，接下来单独验新增部分。MAIN452任务不重复派工，作者新包保持只读。N374-01仍随实际UI11交付。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    replace_section(p,'## MAIN453 · 雪鸮舱内碰撞与真实行走验证','## MAIN452 · 雪鸮灰模接收与机构收口',block)
insert_before(LAB/'Docs/总体策划.md','**MAIN452当前状态','''**MAIN453当前状态（2026-11-11）**：雪鸮P0隔离原生角色已从地面经登船坡道、内门、七阶走到驾驶座及检修工位。工程碰撞按keepOpen修正门洞，作者网格不变；机器人导航/实际搬运车/换船与完整客户端仍待接入。机构增量已发现并登记完整性，下一步只验新增19FBX及收放/坡边，不重复P0通路和旧界面。桌面/编辑器448保持。

''',identity='**MAIN453当前状态')
print(dict(task='MAIN453',routes=len(r['walks']),receipt=str(receipt),newPackage=nextRow['manifest'],newFiles=nextRow['total'],cleanupBytes=cleanup['bytes']))
