"""Record MAIN530 review and the corrected MAIN531 author scope once."""
from pathlib import Path
import hashlib
import json
import sys

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT/'Starship-Interior/artifacts/gameplay-art'
OUT = LAB/'Automation/Evidence/Meadow531'
sys.path.insert(0,str(LAB/'Tools/Workflow'))
import shared_markdown as shared

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def ref(p):
    return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)}

def write(p,data):
    if p.exists():
        raise RuntimeError('Existing record: review before replacing '+str(p))
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    review_path=OUT/'review-main530.json'
    review=read(review_path)
    assert review['unchangedPackage'] and review['independentFrustum']['framesWithPotentialIntersection']==0
    source=LAB/'SourceData/RuntimeWorld'
    manifest=read(source/'import-manifest.json')
    ship=read(source/'ship.json')
    nodes={r['id']:r for r in ship['parts']}
    materials={r['id']:r for r in manifest['materials']}
    selected=[]
    for r in manifest['parts']:
        if not r.get('sourceId','').startswith('world/meadow/') or 'FreightHangar' in r['sourceId']:
            continue
        p=nodes[r['id']]
        native=LAB/'Content/Wayfarer/Runtime/World/Meshes'/f"{Path(r['fbx']).stem}_{r['id']}.uasset"
        fbx=source/'FBX'/r['fbx']
        assert fbx.is_file(),fbx
        forbidden=any(materials[s].get('transparent',False) or any(abs(float(materials[s].get('emission',{}).get(k,0)))>0 for k in ('r','g','b')) for s in r['slots'])
        selected.append({
            'id':r['id'],'sourceId':r['sourceId'],'name':r['name'],'sourcePath':r['sourcePath'],
            'fbx':ref(fbx),'fbxNode':r['id'],'nativeAsset':('/Game/'+native.relative_to(LAB/'Content').with_suffix('').as_posix()),
            'nativeFile':ref(native) if native.is_file() else None,
            'sourceMesh':p['mesh'],'sourceMatrix':p['matrix'],'originUeCm':r['origin'],
            'slots':r['slots'],'triangles':r['triangles'],
            'materialInputs':{s:materials[s] for s in r['slots']},
            'eligibleOpaqueSurface':native.is_file() and not forbidden,
            'eligibilityNote':'Must still identify function and exposure; no doors, glass, lamps, labels, moving parts or collision components.'})
    index={'schema':'meadow-current-parts/1','task':'MAIN531','source':ref(source/'import-manifest.json'),
      'sourceAxes':manifest['axes'],'parts':selected,
      'note':'Existing source identities and native-file presence, not native geometry equivalence or visibility proof. Choose <=12 contiguous eligible opaque parts; the rest are read-only context.'}
    index_path=OUT/'current-parts.json';write(index_path,index)
    corrected={
      'sourceDiscovery':'World269Ready directory is absent in current Content. WayfarerNearStations has no production C++ caller for EnableNearStationsCandidate. Habitation native reuse is outer_hub/reuse03 in World428 assembly, not meadow.',
      'currentSources':[ref(source/n) for n in ('ship.json','import-manifest.json','bindings.json')],
      'currentManifest':ref(LAB/'Content/World428/Data/assembly.json'),
      'mappingIndex':ref(index_path),
      'decision':'Do not treat historical W02 as the installed meadow baseline; no Habitation or Greenhouse candidate authorized. Use exact current world/meadow parts and full occlusion context.',
      'correctsPriorChatDraft':True}
    write(OUT/'current-source-discovery.json',corrected)
    receipt={**review,'currentSourceDiscovery':ref(OUT/'current-source-discovery.json'),
      'nextScope':'MAIN531 current world/meadow opaque surfaces; former Habitation prompt withdrawn.',
      'desktopVersion':529,'gameChanges':False,'authorPackageWrites':False}
    receipt_path=LAB/'Docs/ArtContracts/ART-WORLD-07-main530-review.json';write(receipt_path,receipt)
    baseline=ART/'ART-WORLD-02-near-stations-v1/staging-p1'
    inputs=[index_path,receipt_path,source/'ship.json',source/'import-manifest.json',source/'bindings.json',
      LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorld.cpp',
      LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp',
      LAB/'Content/World428/Data/assembly.json',baseline/'data/keyframes.json',
      baseline/'blend/ART-WORLD-02_P1_near_modules.blend',
      baseline/'source/w02m_render.py',
      LAB/'Content/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior.uasset']
    contract={
      'schema':'art-contract/1','task':'MAIN531','author':'Claude','owner':'Codex',
      'goal':'Improve one exposed, contiguous existing meadow exterior surface segment at normal approach/berth distance without changing silhouette or function.',
      'correction':'MAIN530 W02 camera study remains historical. Its mesh names are not the current meadow installation. The earlier MAIN531 Habitation production prompt is withdrawn.',
      'inputs':[ref(p) for p in inputs],
      'main':{
        'allowedPool':ref(index_path),'maxSelectedParts':12,
        'prefer':'FreightCore wpart_01464 and adjoining opaque panels, only if visibly useful. Selection IDs must be recorded before edits.',
        'scope':'Exactly one contiguous segment of existing world/meadow opaque visual surfaces outside FreightHangar. No switching ports or installing historical W02 modules.',
        'visibilityGate':{
          'frames':['meadow_95m_default','meadow_180m_chase'],
          'include':['complete current meadow source geometry including shared hangar','the historical frame ship at its recorded pose'],
          'method':'Triangle clipping plus depth, not vertex-in-frame counting; report actual exposed faces and pixel extent.',
          'historicalLimit':'Historical K01 viewpoints; do not claim current C03 visibility. MAIN527 mid-approach frame contains no station and cannot validate this segment.',
          'stop':'If neither view exposes a worthwhile segment or source/transform is uncertain, stop production and report the one minimal engineering capture needed. Do not orbit/search for a flattering view or sweep all 840 frames.'},
        'appearance':'Layer coated wall, dark structure, restrained large-scale seams; preserve original palette and purpose. No new text, invented facilities, micro-scratches or false 3D equipment.',
        'allowedChanges':['selected FBX UV0 and corresponding tangent/binormal layer only','one <=1024 BaseColor/ORM pair','up to two private opaque material instances'],
        'protected':['geometry/normals/other UVs/pivot/node hierarchy/slot names and order','assembly/LOD/collision/motion','glass/emissive surfaces/labels/doors','lighting/exposure','all other ports and vessel assets','shared material instances'],
        'material':{'parent':'/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior','baseColor':'BC * neutral Tint','orm':'R AO, G roughness * neutral RoughnessScale, B metallic * neutral MetallicScale','normal':'/Engine/EngineMaterials/FlatNormal','bcSrgb':True,'ormSrgb':False},
        'deliverables':['selected scope IDs and exact source/native SHA','candidate FBX and textures if visibility gate passes','changed-array proof and per-slot bindings','rollback and instance-only integration map','at most one 720p same-camera same-light baseline/candidate pair; historical/CPU labels'],
      },
      'backup':{'scope':'Read-only source node -> FBX -> native path -> material slots -> other-port reuse for the same current meadow region','deliverable':'One replacement/reuse table explaining meadow-instance-only binding; preserve source ambiguity as a gap, no render, no repeated geometry tests.'},
      'source':'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/source-current-surfaces-p1',
      'output':'Starship-Interior/artifacts/gameplay-art/ART-WORLD-07-meadow-identity-v1/candidate-current-surfaces-p0',
      'budget':{'maxAttempts':2,'maxComparisonPairs':1,'maxHeight':720,'renderThreads':2,'newTriangles':0,'maxPrivateMI':2,'maxNewTextures':2,'maxTextureDimension':1024,'newTextureMemoryMiBApprox':1.3334},
      'stop':['no worthwhile normal-distance benefit after at most two justified attempts','source identity or scene conversion unknown','required shared-instance/geometry/lighting change outside scope'],
      'forbidden':['Unreal or GPU execution','personal save access','Unity or frozen package edits','long animation renders','whole-station reconstruction','production installation'],
      'authorFlags':{'installed':False,'unrealVerified':False,'gpuVerified':False}}
    contract_path=LAB/'Docs/ArtContracts/ART-WORLD-07-visible-surfaces-main531.json';write(contract_path,contract)
    prompt='''请执行 MAIN531：现装麦穗站外壳材质样段。先读 ArtRequests 最新 MAIN、《美术资源与优化清单》和 Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-visible-surfaces-main531.json。

MAIN530 proposal-p0 的停止结论已验收，无需返修或重包。重要更正：W02 GreenhouseA/B、Habitation 不是当前麦穗装配；此前 Habitation 制作提示撤回。现装身份从契约 current-parts.json 读取。

主项：在 world/meadow 当前零件中选一组连续、正常视距可见的外壳，最多12件，优先 FreightCore 与相邻不透明墙板。先补完整共享机库/现有站体/原机位飞船遮挡，只看历史95m default和180m chase两机位，三角裁切与深度判断，不重扫840帧；不是当前C03实拍。两机位均无有价值表面就停止制作，给最少工程机位，不绕行找漂亮角度。

有收益再完成候选：涂层墙板/深色结构/接缝分层，不改轮廓用途，不加文字假设施和碎划痕。所选FBX仅UV0及对应切线可改，几何/法线/其它UV/槽序/轴心不变；玻璃、发光、标牌、门和碰撞不选。最多1024 BC/ORM一套、两个私有MI，复用M_C03_Exterior和FlatNormal，不改共享实例或灯光曝光。交源、FBX、贴图、范围检查、绑定回退和最多一组720p同机位同光照前后CPU图。source-current-surfaces-p1 -> candidate-current-surfaces-p0。

独立备用：同一区域源节点→FBX→原生路径→材质槽→其它港复用的替换映射，写明只换麦穗实例的方法；不渲染、不重跑旧几何检查，缺失绑定不猜。

最多两次有依据尝试，无正常视距收益即停。重任务最多两线程、无长片、不运行Unreal/GPU，不动存档、Unity、冻结包和已验船体；作者三标记false。工程负责原生导入、C03实拍与安装。'''
    prompt_path=OUT/'claude-prompt.txt'
    assert not prompt_path.exists();prompt_path.write_text(prompt+'\n',encoding='utf-8')
    block='''## MAIN531 · 麦穗现装源纠正与可见表面派工（Codex，2026-11-15）

MAIN530 proposal-p0（849baf3f…）16文件/14来源身份相符；独立以整三角五视锥面核9840三角×845历史机位，潜在交集0，接受温室A停止制作，无作者返修或重包。旧可见像素表不含共享机库和飞船，只作上界。原包未改，CPU范围不称原生/GPU通过。回执ART-WORLD-07-main530-review.json，证据Meadow531/review-main530.json。

本轮追查发现MAIN530把历史W02方案当现装候选来源：当前Content没有World269Ready，Habitation复用件在World428的outer_hub/reuse03；现装麦穗来自SourceData/RuntimeWorld的world/meadow。先前聊天中Habitation制作提示已明确撤回，未写契约、未制作。不得以候选类存在推断已安装，不能改北辰复用件充作麦穗改进。

已先向用户给出修正版完整提示词。Claude主项按visible-surfaces-main531契约及current-parts.json，在当前麦穗外壳中选≤12件连续不透明表面（优先FreightCore），先在两个历史机位补齐共享机库/站体/飞船遮挡，再仅做UV0、1024 BC/ORM和≤2私有MI；几何、轮廓、灯光、共享实例不改。全部被遮挡则停止制作，只报最少工程机位。备用为同一区域源→原生→槽位→跨港复用/回退表，无渲染。新目录source-current-surfaces-p1/candidate-current-surfaces-p0；最多两试/一组720前后图/两线程，不重扫840帧、不重包旧成果。

本轮只验收与派工，无游戏代码/资产/桌面变更；桌面保持已验MAIN529。量子硬边仍待工程原生变换/遮罩/深度诊断，六阶段长期目标继续active。个人存档未访问，Unity和冻结包保持；没有本轮新实拍。

'''
    for path in (LAB/'Docs/ArtRequests.md',ROOT/'Starship-Interior/docs/并行开发.md'):
        shared.insert_before(path,'## MAIN530 · 麦穗站农业辨识方案派工（Codex，2026-11-14）',block,identity='## MAIN531 · 麦穗现装源纠正与可见表面派工')
    checklist=LAB/'Docs/美术资源与优化清单.md'
    old=checklist.read_bytes()
    before='MAIN530已派麦穗GreenhouseA农业辨识方案，备用远景/LOD预算；只交制作边界，未授权正式替换件或全港装修'
    after='MAIN530历史A不可见停止已验；MAIN531已纠正现装源，按RuntimeWorld当前麦穗外壳选择≤12件可见材质样段，先含机库/船遮挡；备用逐件绑定回退。W02及北辰复用件不作现装麦穗替换基线'
    assert old.count(before.encode())==1
    shared.atomic_write(checklist,old.replace(before.encode(),after.encode()),expected=old)
    print(json.dumps({'currentParts':len(selected),'eligibleNativeOpaque':sum(r['eligibleOpaqueSurface'] for r in selected),'contract':str(contract_path),'sha256':sha(contract_path),'packageUnchanged':True},ensure_ascii=False))

if __name__=='__main__':
    main()
