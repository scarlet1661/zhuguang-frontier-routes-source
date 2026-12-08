"""Register new frozen cockpit identity and an independent projection bound."""
import hashlib,math,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel459'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1'
expected='c40711ef0df19c67edfa9fc0626b7393fe8164d7bd5fce1bca69ffa61195a1ed'
assert sha(P/'SHA256SUMS.txt')==expected
entries=[]
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    digest,name=line.split(None,1);name=name.lstrip('*');p=(P/name).resolve()
    assert p.is_relative_to(P.resolve()) and p.is_file() and sha(p)==digest,name
    entries.append(dict(path=str(p),sha256=digest))
assert len(list(P.rglob('*')))>len(entries) # directories are not package files
assert len([p for p in P.rglob('*') if p.is_file()])==len(entries)+1==21
refs=read(P/'data/reuse.json')['reusedByPath']
for x in refs:assert sha(ROOT/x['path'])==x['sha256'],x['path']
s=read(P/'data/surface-bindings.json')['cockpit']['instrument0']
cx,cy,cz=s['centerCm'];w,h=s['validSizeCm'];camera=(842,0,220)
depth=cx-s['frontOffsetCm']-camera[0];vertical=math.tan(math.radians(76/2))*9/16
margin=cz-h/2-(camera[2]-depth*vertical)
assert margin>0 and w/2<depth*math.tan(math.radians(38))
write(E/'cockpit-registration.json',dict(package=str(P),sha256=expected,files=21,reusedFiles=len(refs),hashesPassed=True,
    projection=dict(widgetPlaneX=cx-s['frontOffsetCm'],verticalMarginCm=margin,bottomMarginPx720=margin/(2*depth*vertical)*720,bottomMarginPx1080=margin/(2*depth*vertical)*1080),
    decision='Accept X928 as isolated engineering candidate; only about 2.4/3.5px bottom margin. Native widgets/fonts and viewport variations pending, not gameplay approval.',
    installed=False,unrealVerified=False,gpuVerified=False))
prompt='''先读最新 ArtRequests 和 MAIN457 契约。candidate-p3-cockpit-r1 保持冻结，主屏 X928 方案进入工程验收，不重复渲染。

主要任务：C03风挡开口。另建 source-p4-windshield/、candidate-p4-windshield/。以当前SM_C03_Glass实际窗格为边界，只修SM_C03_Hull玻璃下船壳和SM_C03_Interior对应内衬并补开口内壁。玻璃、窗柱、船体轮廓、座椅、相机、三块屏和其它机构不动，不靠关背面、隐藏整件或改双面材质消除遮挡。
交付改动FBX、源、复用SHA、局部差分与视线检查。固定相机(842,0,220)、水平FOV76、16:9，核正视及左右30.5°：玻璃内区不再被船壳或内衬封住；窗框和仪表正常遮挡单列。开口外几何、槽位、两套UV、原点保持；新增面≤800、0新贴图、无碰撞输出、最多两CPU图/两次尝试。需扩玻璃或轮廓时停止，给具体缺口。
备用：只读staging-p0两件AirlockStair及现行机构，核原收展包络能否容纳踢面≤20cm、踏面≥25cm的踏步，避门槛/门/地面。先交尺寸和干涉结论，不建网格、不改坡道碰撞；并入主包。
冻结包、个人存档、Unity保持；后台CPU按既有资源预算，无窗口，不做长片。N374-01继续留实际UI11交付。
'''
write(E/'claude-prompt.json',dict(task='MAIN459',text=prompt))
(E/'claude-prompt.txt').write_bytes(prompt.encode('utf8'))
contract=dict(task='MAIN459',scope='C03 real windshield aperture; no silhouette redesign',
    sourceCockpit=dict(path=str(P),sha256=expected),camera=dict(cm=list(camera),horizontalFov=76,aspect='16:9',headYaws=[0,-30.5,30.5]),
    sourceGlass=dict(path=str(ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/fbx/SM_C03_Glass.fbx'),sha256=sha(ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/fbx/SM_C03_Glass.fbx')),
    allowedFiles=['SM_C03_Hull.fbx','SM_C03_Interior.fbx'],allowedRegion='Only opaque faces directly behind existing glass pane footprints and needed window reveals; existing structural window borders retained.',
    preserve=['glass','mullions','outer silhouette','camera','seat','cockpit screens','all mechanisms','material names and ordering','two UV layers','origin','geometry outside aperture'],
    addedTriangleLimit=800,textureCount=0,collisionOutput=False,maxCpuImages=2,maxAttempts=2,
    minimumDeliverable=['changed FBX and editable source','exact reuse hashes','local geometry diff','glass-ray coverage and structural occlusion separately','paired CPU views'],
    stopWhen=['requirements met','two attempts exhausted','requires moving glass or silhouette'],
    backup=dict(scope='AirlockStair existing articulation tread feasibility only',maxRiserCm=20,minTreadCm=25,meshWork=False,collisionChanges=False),
    prompt=prompt,installed=False,unrealVerified=False,gpuVerified=False)
write(LAB/'Docs/ArtContracts/ART-SHIP-C03-windshield-main459.json',contract)
paragraph='''
Claude新增交付candidate-p3-cockpit-r1（c40711ef…21文件），20条SHA与43复用件核对通过。主屏X928按工程候选接收，实际Widget前移0.1cm后的视野下沿余量独立复算，仅约0.25cm（720约2.4px/1080约3.5px），原生字体/完整客户端仍待验，作者标记不改。共享日志作者记载用户已选X928，工程只批准当前隔离候选、不据此称已发布。

新Claude完整提示词已先在聊天给出，见Vessel459/claude-prompt.txt、ART-SHIP-C03-windshield-main459.json：主要阶段只切现有玻璃后方船壳/内衬真实开口并补内壁，不改轮廓/玻璃/窗柱/屏；≤800新增面、0贴图、2CPU图/2次尝试。备用仅登船梯踏步可行性尺寸/干涉，不建模或改碰撞。两者一包，旧包不动。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN458 · 雪鸮机器人检修接触适配',paragraph,identity='Claude新增交付candidate-p3-cockpit-r1（c40711ef…21文件）')
print(dict(files=21,reused=len(refs),widgetMarginCm=margin,authorContract='ART-SHIP-C03-windshield-main459.json'))
