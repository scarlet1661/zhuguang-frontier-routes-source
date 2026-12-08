"""Read-only P8 delta, protected screen corners, and source-locked P9 brief."""
import sys,importlib.util,json
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];R=L.parent;ART=R/'Starship-Interior';A=ART/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P=A/'candidate-p8-interior-material';E=L/'Automation/Evidence/Vessel472';T=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'));sys.path.insert(0,str(L/'Tools/Workflow'))
from Session370.capture import read,write,sha
from Workflow.handoff import verify
from Workflow.shared_markdown import insert_before
digest='a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'
entries=verify(P,digest)
s=importlib.util.spec_from_file_location('fbx472',P/'source/k6_fbxio.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
import numpy as np
rows=[];protected=None
assembly=read(L/'Content/Vessels/C03/bindings.json')['scene']['meshes']
for i in read(P/'data/rollback.json')['perFile']:
    old,new=ART/i['oldFbx'],P/i['newFbx'];assert sha(old)==i['oldFbxSha256'] and sha(new)==i['newFbxSha256']
    a,b=f.read(old),f.read(new);na,nb=dict(f.walk(a['top'])),dict(f.walk(b['top']))
    assert list(na)==list(nb) and a['version']==b['version'] and a['footId']==b['footId']
    changes=[]
    for path in na:
        x,y=na[path],nb[path];assert x.name==y.name and x.sentinel==y.sentinel
        if x.props!=y.props:
            assert path.endswith(('/LayerElementUV[0]/UV[0]','/LayerElementUV[0]/UVIndex[0]'))
            assert f.value(nb[path.rsplit('/',1)[0]].one('Name').props[0])==b'UVMap';changes.append(path)
    assert len(changes)==2
    if i['mesh']=='SM_C03_Interior':
        def corners(doc):
            g=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
            u=g.find('LayerElementUV')[0];uv=f.value(u.one('UV').props[0]).reshape(-1,2)[f.value(u.one('UVIndex').props[0])]
            mat=f.value(g.one('LayerElementMaterial').one('Materials').props[0]);ix=f.value(g.one('PolygonVertexIndex').props[0])
            face=np.cumsum(np.r_[0,(ix[:-1]<0).astype(int)]);return uv,mat[face]==2,len(mat[mat==2])
        u,mask,faces=corners(a);v,other,_=corners(b)
        assert np.array_equal(mask,other) and faces==33 and mask.sum()==132 and np.array_equal(u[mask],v[mask])
        assert i['newBinding']['mat_0003']==i['oldBinding']['mat_0003']
        protected=dict(faces=33,corners=132,uv0Exact=True,sharedMaterial=i['newBinding']['mat_0003'])
    native=next(x['path'] for x in assembly if x['id']==i['mesh'])
    rel='Content/'+native.removeprefix('/Game/')+'.uasset';assert (L/rel).is_file()
    rows.append(dict(i,nativeTarget=rel,nativeSha256Before=sha(L/rel),changes=changes))
from PIL import Image
textures={}
for p in (P/'textures').glob('*.png'):
    with Image.open(p) as im:
        im.load();assert im.size==(2048,2048) and im.mode in ('RGB','RGBA');textures[p.name]=dict(sha256=sha(p),size=list(im.size))
assert len(textures)==3
write(E/'cpu.json',dict(passed=True,manifestSHA=digest,package=str(P),files=len(entries)+1,rawFBX=rows,protectedScreens=protected,textures=textures,
    scope='Only new raw FBX delta and protected screen corners independently checked. Reuse prior geometry/mechanism evidence. No author renders rerun.',installed=False,unrealVerified=False,gpuVerified=False))
write(E/'rollback-normalized.json',dict(targetedReplacement=rows))

# Author's next complete bounded stage. Source identities come from immutable P1.
manifest=read(A/'candidate-p1-mechanisms/manifest.json')['fbx'];sources=[]
for leg in ('Nose','MainLeft','MainRight'):
    for part in ('Outer','Inner','Pad'):
        n=f'SM_C03_Gear_{leg}_{part}';p=A/'candidate-p1-mechanisms/fbx'/f'{n}.fbx';r=manifest[n];assert sha(p)==r['sha256']
        sources.append(dict(mesh=n,path=str(p),sha256=sha(p),triangles=r['triangles'],slots=r['slots']))
contract=dict(task='MAIN472',name='C03 landing gear first material stage',author='Claude',sources=sources,
    output=str(A/'candidate-p9-gear-material'),editableSource=str(A/'source-p9-gear-material'),
    goal='At ordinary landed whole-ship distance distinguish painted structural struts, metallic sliding inner rods and dark contact pads; preserve the accepted shape.',
    allowed=['Only UVMap UV/UVIndex arrays','One <=1024 BC/DirectX Normal/ORM atlas','At most four private material instances'],
    protected=['geometry','normals','UV1','slot names/order','origins','transforms','kinematics','collision','doors','hull','frozen P7/P8'],
    limits=dict(maxTextureSize=1024,maxTextureSets=1,maxPrivateInstances=4,maxMipMemoryMiB=4,maxAttempts=2,maxCPUImages=4,renderThreads=4,cpuTargetPercent=20),
    paletteRoles=dict(outer='low-reflectance painted structure',inner='metal sliding shaft, restrained highlights',pad='dark working contact surface; localized wear only'),
    forbidden=['fake seams/buttons/text/emissive','whole-object bright scratches','enlarged mechanisms','new LOD or collision','long movies'],
    images=['720p landed whole-ship normal view before/after','720p one main gear medium view before/after, same lighting'],
    backup='In the same package: per-file material bindings, shared/private boundary, hidden-when-stowed regions, memory estimate and exact rollback source.',
    stop='Maximum two attempts. Stop without install recommendation if ordinary-distance improvement is absent. No third blind iteration; P7/P8 await engine evidence.',
    installed=False,unrealVerified=False,gpuVerified=False)
cp=L/'Docs/ArtContracts/ART-SHIP-C03-gear-material-main472.json';assert not cp.exists();write(cp,contract)
block='''## MAIN472 · P8舱内材质增量验收与起落架材质派工（Codex，2026-11-11）

P8 a940ab58…已交，独立清单和四件原始FBX复核通过，仅UV0两数组变化；内衬mat_0003的33面132角点UV逐值一致，保留共享MI_mat_0003，制冷柜同名槽才用私有MI。原生导入和实拍待验，两次作者尝试已用完，不重渲重包。回执Vessel472/cpu.json。

P7原生导入和重开通过；渲染顶点因UV接缝增加199（约3.5%），源几何不变。Shipping夹具首次在未初始化的回执对象序列化处崩溃，精确代码段符号已定位，修复后回执说明是全场景保护断言未通过，资源三件和各私有槽已成功加载。未产生有效实拍；用户游戏恢复时监测已终止进程，继续无GPU调查，不安装。旧失败证据完整保留。

已先给Claude提示词：仅P1三条腿Outer/Inner/Pad九件，UV0和一套≤1024 PBR、≤4私有MI，机构/轮廓/舱门/碰撞不动。整船与一处主起落架中景共两组720p前后图，最多两次尝试；无正常视距收益则停止。备用同包绑定、回退、隐蔽区和显存表。源SHA与边界见ART-SHIP-C03-gear-material-main472.json；另建p9源/候选目录，P7/P8冻结。

桌面/编辑器仍MAIN464 r3；冷却限速MAIN470仍隔离，自动常规段限速缺口未关闭。个人档、Unity、冻结源保留。N374-01留下一次实际UI11，不单独出包。

'''
for path in (L/'Docs/ArtRequests.md',ART/'docs/并行开发.md'):
    insert_before(path,'## MAIN471 · P7外表材质验收与舱内材质派工',block,identity='## MAIN472 · P8舱内材质增量验收与起落架材质派工')
print(json.dumps(dict(cpuPassed=True,files=len(entries)+1,protected=protected,contract=str(cp)),ensure_ascii=False))
