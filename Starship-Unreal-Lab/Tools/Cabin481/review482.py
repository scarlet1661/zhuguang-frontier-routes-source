"""Read-only P12/P7-r1 receipt and a source-locked next author stage."""
from pathlib import Path
import sys,json,math
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];A=L.parent/'Starship-Interior';P=A/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1';E=L/'Automation/Evidence/Cabin482'
sys.path.insert(0,str(L/'Tools'))
sys.path.insert(0,str(L/'Tools/Workflow'))
from Session370.capture import read,write,sha
from Workflow.handoff import verify
from Workflow import shared_markdown as md
packages={
 'candidate-p12-cabin-fixtures':'98e7843fb4950ac24c7a97fd504b79040d5458410426331ce9c944d257c9a86f',
 'candidate-p7-exterior-material-r1':'0d70de1fe62391683968e54674f89f7dfafb25622be7d22c92f31fa6a45f776a'}
receipts={}
for name,digest in packages.items():
    rows=verify(P/name,digest)
    receipts[name]=dict(sha256sums=digest,files=len(rows)+1,checks='Author checks reused after manifest identity; no duplicate renderer run.')
inst=read(P/'candidate-p12-cabin-fixtures/data/instances.json')
assert len(inst['instances'])==9
import numpy as np
transforms=[]
for row in inst['instances']:
    M=np.array(row['rotationMatrixColumnsXYZ']).T
    assert np.max(np.abs(M.T@M-np.eye(3)))<2e-6 and abs(np.linalg.det(M)-1)<2e-6
    q=np.array(row['quaternionXYZW']);assert abs(np.linalg.norm(q)-1)<2e-6
    x,y,z,w=q
    Q=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    assert np.max(np.abs(Q-M))<3e-6,row['id']
    world=np.array(row['locationUECm']);light=np.array(row['p11Light']['positionUECm'])
    assert np.linalg.norm(M.T@(light-world)-row['relativeToP11Light']['lightInFixtureLocalCm'])<.002
    transforms.append(dict(id=row['id'],matrixQuaternionConsistent=True,relativeLightErrorCm=float(np.linalg.norm(M.T@(light-world)-row['relativeToP11Light']['lightInFixtureLocalCm']))))
for n,h in inst['geometrySources'].items():assert sha(P/n)==h
diff=read(P/'candidate-p7-exterior-material-r1/data/diff.json')
from PIL import Image
before=P/'candidate-p7-exterior-material/textures';after=P/'candidate-p7-exterior-material-r1/textures'
textureChanges={}
for suffix in ('BC','ORM'):
    name=f'T_C03_Exterior_{suffix}.png'
    with Image.open(before/name) as im:a=np.array(im)
    with Image.open(after/name) as im:b=np.array(im)
    assert a.shape==b.shape and a.shape[:2]==(2048,2048)
    if suffix=='ORM':assert np.array_equal(a[:,:,0],b[:,:,0]),'AO changed'
    textureChanges[name]=dict(changedTexels=int(np.any(a!=b,axis=2).sum()),sha256=sha(after/name))
write(E/'package-review.json',dict(task='MAIN482',packages=receipts,transforms=transforms,textureChanges=textureChanges,
    decision='9 fixture transforms and two texture deltas accepted for isolated native import. Airlock stays at P11 position; author may add <=1 cm thin variant in new directory.',
    installed=False,unrealVerified=False,gpuVerified=False))
manifest=read(P/'staging-p0/manifest.json');sources=[]
for name in ('SM_C03_AirlockStair','SM_C03_AirlockStair_Lower'):
    row=manifest['fbx'][name];p=P/'staging-p0'/row['file'];assert sha(p)==row['sha256']
    sources.append(dict(mesh=name,path=str(p),sha256=sha(p),slots=row['slots']))
contract=dict(task='MAIN482',smallFix=dict(package='candidate-p12-cabin-fixtures',newDirectory='candidate-p12-airlock-thin',
    lightPosition=[160,352,279.18],lightDirection=[0,0,-1],envelopeCm=[16,10,1],geometry='Reuse Panel silhouette and slots, one extra mesh permitted, <=200 triangles; no texture/collision/LOD.',
    deliver=['editable source/FBX','surface transform','light ahead of lens clearance and unobstructed beam','one low cost view'],maxAttempts=1),
    main=dict(sources=sources,output='candidate-p13-boarding-material',editable='source-p13-boarding-material',
    goal='First readable surface hierarchy on the normal boarding view, matching P7/P8 palette; not a claim that existing geometry is defective.',
    allowed=['UVMap UV and UVIndex only','one <=1024 BC/ORM atlas','<=3 private MI'],
    protected=['all geometry/normals/UV1/slot names/order','38 degree ramp and mechanisms','collision','frozen sources'],
    forbid=['fake stair treads','text','emissive strips','new normal texture','widespread bright wear'],
    renderBudget='one normal boarding view before/after, at most two attempts, no long clips',
    stop='No visible benefit at normal boarding distance after two attempts: stop and report, no installation recommendation'),
    backup='Same package: deployed/stowed visible regions, moving seam material boundaries, exact binding/rollback and memory estimate.',
    cleanup='Remove only reproducible duplicate trial renders and temporary exports; keep sources, frozen packages, unique proof and all saves/Unity.',
    installed=False,unrealVerified=False,gpuVerified=False)
cp=L/'Docs/ArtContracts/ART-SHIP-C03-boarding-material-main482.json';assert not cp.exists();write(cp,contract)
block='''## MAIN482 · P12灯具与P7掉漆增量验收（Codex，2026-11-12）

P12 98e7843f与P7-r1 0d70de1f已收到，工作区SHA/文件集合、9实例矩阵与四元数及相对光源换算已独立核对，BC/ORM改动和AO不变已核对。作者旧几何/出图检查按身份复用；只允许隔离原生导入与实拍，未正式安装。气闸不移动P11光源，另做≤1cm薄灯补齐。P7/P8/P11/P12及r1冻结不改。桌面/编辑器仍MAIN480。

MAIN481续验：七盏通道/检修灯局部强度×4后720p通道和地板可辨，驾驶台/曝光不变；1080p正在必要补拍。原始较暗画面保留，尚不将抓图成功当普通版验收。既有根跟随、换船释放、应急色恢复和无写盘原生结果复用。

给Claude（提示词已先发聊天）：先另目录补airlock_wash薄灯16×10×≤1cm、≤200三角、原灯位/方向/两槽不变，一次尝试。主项仅staging-p0两件AirlockStair/Lower的UV0与≤1024 BC/ORM首版材质、≤3私有MI；保留38°坡道和全部几何机构碰撞，沿P7/P8色板，不做假踏步/文字/发光条。正常登船视距一组前后图，最多两次，无收益停止。备用同包展开/收起可见面与活动接缝材质边界、绑定回退显存表。源SHA/完整范围见ART-SHIP-C03-boarding-material-main482.json。清重复试渲与临时导出，保留唯一证据/源/冻结包/Unity/存档。

'''
for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):
    md.insert_before(p,'## MAIN481 · 雪鸮舱内照明与P8隔离验收',block,identity='## MAIN482 · P12灯具与P7掉漆增量验收')
print(json.dumps(dict(packages=receipts,transforms=len(transforms),textures=textureChanges,contract=str(cp)),ensure_ascii=False))
