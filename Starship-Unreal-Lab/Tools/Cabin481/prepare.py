"""Read frozen P11 once, prepare an isolated runtime overlay and the next author task."""
from pathlib import Path
import json,re,sys,math
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;E=L/'Automation/Evidence/Cabin481'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
P11=P/'candidate-p11-cabin-lighting';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert sha(P11/'SHA256SUMS.txt')=='371e4956ddcd99066e97ebbf74c1cb422d10ebf9c37dd3239526bda182e68ee3'
files={}
for line in (P11/'SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split('  ',1);q=P11/n;assert q.is_relative_to(P11) and sha(q)==h,n;files[n]=h
assert {p.relative_to(P11).as_posix() for p in P11.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
refs=read(P11/'data/source-map.json');matched={}
for key in ('contract','runtimeBindings','originals','lightPresets','profile','code'):
 r=refs[key];q=Path(r['path']);q=q if q.is_absolute() else L.parent/q
 assert sha(q)==r['sha256'],q;matched[str(q)]=sha(q)
for n,h in refs['geometry'].items():assert sha(P/n)==h;matched[str(P/n)]=h
layout=read(P11/'data/lighting-layout.json');rows=[]
for r in layout['lights']:
 preset=r['lightPreset'];tag=re.search(r'light_part_\d+',preset['source']).group()
 assert preset['unityType'] in ('point','spot') and all(math.isfinite(x) for x in r['positionUECm']+r['directionUE'])
 assert abs(sum(x*x for x in r['directionUE'])-1)<.001 and r['fixturePath'] is None
 rows.append(dict(id=r['id'],position=r['positionUECm'],direction=r['directionUE'],preset=tag,
  type=preset['unityType'],sourceIntensity=preset['unityIntensity'],rangeCm=preset['rangeCm'],
  coneDegrees=preset['spotAngleDeg'],color=preset['color']))
assert len(rows)==len({r['id'] for r in rows})==10
write(E/'package-review.json',dict(task='MAIN481',package=str(P11),manifestSHA256=sha(P11/'SHA256SUMS.txt'),
 files=files,references=matched,lights=10,decision='Layout accepted for isolated native/GPU calibration; no author defect confirmed.',
 reusedChecks=str(P11/'reports/check-p11.json'),unrealVerified=False,gpuVerified=False,installed=False,
 limits=['No physical fixture supplied.','Brightness, exposure and screen glare await actual rendering.']))
b=read(L/'Content/Vessels/C03/bindings.json');assert 'lights' not in b['scene'];b['scene']['lights']=rows
write(H/'candidate/bindings.json',b)
rel='Private/WayfarerVesselInterior.cpp';code=(S/rel).read_text('utf-8-sig')
code=code.replace('#include "WayfarerVesselInterior.h"','#include "WayfarerVesselInterior.h"\n#include "WayfarerLighting.h"\n#include "Components/SpotLightComponent.h"\n#include "EngineUtils.h"')
anchor='    Error.Empty();return true;';assert code.count(anchor)==1
code=code.replace(anchor,(H/'lights.inc').read_text('utf-8')+'\n'+anchor)
q=H/'candidate'/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(code,encoding='utf-8',newline='\n')
rel='Private/WayfarerCabinPresentation.cpp';code=(S/rel).read_text('utf-8-sig')
code=code.replace('    if(VesselInstruments){\n        const auto Projection=',
 '''    if(VesselInstruments){
        const bool Emergency=Game.EmergencyLighting();
        if(!LastEmergency.IsSet()||LastEmergency.GetValue()!=Emergency){for(int J=0;J<Lights.Num();J++)if(auto C=Lights[J].Get()){C->SetLightColor(Emergency?Hex(TEXT("ff995e")):NormalColors[J],true);LightWrites++;}LastEmergency=Emergency;}
        const auto Projection=''')
anchor='    VesselInstruments=true;Ready=true;return true;';assert code.count(anchor)==1
code=code.replace(anchor,'''    if(auto Vessel=GetAttachParentActor()){
        TArray<ULightComponent*> Owned;Vessel->GetComponents(Owned);
        for(auto C:Owned)if(C->ComponentHasTag(TEXT("C03CabinLight"))){Lights.Add(C);NormalColors.Add(C->GetLightColor());}
    }
'''+anchor)
(H/'candidate'/rel).write_text(code,encoding='utf-8',newline='\n')
write(H/'overlay.json',dict(files=[dict(path=n,productionSHA256=sha(S/n),candidateSHA256=sha(H/'candidate'/n)) for n in
 ('Private/WayfarerVesselInterior.cpp','Private/WayfarerCabinPresentation.cpp')],bindingBefore=sha(L/'Content/Vessels/C03/bindings.json'),bindingCandidate=sha(H/'candidate/bindings.json')))
contract=dict(task='MAIN481',sourceLayout=dict(path=str(P11/'data/lighting-layout.json'),sha256=sha(P11/'data/lighting-layout.json')),
 main=dict(goal='十个现有灯位得到薄型实体灯具，增强实际光源的可信度。',scope='只做灯具及逐实例安装变换，不改P11光源中心/方向、船壳、机构和屏幕。',
  reuse='复用已安装灰白/深灰材质；透光面独立槽，由工程适配发光，不新制贴图。',
  budget=dict(meshesMax=2,trianglesTotalMax=800,oneMeshEnvelopeCm=[16,10,3],newTextures=0,newLOD=0,collision=False),
  delivery=['可编辑源与FBX','10个实例到P11光源的局部变换、朝向和安装面','逐实例安装/通行/机构/驾驶视线净空说明','两张低成本检视图和SHA清单'],
  acceptance=['实际安装面贴合，不悬空','发光面与灯方向一致，灯具不遮挡出光','不进入玩家/机器人/货物/机构扫掠或遮挡屏幕与前视'],
  stop='最多两次定向尝试；16×10×3厘米放不下时列出具体实例与可用包络，不改船体凑合，不做长片。'),
 backup=dict(goal='只减少P7正常货门视距的碎点感。',scope='另目录只改P7 BC/ORM；去掉0.9厘米细噪声，仅单层6厘米。门板保留底部40厘米以内、船体Z<40厘米的掉漆。',
  preserve=['底色和金属度规则','法线纹理','FBX、UV、材质绑定','全部冻结包'],
  delivery=['增量两张贴图、改动区域/参数和复用SHA','一次同机位前后对照'],
  stop='最多两次尝试；正常视距无改善就停止并留档，不扩大磨损区域或加新图案。'),
 cleanup='删除可重建的重复试渲、缓存和临时导出，保留源、冻结包、唯一失败/验收证据；不改Unreal、Unity或存档。',
 flags='作者包保持候选，工程/GPU/安装另记回执。')
write(L/'Docs/ArtContracts/ART-SHIP-C03-fixtures-main481.json',contract)
heading='## MAIN481 · 雪鸮舱内照明与P8隔离验收（Codex，2026-11-12）'
block=heading+'''

P11布局371e4956…已收到，16个文件/15条哈希及契约、5件几何、现装绑定、光源/换算源码引用一致。复用作者净空检查；无作者阻断。工程仅新增10盏随C03根运动的舱内光源，沿用K01的物理单位和角色倍率；隔离检查换船释放、应急色恢复、位置与方向，再拍P8通道/驾驶座同机位对照，不改共享灯光或曝光。P7桌面/编辑器MAIN480保持；P8、P11未正式安装，亮度不能由CPU判通过。

给Claude（可直接开工）：主任务为10灯位的薄型实体灯具，最多2网格/合计800三角，单件包络16×10×3cm，现装灰白/深灰材质，无贴图/碰撞/LOD，透光面独立槽。按P11实际安装面给10实例变换和净空，不改光源中心/方向、船壳/屏幕/机构；放不下先报具体缺口。最小交付源/FBX/变换表/两张低成本图。备用为P7 BC/ORM掉漆最小调整：单层6cm、门板底40cm、船体Z<40，正常视距一次对照，其余不动。每项最多两次尝试，无收益即停，清再生临时产物。完整范围/验收/停止条件见ART-SHIP-C03-fixtures-main481.json。N374-01仍随实际UI11。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 md.insert_before(p,'## MAIN480 · 雪鸮材质实拍续验（Codex，2026-11-12）',block,identity=heading)
print('P11 hashes/sources verified; isolated overlay and MAIN481 author scope prepared.')
