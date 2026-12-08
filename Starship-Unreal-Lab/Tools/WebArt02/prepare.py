"""Self-contained material commission; reads assets, never starts an engine."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import shutil
import sys
import zipfile
import numpy as np
from PIL import Image, ImageDraw

LAB = Path(__file__).resolve().parents[2]
GAME = LAB.parent
ART = GAME / 'Starship-Interior/artifacts/gameplay-art'
ORIGINAL = ART / 'ART-GP-011-repair-kit-locker-v1/staging-p0'
DEST = ART / 'ART-WEB-02-maintenance-materials-v1/brief-v1'
EVIDENCE = LAB / 'Automation/Evidence/WebArt02'
OUT = GAME / '交付包/学校Claude-抢修区实体材质任务02.zip'
HERE = Path(__file__).resolve().parent

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(s, encoding='utf-8', newline='\n')
def js(p, value): write(p, json.dumps(value, ensure_ascii=False, indent=2)+'\n')

def main():
    DEST.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    sources=[]
    def copy(p, rel, role):
        q=DEST/rel; q.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(p,q)
        sources.append(dict(path=rel, sha256=sha(p), source=Path(p).relative_to(GAME).as_posix(), role=role))
    # These sources are owned project files, not commercial reference assets.
    parser=ART/'ART-FLIGHT-03-quantum-boundary-v1/source-p0/k6_fbxio.py'
    spec=importlib.util.spec_from_file_location('fbx_reader',parser)
    f=importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
    tree=ast.parse((ORIGINAL/'source/sp_build.py').read_text(encoding='utf-8-sig'))
    mats={}
    for c in ast.walk(tree):
        if isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='mat':
            name,rgb,rough,*metal=map(ast.literal_eval,c.args)
            mats[name]=dict(linearBaseColor=rgb,roughness=rough,metallic=(metal or [0])[0])
    native=json.loads((LAB/'Automation/Evidence/Inset333/build-geometry.json').read_bytes())
    native_kit=json.loads((LAB/'Automation/Evidence/Inset333/kit-local.json').read_bytes())
    mesh_rows=[]; identity=[]
    for source_name, target, slots in [
        ('SM_RepairKit','repair_kit',['M_Kit_Shell','M_Kit_Bumper','M_Bare_Metal','M_ID_Teal']),
        ('SM_KitLocker2','drawer_insert',['M_Locker_Coated','M_Locker_Dark','M_Slot_Pad'])]:
        src=ORIGINAL/'fbx'/(source_name+'.fbx')
        doc=f.read(src); objects=next(n for n in doc['top'] if n.name=='Objects')
        geom,=[n for n in objects.kids if n.name=='Geometry']
        v=f.value(geom.one('Vertices').props[0]).reshape(-1,3)
        ix=f.value(geom.one('PolygonVertexIndex').props[0])
        uvnode=geom.one('LayerElementUV'); uv=f.value(uvnode.one('UV').props[0]).reshape(-1,2)
        uvi=f.value(uvnode.one('UVIndex').props[0])
        nn=geom.one('LayerElementNormal'); normals=f.value(nn.one('Normals').props[0]).reshape(-1,3)
        ni=f.value(nn.one('NormalsIndex').props[0])
        materials=f.value(geom.one('LayerElementMaterial').one('Materials').props[0])
        polys=[]; start=0
        for i,x in enumerate(ix):
            if x<0:
                ids=[int(z if z>=0 else -z-1) for z in ix[start:i+1]]
                polys.append((ids,list(range(start,i+1)))); start=i+1
        keep=list(range(len(polys)))
        if target=='drawer_insert':
            # Inset333 strips the two low components of the freestanding source.
            parent=list(range(len(v)))
            def root(x):
                while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
                return x
            for ids,_ in polys:
                for a in ids[1:]: parent[root(a)]=root(ids[0])
            low={root(i) for i,p in enumerate(v) if p[2]<10}
            assert len(low)==2
            keep=[i for i,(ids,_) in enumerate(polys) if root(ids[0]) not in low]
        # Project's Blender-to-UE local mirror. UVs are unchanged, not regenerated.
        mirror=np.array([1,-1,1]); faces=[]
        for i in keep:
            ids, corners=polys[i]
            for k in range(1,len(ids)-1):
                order=[0,k+1,k]
                faces.append(dict(p=(v[[ids[j] for j in order]]*mirror).tolist(),
                    uv=uv[uvi[[corners[j] for j in order]]].tolist(),
                    n=(normals[ni[[corners[j] for j in order]]]*mirror).tolist(),material=slots[int(materials[i])]))
        points=np.array([t['p'] for t in faces]).reshape(-1,3)
        if target=='drawer_insert':
            expected=np.array(native['SM_KitDrawerInsert']).reshape(-1,3)
            transformed=np.column_stack([points[:,1],-points[:,0],points[:,2]])+[-929.5,229,13]
            actual=LAB/'Content/Inset333/SM_KitDrawerInsert.uasset'
            receipt=json.loads((LAB/'Automation/Evidence/Inset333/map-install.json').read_bytes())
            assert sha(actual)==receipt['assets'][actual.name]
            geometry_match=np.array([min(np.linalg.norm(expected-p,axis=1)) for p in transformed]).max()
        else:
            expected=np.array(native_kit).reshape(-1,3); transformed=points
            actual=LAB/'Content/Locker331/SM_RepairKit.uasset'
            geometry_match=np.array([min(np.linalg.norm(expected-p,axis=1)) for p in points]).max()
        # Two-way vertex set equality supports the preview source identity, not a new runtime acceptance.
        reverse=np.array([min(np.linalg.norm(transformed-p,axis=1)) for p in expected]).max()
        assert max(geometry_match,reverse)<.002, (target,geometry_match,reverse)
        assert len(faces)==len(expected)//3
        row=dict(id=target,units='cm',axes='+X handle/opening, +Y right, +Z up',
            sourceFBXSha256=sha(src),installedAsset=actual.relative_to(LAB).as_posix(),installedSha256=sha(actual),
            originalSlots=slots,uvConvention='Original UV0; 1 UV = 100 cm; wrap U/V; UV V increases upward',
            boundsCm=[points.min(0).tolist(),points.max(0).tolist()],triangles=faces)
        js(DEST/f'models/{target}.json',row)
        # Plain OBJ is for viewing only; texture candidates do not replace meshes.
        obj=['# CPU reference; cm; original UV0; not a replacement mesh']
        for face in faces:
            obj.extend('v '+' '.join(map(str,p)) for p in face['p'])
        for face in faces:
            obj.extend('vt '+' '.join(map(str,p)) for p in face['uv'])
        for face in faces:
            obj.extend('vn '+' '.join(map(str,p)) for p in face['n'])
        for i,face in enumerate(faces):
            obj += ['usemtl '+face['material'],'f '+' '.join(f'{j}/{j}/{j}' for j in range(i*3+1,i*3+4))]
        write(DEST/f'models/{target}.obj','\n'.join(obj)+'\n')
        mesh_rows.append({k:row[k] for k in ['id','installedAsset','installedSha256','originalSlots','uvConvention','boundsCm']})
        identity.append(dict(id=target,triangles=len(faces),maxVertexSetDifferenceCm=float(max(geometry_match,reverse)),
            sourceFBXSha256=sha(src),nativeReference='Inset333/build-geometry.json' if target=='drawer_insert' else 'Inset333/kit-local.json'))
        sources.append(dict(source=src.relative_to(GAME).as_posix(),sha256=sha(src),role='read-only mesh/UV extraction; original FBX not part of delivery'))
    js(DEST/'models/baseline-materials.json',mats)
    js(DEST/'models/geometry-identity.json',identity)
    js(DEST/'models/asset-binding.json',mesh_rows)

    specs=[
        ('KitShell',1024,'main','M_Kit_Shell','repair_kit','灰绿硬质聚合物箱壳',
         '完整的大面、注塑质感与克制的粗糙度层次；不是石材、金属锈、云噪声或满面裂纹。箱盖接缝已有几何，不再画假缝。'),
        ('KitRubber',512,'main','M_Kit_Bumper','repair_kit','黑灰橡胶护角及密封条',
         '偏哑的致密橡胶，区分壳体；不压成纯黑，不加亮银磨损。原槽同时含密封条，只做各向同性可平铺表面。'),
        ('KitMetal',512,'main','M_Bare_Metal','repair_kit','把手、锁扣和连接柱的金属',
         '细密缎面金属，原槽各面朝向不同，勿做必须方向一致的粗拉丝。通过金属响应和粗糙度区别护角，不靠画白边。'),
        ('CabinetCoat',1024,'backup','M_Locker_Coated','drawer_insert','嵌入柜的涂层托板、侧壁和挡边',
         '灰蓝粉末涂层；成片干净表面，克制的喷涂颗粒，柜框与橡胶导轨区分。不能把磨损烘焙到不存在的边缘。')]
    tasks=[]
    for name,size,priority,slot,mesh,meaning,direction in specs:
        tasks.append(dict(id=name,size=size,priority=priority,mesh=mesh,slot=slot,meaning=meaning,direction=direction,
            physicalTileCm=100,uvScale=1,files={c:f'textures/T_WA02_{name}_{c}.png' for c in ['BC','N','ORM']},
            baseline=mats[slot],newMaterial=f'MI_WA02_{name}',wrap=True))
    task=dict(id='WEB-ART-02',revision=1,scope='repair kit + installed embedded drawer insert material candidates',
        maxAttempts=2,unrealVerified=False,gpuVerified=False,installed=False,textures=tasks,
        maps=dict(BC='RGB8, sRGB, BC1 target',N='RGB8, linear, DirectX tangent normal; BC5 target, no green flip at import',
                  ORM='RGB8 linear, R=AO G=roughness B=metallic; Masks/BC1 target'),
        excludedSlots=['M_ID_Teal','M_Locker_Dark','M_Slot_Pad'],
        excluded=['geometry','UV','slots','cabinet location','animations','stock counters','other cabinets','lighting','exposure','collision','text','icons'],
        budget=dict(maxTextureFiles=12,estimatedFullMipCompressedMiB=6.667,estimateNotGPU=True),
        visibleAcceptance='At matching normal-view scale: shell/rubber/metal separate; insert reads as coated metal. Keep grey-green shell and teal ID. Detail only at zoom is not a success.')
    js(DEST/'task.json',task)
    js(DEST/'delivery.example.json',dict(task='WEB-ART-02',installed=False,unrealVerified=False,gpuVerified=False,
        attempts=1,items=[dict(id=t['id'],status='candidate',files=t['files'],normalConvention='DirectX',tileCm=100,
                              reason='简写正常视距实际改善，或无收益时写 stopped') for t in tasks]))
    # Genuine scene captures stay byte-identical. No personal saves or game binaries included.
    for size in [720,1080]:
        copy(LAB/f'Automation/Evidence/Review385/terminal-r2/shipping/{size}/practice-locker.png',
            f'references/gameplay/locker-{size}.png','historical ordinary-client repair-kit capture; old HUD is outside scope')
    for name in ['WayfarerLocker331.inl']:
        p=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'/name
        copy(p,'references/source/'+name,'current stock asset + movement source; do not modify')
    copy(LAB/'Tools/Inset333/fit.py','references/source/inset-source.py','source of existing embedded insert; reference only, not executable in school cloud')
    copy(LAB/'Tools/Locker331/import_assets.py','references/source/material-source.py','current original constant material recipe; reference only')
    copy(ORIGINAL/'data/kit.json','references/source/kit-dimensions.json','frozen author dimensions; freestanding locker is obsolete')
    copy(LAB/'Docs/文案评审/玩家界面文案必读.md','references/玩家界面文案必读.md','no additional player-facing text in this batch')
    for name in ['preview.py','check_delivery.py']:
        copy(HERE/name,'tools/'+name,'provided lightweight CPU tool; not an art generator')
    # Material source excerpt is sufficient for the seven baseline values.
    write(DEST/'references/source/material-colours.txt',
          '\n'.join(f'{name}: linearRGB={v["linearBaseColor"]}, roughness={v["roughness"]}, metallic={v["metallic"]}' for name,v in mats.items())+'\n')
    js(DEST/'inputs.json',dict(task='WEB-ART-02',sources=sources,geometryEvidence=identity,
        deduplication='DETAIL-03 cabinets exist but predate the inset. Do not redo them. Only actual repair kit and inset drawer materials are commissioned.',
        gameplayPictures='Historical Shipping, 720/1080; asset ownership checked against current code and unchanged inset uasset SHA. Not a new GPU capture.'))
    write(DEST/'START-HERE.md',BRIEF)
    write(DEST/'PROMPT.txt',PROMPT)
    write(DEST/'delivery-format.md',FORMAT)
    # Contact tiles are authored by Claude, not supplied as a finished result.
    uv=Image.new('RGB',(512,512),(70,75,79)); draw=ImageDraw.Draw(uv)
    for k in range(0,513,51): draw.line((k,0,k,511),fill=(110,120,125)); draw.line((0,k,511,k),fill=(110,120,125))
    write(DEST/'models/UV-说明.md','原模型使用盒式 UV0，1 个 UV 周期 = 100 cm，负 UV 与正 UV 均重复采样。保持原 UV，交付整张无缝表面。不要制作标签图集或唯一性脏迹；箱壳42 cm约占0.42个周期。法线只表达浅表面，不模拟新凸起结构。OBJ/JSON为可读参照，不是要求重新导出FBX。drawer_insert已移除旧柜底座，不能使用旧的整柜。\n')
    uv.save(DEST/'models/uv-scale-100cm.png')
    for t in tasks:
        base=mats[t['slot']]; col=np.array(base['linearBaseColor']); srgb=np.where(col<=.0031308,col*12.92,1.055*col**(1/2.4)-.055)
        p=DEST/'baseline/textures';p.mkdir(parents=True,exist_ok=True)
        Image.new('RGB',(t['size'],t['size']),tuple(np.rint(srgb*255).astype(int))).save(p/f'T_WA02_{t["id"]}_BC.png')
        Image.new('RGB',(t['size'],t['size']),(128,128,255)).save(p/f'T_WA02_{t["id"]}_N.png')
        Image.new('RGB',(t['size'],t['size']),(255,round(base['roughness']*255),round(base['metallic']*255))).save(p/f'T_WA02_{t["id"]}_ORM.png')
    # Mark these as constant reference maps so no one can claim them as a new art delivery.
    write(DEST/'baseline/README.md','这些纯色贴图只复现当前常量材质，供同灯光CPU前后对照；不是制作成果，不能直接作为学校交付。\n')
    import subprocess
    subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'preview.py'),'--input',str(DEST),'--textures',str(DEST/'baseline/textures'),'--output',str(DEST/'baseline/reference-cpu.png')],check=True)
    files=sorted(p for p in DEST.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt')
    write(DEST/'SHA256SUMS.txt',''.join(f'{sha(p)}  {p.relative_to(DEST).as_posix()}\n' for p in files))
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(DEST.rglob('*')):
            if p.is_file(): z.write(p,'WEB-ART-02-input/'+p.relative_to(DEST).as_posix())
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)+1
        for n in z.namelist(): assert z.read(n)==(DEST/Path(n).relative_to('WEB-ART-02-input')).read_bytes()
    report=dict(passed=True,zip=str(OUT),sha256=sha(OUT),bytes=OUT.stat().st_size,files=len(files)+1,
        sourceCopiesVerified=all(sha(DEST/s['path'])==s['sha256'] for s in sources if 'path' in s),
        geometry=identity,originalsUnmodified=True,containsPersonalSaves=False,containsCommercialReferences=False,
        installed=False,unrealVerified=False,gpuVerified=False)
    js(EVIDENCE/'input-check.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

BRIEF='''# WEB-ART-02：把抢修包与嵌入备件柜做出真实材料感

先看 references/gameplay 两张真实游戏原图。本次做玩家领用抢修件时会近看的实体表面，不做图标、UI、文字卡、概念提案或全船重做。

## 为什么需要
现装抢修包和嵌入柜仍使用纯色 BaseColor + 固定粗糙度/金属度，箱壳、护角、锁扣与柜板的表面缺少区别。模型本身已有箱盖接缝、包角、把手、锁扣和柜格；应让这些现有结构读起来像相应材料，而不是靠新增图案或满面污损凑细节。
当前资产为 /Game/Locker331/SM_RepairKit 与 /Game/Inset333/SM_KitDrawerInsert。后者是嵌入式柜格，不是旧的落地整柜。输入几何已经与原生验收的顶点集合双向核对，柜格现装 uasset 与原验收 SHA 一致。

## 连续工作范围
主项先完成同一抢修包的三种表面：KitShell 灰绿聚合物、KitRubber 黑灰橡胶、KitMetal 缎面金属。它们是一件物体，不拆成多轮等待批准。
独立备用 CabinetCoat 为同一领用场景的柜格涂层，主项完成后直接做。M_ID_Teal 青色识别条、M_Locker_Dark 黑色导轨和 M_Slot_Pad 空格底垫保持现状。
每种材料的实际文件名、分辨率、槽名、原始线性颜色见 task.json。默认做完四种，共12张真正可导入的PNG；若某项正常视距确实无收益，可写 stopped 说明，不凑数量。

## 视觉要求
- 聚合物、橡胶、金属、喷涂柜板先有材质分层，再加浅表面细节。保留现有灰绿箱壳与青色识别，不做另一套涂装。
- 大面应干净连贯；不做石头般斑驳、密集划痕、满面白边、假铆钉、文字、贴花、危险条纹。学校工具即使只能用程序生成，也要先做材料结构设计，不能只叠随机噪声。
- 不烘焙方向性灯光、镜面高光、阴影或环境颜色到BC；AO接近白，只允许对应细微表面凹陷的轻微变化。金属/非金属用正确B通道区分。
- 所有图可无缝平铺。保留原UV0，1 UV=100cm；不要随意改成10cm颗粒。1024图的1像素约0.98mm，低于像素的微粒要弱化，而不是放大成厘米级坑洞。
- 法线为DirectX，+V向上；不改几何/碰撞/机构/灯光/曝光/槽数/库存状态。不要重新导出FBX，也不要把OBJ当替换模型。
- 正常领用视距下应读出不同材料，不只是在放大400%时看到变化；不要求装卸远景或整船视角看见微纹理。

## 可以独立完成
包里有真实模型的OBJ与逐三角JSON、原UV、基线材料、尺寸、当前绑定路径及实拍。只需Python + Pillow + numpy；不用本机磁盘、Blender、Unreal、连接器、学校Code权限或网络素材。
可用自带 tools/preview.py 在固定灯光下把贴图采样到实际模型，生成CPU前后对照。它是简化观察器，不是Unreal、不是游戏实拍，也不证明普通客户端收益。禁止改原图伪造实拍。透明/曝光不要拿来掩盖材料问题。

运行示例（目录名可自定）：
```
python tools/preview.py --input . --textures ./baseline/textures --output ./baseline-view.png
python tools/preview.py --input . --textures ../WEB-ART-02-delivery/textures --output ../WEB-ART-02-delivery/previews/candidate.png
python tools/check_delivery.py --input . --delivery ../WEB-ART-02-delivery --report ../WEB-ART-02-delivery/check.json
```
最多两次有依据的视觉调整；不做长片、多方案海选、复杂测试框架。工具如果不支持执行，就交实际可保存的资源与源文件，明确未运行；不要虚构检查结果。

## 输出
按 delivery-format.md 一次性交 WEB-ART-02-delivery.zip。文件可直接进入后续定向导入，不是把它们称为已安装：三个验证标记必须false。工程将用私有材质定向绑定上述槽，保留共享材质和回退，并在游戏中判定收益。
最终答复只给ZIP下载、预览缩略图、简短说明明显改变与限制。不要让用户搬运成段代码，或只交设计说明。
'''

PROMPT='''请解压我上传的任务包，先读 START-HERE.md，再按 task.json 执行 WEB-ART-02。主项是现装抢修包的箱壳、橡胶护角、金属把手锁扣三种PBR表面；完成后直接做备用的嵌入式备件柜涂层。实际模型、原UV、材质槽、尺寸、实拍和CPU预览工具都在包内，不需要访问我电脑。
目标是正常领用视距能看出可信的材料层次。保持轮廓、原UV、青色识别条、库存与动作不变；不做图标，不靠满面噪声/污渍，不改已完成的舱壁或船壳。
请直接交可用的BC/DirectX法线/ORM PNG、可编辑生成源、槽位绑定、同灯光CPU对照和一次WEB-ART-02-delivery.zip。每项最多两次有依据调整；无收益就说明停止，不凑数量。所有源图与贴图须自行制作，不从商业游戏模型或贴图复制。实际运行了什么就报告什么；未进Unreal，三个验证标记保持false。不要只给计划或让我复制代码。'''

FORMAT='''# 一次交付格式

WEB-ART-02-delivery/
- textures/T_WA02_{KitShell|KitRubber|KitMetal|CabinetCoat}_{BC|N|ORM}.png
- source/：可编辑生成脚本/分层源，固定随机种子。至少能用一个命令重建PNG；如果手绘也保留分层源，不强迫改成噪声生成。
- delivery.json：沿用 delivery.example.json 四项，状态 candidate 或 stopped；不虚构 improved/GPU。写明每项实际尝试数、使用材料逻辑、命令和依赖。
- previews/baseline.png、candidate.png：用提供脚本在相同默认参数下生成；另可附一张材质通道板。保持原生实拍不改。
- README.md：短说明，四种表面哪里改变、无法确认什么、重建命令。工具异常原样说明。
- check.json：实际检查输出。
- SHA256SUMS.txt：除自身外全部交付文件的SHA256。

纹理：RGB8 PNG、不带文字、边框或透明区。BC按sRGB读取，N和ORM按线性读取。N=(128,128,255)为平面附近，DirectX约定，不在导入时再次翻绿。ORM.R=AO/.G=粗糙/.B=金属；无方向性烘焙。完整mip压缩显存估算四套共6.67MiB，仅估算。

未来工程绑定：只为列出的网格/槽建私有实例（task.json newMaterial），不编辑原材质资产。同一slot的多个部件共享本套平铺图，所以不能绘制要求唯一位置的锁孔、外露螺钉或单侧污迹。M_ID_Teal/M_Locker_Dark/M_Slot_Pad不变。母材质按BC、N、ORM标准PBR接线，Tint=白、倍率=1、原UV0、Wrap、UVScale=1、零发光/视差/位移。无需作者制作.uasset。

不要把input、旧FBX、实拍原件、Python环境、缓存、node_modules、视频或基线纯色贴图重复塞进交付。无收益项可不交纹理，但delivery.json标stopped及原因；不能用纯色基线冒充新作。工程是否安装取决于后续实际客户端对照。
'''

if __name__=='__main__': main()
