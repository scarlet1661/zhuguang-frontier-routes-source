"""Read-only P7 acceptance and a bounded, source-locked next author stage."""
import sys, json, hashlib, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
R = L.parent
A = R/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P = A/'candidate-p7-exterior-material'
E = L/'Automation/Evidence/Vessel471'
sys.path.insert(0, str(L/'Tools'))
from Session370.capture import read, write, sha
from Workflow.shared_markdown import insert_before

expected = 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'
assert sha(P/'SHA256SUMS.txt') == expected
checked = {}
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    digest, name = line.split(None, 1)
    name = name.lstrip('*')
    path = (P/name).resolve()
    assert path.is_relative_to(P.resolve()) and path.is_file(), name
    assert sha(path) == digest, name
    checked[name] = digest
actual = {f.relative_to(P).as_posix() for f in P.rglob('*') if f.is_file()}
assert actual == set(checked)|{'SHA256SUMS.txt'}, actual ^ set(checked)
s = importlib.util.spec_from_file_location('p7_fbx', P/'source/k6_fbxio.py')
f = importlib.util.module_from_spec(s); s.loader.exec_module(f)
rows = []
for item in read(P/'data/rollback.json')['targetedReplacement']:
    old, new = R/item['oldFbx'], P/item['newFbx']
    assert sha(old) == item['oldFbxSha256'] and sha(new) == item['newFbxSha256']
    assert sha(L/item['nativeTarget']) == item['nativeSha256Before']
    a, b = f.read(old), f.read(new)
    na, nb = dict(f.walk(a['top'])), dict(f.walk(b['top']))
    assert na.keys() == nb.keys() and a['version'] == b['version'] and a['footId'] == b['footId']
    changes = []
    for path in na:
        x, y = na[path], nb[path]
        assert x.name == y.name and x.sentinel == y.sentinel
        if x.props != y.props:
            assert path.endswith(('/LayerElementUV[0]/UV[0]', '/LayerElementUV[0]/UVIndex[0]')), path
            uv = nb[path.rsplit('/',1)[0]]
            assert f.value(uv.one('Name').props[0]) == b'UVMap'
            changes.append(path)
    assert len(changes) == 2, changes
    rows.append(dict(mesh=item['mesh'],changes=changes,sourceSHA=sha(old),candidateSHA=sha(new)))
from PIL import Image
textures = {}
for path in (P/'textures').glob('*.png'):
    with Image.open(path) as im:
        assert im.size == (2048,2048) and im.mode in ('RGB','RGBA')
        im.load(); textures[path.name] = dict(size=list(im.size),mode=im.mode,sha256=sha(path))
assert len(textures) == 3
write(E/'cpu.json',dict(passed=True,package=str(P),manifestSHA=expected,files=len(actual),hashes=checked,
    rawFBX=rows,textures=textures,scope='Package identity and independent raw-node delta; author rendering and UV packing results referenced, not rerun.',
    unrealVerified=False,gpuVerified=False,installed=False))

specs = [('staging-p0','SM_C03_Deck'),('candidate-p5-window-liner','SM_C03_Interior'),
         ('staging-p0','SM_C03_Cooling_A'),('staging-p0','SM_C03_Cooling_B')]
sources = []
for folder, name in specs:
    manifest = read(A/folder/'manifest.json')['fbx'][name]
    file = A/folder/'fbx'/f'{name}.fbx'
    assert sha(file) == manifest['sha256']
    sources.append(dict(mesh=name,path=str(file),sha256=sha(file),triangles=manifest['triangles'],slots=manifest['slots']))
contract = dict(task='MAIN471',name='C03 first interior material stage',author='Claude',
    output=str(A/'candidate-p8-interior-material'),editableSource=str(A/'source-p8-interior-material'),sources=sources,
    goal='At ordinary walking and seated viewing distances distinguish deck, lining, cooling cabinet coating and metal edges, without changing silhouette.',
    paletteRoles={'deck':'medium-dark grey non-slip coating','lining':'warm low-reflectance grey','cooling':'light grey coating, dark base; localized metal at existing service edges'},
    allowed=['UVMap UV/UVIndex only','one shared atlas of BC, DirectX Normal, ORM','up to four private instances'],
    protected=['vertices','polygon order','normals','UV1','material slots and their order','collision','mechanisms','interaction markers','three instrument screen faces and their visible materials'],
    screenProtection='Identify protected screen faces before editing. Keep their current visual response; retain the region if it cannot be separated reliably. No fake controls, lettering or emissive strips.',
    limits=dict(maxTextureSize=2048,maxTextureSets=1,maxPrivateInstances=4,maxMipMemoryMiB=16,maxAttempts=2,maxCPUImages=4,renderThreads=4,cpuTargetPercent=20),
    images=['720p aisle looking toward cooling cabinet, before/after','720p seated front view, before/after'],
    backup='Same-package binding, replacement/rollback, visible-face coverage and protected-screen report. No separate sample package.',
    stop='Stop after two attempts or no visible improvement at normal distance. Do not extend with films, dense detail or blind rework.',
    reference=dict(path=str(R/'StarCitizen-Ship-Study/evidence/cutaway.png'),sha256=sha(R/'StarCitizen-Ship-Study/evidence/cutaway.png'),
        use='Observed existing Cutter research: calm major surfaces and denser working points; material roles distinguish floor and equipment. Original translation only; no commercial assets reused.'),
    sourcePolicy='All frozen packages read-only; P7 awaiting engineering, no third attempt or repack. Preserve saves and Unity. Cleanup only owned failed renders and regenerable work.',
    installed=False,unrealVerified=False,gpuVerified=False)
cp=L/'Docs/ArtContracts/ART-SHIP-C03-interior-material-main471.json'
write(cp,contract)
block='''## MAIN471 · P7外表材质验收与舱内材质派工（Codex，2026-11-11）

P7 candidate-p7-exterior-material（e8c6a4ea…，3d16fc10）已收到。独立逐文件清单与原始FBX节点复核通过：三件各仅UVMap的UV/UVIndex变化，其余节点、几何、法线、UV1、槽位和变换不变；三张2048贴图可解码，现装回退资产SHA符合。作者18项报告复用，不重复渲染或完整旧机构检查。CPU回执Vessel471/cpu.json；原生导入与实际光照待验，三个标记仍false，两次作者尝试已结束，无新增盲调或重包。

已先在聊天给出Claude完整提示词：主要阶段仅P0甲板、制冷柜A/B和P5内衬的首版舱内材质，UV0与一套≤2048 PBR、≤4私有MI、≤16MiB；几何/法线/UV1/槽序/三屏/机构/碰撞不动。地板、内衬和设备按用途分层，禁止假开口/假按钮/文字/发光条。只需两组720p正常视距前后图，最多两次尝试。备用同包绑定回退、覆盖与屏面保护表。完整源SHA与边界见ART-SHIP-C03-interior-material-main471.json。源和候选各用p8新目录，P7冻结不动。N374-01仍留实际UI11。

工程继续MAIN470自动常规段限速缺口，量子时长不变；已发布桌面与编辑器仍MAIN464 r3，不把隔离冷却候选或P7当已安装。个人档、Unity、作者源和冻结包保留。

'''
for path in (L/'Docs/ArtRequests.md', R/'Starship-Interior/docs/并行开发.md'):
    insert_before(path,'## MAIN470 · 备用冷却限速候选与雪鸮桌面发布',block,identity='## MAIN471 · P7外表材质验收与舱内材质派工')
path=L/'Docs/美术资源与优化清单.md'
raw=path.read_bytes(); marker=raw.decode('utf-8-sig').splitlines()[0]
# Keep its heading; insert before the existing current MAIN465 paragraph.
text=path.read_text('utf-8-sig')
at=next((line for line in text.splitlines() if line.startswith('MAIN465')),None)
if at:
    insert_before(path,at,'MAIN471：P7外表材质已交并通过独立CPU增量，原生/GPU待验，不重包。下一作者阶段为p8舱内材质：仅甲板、P5内衬、两制冷柜；三屏、几何、共享材质不动。源SHA、预算与停止条件以main471契约为准；备用同包绑定/回退/覆盖表。',identity='MAIN471：P7外表材质已交')
print(json.dumps(dict(cpuPassed=True,files=len(actual),contract=str(cp)),ensure_ascii=False))
