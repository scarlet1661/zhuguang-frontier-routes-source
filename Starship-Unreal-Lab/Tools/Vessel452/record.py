"""Close the bounded import review; do not promote P0 to a playable ship."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;E=LAB/'Automation/Evidence/Vessel452';N=E/'native'
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import atomic_write,crlf,insert_before
assert read(N/'assets.json')['passed'] and read(N/'geometry-review.json')['passed']
assert sources()==read(LAB/'Automation/Evidence/Cargo451/native-current.json')['productionSourceHashes']
for phase in ('create','reload'):
    safety=read(N/f'{phase}-safety.json');assert safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
contract=LAB/'Docs/ArtContracts/ART-SHIP-C03-mechanisms-main452.json'
g=read(N/'geometry-review.json');cpu=read(E/'cpu.json');native=read(N/'reload.json')
def ref(p):return dict(path=str(p),sha256=sha(p))
r=dict(task='MAIN452',packageSha256sums=cpu['packageSha256sums'],authorCommit='8cb9f663',
    status='Frozen greybox integrity and all 16 native static-mesh imports accepted; mechanism/collision/playability acceptance remains open',
    allowedNext='MAIN452: swivelling landing pads and telescoping struts within existing wells; cargo lift ramp transitions. Backup: effective cutaway and seat ingress evidence.',
    blockingAuthorRepairs=[
        dict(id='C-GEAR',files=['data/mechanisms.json','fbx/SM_C03_Gear_Nose.fbx','fbx/SM_C03_Gear_MainLeft.fbx','fbx/SM_C03_Gear_MainRight.fbx'],
            measured='Retracted gear exceeds bay length by about 52 cm; main gear top about 5.665 cm above main deck; reported belly exposure 40–45 cm.',
            expected='Segmented swivel pads/telescoping struts fit existing well without altering deployed contact points, pad sizes, floor or silhouette; continuous sweep documented.'),
        dict(id='C-LIFT',files=['fbx/SM_C03_CargoLift_Platform.fbx','data/mechanisms.json'],measured='8 cm platform edge at deck and ground; current rover wheel radius 8.5 cm.',
            expected='Stowable transition at <=10 degrees, <=1 cm discontinuity, retain 220x200 cm clear platform and >=220 cm hatch. Actual rover sweep belongs to engineering.'),
        dict(id='E452-VIEW',files=['views/view-2-cutaway-access.png'],measured='Viewed directly: hull hides internal paths.',
            expected='One cutaway showing four bays, both aisles, entrance and cockpit stairs; new directory only.')],
    decisions=read(contract),cpu=ref(E/'cpu.json'),native=ref(N/'assets.json'),nativeGeometry=ref(N/'geometry-review.json'),
    importSettings=dict(scale=1,convertScene=True,convertSceneUnit=True,forceFrontXAxis=False,importMaterials=False,importTextures=False,
        importedNormalsAndTangents=True,autoCollision=False),
    nativeSummary=dict(parts=16,triangles=sum(x['triangles'] for x in native['meshes'].values()),materialSlotNames=5,
        positionMaxCm=g['maxPositionCm'],normalMaxDegrees=g['maxNormalDegrees'],uvChannels=2,
        windingCorrect=True,materialBindingsCorrect=True,reopened=True),
    warning='FBX has no smoothing-group metadata. Explicit normals were imported and checked against source; max error <0.366 degrees. No author re-export requested for this warning alone.',
    evidenceLimits=['Author 44 checks reused, not rerun or labelled independent engine tests',
        'Collision proposals not installed; no character/robot/rover swept tests yet',
        'closedBounds excludes some moving parts and is not whole-flight stowed proof',
        'No actual mechanism animation, GPU, Shipping or safe ship switching verification'],
    acceptedLayout=dict(flightDeckZCm=100,stairs=7,status='greybox layout only',boarding='38-degree continuous ramp collision for initial native walkthrough; no final steps/rails decision',
        cooling='two service workspaces accepted as layout proposals; engineering collision/navigation still pending'),
    installed=False,gpuVerified=False,playableShip=False,authorValidationFlagsUnchanged=True,productionSourceUnchanged=True,
    desktop=448,editor=448,personalSaveAccessed=False,unityChanged=False,ordinaryToken=True,noWindowsOrInput=True,noBackgroundTests=True,
    images=cpu['authorImagesInspected'],imagesAre='author CPU design renders, not Unreal screenshots',
    cleanup='No duplicate binaries or build copies made. Keep 16 imported inspection assets and unique native roundtrip evidence for next binding; MAIN451 already freed 524692884 bytes.')
write(E/'review.json',r);receipt=LAB/'Docs/ArtContracts/ART-SHIP-C03-greybox-main452-review.json';write(receipt,r)
registry=LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--staging-p0.json'
row=read(registry);assert row['manifest']==r['packageSha256sums']
row.update(status='engineering-receipt',scope=r['status'],nextMajor=r['allowedNext'],blocking=r['blockingAuthorRepairs'],receipt=str(receipt),receiptSha=sha(receipt),installed=False)
write(registry,row)
old='已知边界：closedBounds实际只检查船壳/玻璃/两货门/登船上段，并非全部机构收纳；三架局部收纳冲突保留。胶囊为平面搜索加局部净高，不能称UE真实走通。正式桌面/编辑器448保持，个人档不访问，Unity/作者冻结包不动。CPU证据Vessel452/cpu.json，原生/工程回执随后补全。'
new=f'''原生完成：复用Release382Assets隔离宿主，NullRHI导入16分件并在第二进程重开；9296三角、五个已安装材质槽按名称正确绑定，缩放/轴向正确，无自动简单碰撞。原生导出逐角点对照位置、双UV、法线和绕序，位置最大差{g['maxPositionCm']:.9f}cm、法线最大{g['maxNormalDegrees']:.6f}°，双UV按原生半精度一致。缺平滑组提示因显式法线实测正确不要求作者重包；不是GPU观感通过。两进程正常退出、窗口与端点0。

原生导入通过不等于整船通过。C-GEAR三架收纳、C-LIFT货梯8cm接驳和E452-VIEW无效剖视已明确另目录处理。Z+100驾驶甲板/7阶接受为灰模布局；登船先用38°连续斜面做后续原生通行，轮式机器人服务路线留主甲板。closedBounds只含部分静态壳/门，不是全部收起机构；胶囊报告是平面搜索与局部净高，不是UE走通。实际搬运车/机器人/门梯碰撞、泊位及安全换船仍未验。

证据Vessel452/review.json、native/geometry-review.json，正式回执ART-SHIP-C03-greybox-main452-review.json。16件隔离资产与唯一导出证据供后续绑定复用，未造重复编译/封包，无可删重复大文件；本轮此前MAIN451已清524692884字节。正式源码、桌面/编辑器448、个人档、Unity与作者冻结包保持；作者三个标记未改。全部任务已退出，无后台等待。'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_bytes();assert raw.count(crlf(old))==1
    newRaw=raw.replace(crlf(old),crlf(new)).replace(crlf('## MAIN452 · 雪鸮灰模接收与机构收口（Codex，2026-11-11，进行中）'),crlf('## MAIN452 · 雪鸮灰模接收与机构收口（Codex，2026-11-11，原生分件已验）'))
    atomic_write(p,newRaw,expected=raw)
insert_before(LAB/'Docs/总体策划.md','**MAIN451当前状态','''**MAIN452当前状态（2026-11-11）**：雪鸮P0已交42文件/9296三角，16分件完成隔离原生导入与双UV/法线/材质重开核对；不再等待灰模交付。下一作者阶段已批准原架舱内转平接地盘/伸缩支柱与货梯坡边，保留轮廓和甲板；实际门梯通行/搬运车扫掠及安全换船待此后工程绑定。尚无可玩雪鸮，桌面/编辑器仍448。MAIN450造船事务与MAIN451船型装卸已验结果复用。

''',identity='**MAIN452当前状态')
print(dict(task='MAIN452',parts=16,desktop=448,receipt=str(receipt)))
