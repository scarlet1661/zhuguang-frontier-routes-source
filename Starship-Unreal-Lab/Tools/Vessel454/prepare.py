"""New mechanism parts only; reuse P0 import and MAIN453 interior evidence."""
import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];ROOT=LAB.parent;HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Vessel454'
P=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p1-mechanisms'
sys.path[:0]=[str(LAB/'Tools'),str(P/'source')]
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
from Workflow.plan import create
import fbx_raw
registry=read(LAB/'Automation/ArtHandoffs/ART-SHIP-C03-playable-v1--candidate-p1-mechanisms.json')
assert registry['manifest']==sha(P/'SHA256SUMS.txt')=='eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f'
manifest=read(P/'manifest.json');assert sha(ROOT/manifest['contract']['path'])==manifest['contract']['sha256']
parts={}
for name,item in manifest['fbx'].items():
    assert sha(P/item['fbx'])==item['sha256']
    mesh=fbx_raw.model_mesh(P/item['fbx'],name);v=[(x,-y,z) for x,y,z in mesh['vertices']]
    assert all(math.isfinite(a) for p in v for a in p)
    bound=[[min(p[j] for p in v) for j in range(3)],[max(p[j] for p in v) for j in range(3)]]
    error=max(abs(bound[k][j]-item['boundsUECm'][key][j]) for k,key in enumerate(('min','max')) for j in range(3))
    assert error<.02 and sum(len(f)-2 for f in mesh['polygons'])==item['triangles']
    assert mesh['materials']==item['slots'] and len(mesh['uvs'])==2
    parts[name]=dict(vertices=v,bounds=bound,triangles=item['triangles'],slots=item['slots'],boundsErrorCm=error)
write(E/'cpu.json',dict(identityVerified=True,packageSha256sums=registry['manifest'],parts=parts,
    authorsChecksReused=48,authorChecksRerun=False,oldInteriorEvidence='Vessel453/review.json',installed=False,gpuVerified=False))
for filename in ('native_assets.py','import_assets.py','check_import.py'):
    s=(LAB/'Tools/Vessel452'/filename).read_text('utf-8-sig').replace('Vessel452','Vessel454').replace('WF452','WF454').replace('Inspection452/C03P0','Inspection454/C03P1').replace('staging-p0','candidate-p1-mechanisms').replace('16 raw inspection assets','19 new inspection assets').replace('16 inspection meshes','19 new inspection meshes').replace("item['file']","item['fbx']")
    # This manifest lists slots per FBX, not a redundant top-level slot list.
    s=s.replace("manifest['slots']","sorted({s for item in manifest['fbx'].values() for s in item['slots']})")
    (HERE/filename).write_bytes(s.encode('utf8'))
write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN454',test_only=True,
    scope_review='P1 mechanical increment: 19 new native assets, parent transform and swept contacts, ramp transition and real rover envelope. Reuse unchanged P0 walking, cargo transactions and all UI. No production or save mutation.'))
block='''## MAIN454 · 雪鸮起落架与货梯机构增量（Codex，2026-11-11，进行中）

上轮MAIN453真实角色通路和工程门洞碰撞已通过，属于实际进展，本轮复用。candidate-p1-mechanisms eaf6cb6b…41文件已登记；只审新增19FBX、三级父子机构与三块坡边，原16件未变部分不重新导入。Tools/Vessel454复用既有隔离资产宿主和NullRHI入口，不写正式Content、桌面或存档。以原生节点父子变换、实际接触和现装搬运车尺寸判断，作者48项只按范围引用。

本轮先把新机构按正确父子关系接进场景，再核收纳和坡边；不增加武器、PBR或新造船页面。机器人派工与安全换船另接，不能把局部机构通过当可玩雪鸮。作者候选只读；没有新增制作决定，不重复派工。结束回填新增证据和实际问题。

'''
for p in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN453 · 雪鸮舱内碰撞与真实行走验证',block,identity='## MAIN454 · 雪鸮起落架与货梯机构增量')
print(dict(newParts=len(parts),sourceTriangles=sum(x['triangles'] for x in parts.values()),scope='CPU metadata and new native import preparation'))
