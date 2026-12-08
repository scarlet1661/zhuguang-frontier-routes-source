"""Lock the actual installed north-hub sources and the approved next art stage."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
G = L.parent
A = G / 'Starship-Interior'
W05 = A / 'artifacts/gameplay-art/ART-WORLD-05-station-interior-v1'
P0 = W05 / 'staging-p0'
E = L / 'Automation/Evidence/Station559'
C = L / 'Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main559.json'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import shared_markdown as md


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ref(p):
    assert p.is_file(), p
    return dict(path=str(p), sha256=sha(p))


def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists(), ('Existing task output must be reviewed, not overwritten', p)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def main():
    assert not C.exists() and not E.exists()
    installed = read(L / 'Automation/Evidence/Hangar558/desktop-installation.json')
    assert installed['version'] == 558 and not installed['personalSaveAccessed']
    native = read(L / 'Automation/Evidence/Station434/assets/reload.json')
    assert native['passed'] and all(sha(L / p) == h for p, h in native['assets'].items())
    assembly_path = L / 'Content/Station434/Data/assembly.json'
    assembly = read(assembly_path)
    assert assembly == read(L / 'Automation/Evidence/Station434/assets/assembly.json')
    author = read(P0 / 'data/assembly.json')
    manifest = read(P0 / 'manifest.json')
    proof = read(L / 'Automation/Evidence/Planet428/world05-native/receipt.json')
    assert proof['passed'] and proof['packageSHA256'] == sha(P0 / 'SHA256SUMS.txt')
    assets = {x['piece']: x for x in author['pieces']}
    rows = {x['id']: x for x in assembly['pieces']}
    instances = {x['id']: x for x in author['instances']}
    main_ids = [f'outer_hub/interior/{i:03}' for i in [*range(8), 9, 10, 18, 19]]
    sign_ids = [f'outer_hub/interior/{i:03}' for i in [21, 22, 23]]
    parts = []
    for pid in main_ids + sign_ids:
        r = rows[pid]
        name = Path(r['asset']).name
        p = assets[name]
        source = P0 / p['fbx']
        assert sha(source) == manifest['fbx'][source.name]
        native_row = next(x for x in proof['rows'] if x['mesh'].endswith('/' + name))
        assert native_row['triangles'] == p['triangles'] and native_row['slots'] == p['slots']
        assert native_row['cornerIdentity'] and native_row['noCollision']
        native_path = L / ('Content/' + r['asset'].removeprefix('/Game/') + '.uasset')
        assert sha(native_path) == native['assets'][str(native_path.relative_to(L))]
        parts.append(dict(id=pid, name=name, ueAsset=r['asset'], sourceFbx=ref(source),
                          nativeAsset=ref(native_path), triangles=p['triangles'], slots=p['slots'],
                          uvChannels=native_row['uv'], boundsPieceLocalUeCm=p['boundsPieceLocalUeCm'],
                          axisWitnesses=p['axisWitnesses'], assembly=r, instance=instances[pid]))
    unique = {p['name']: p for p in parts if p['id'] in main_ids}
    assert len(unique) == 11 and len(main_ids) == 12
    old_material = W05 / 'candidate-material-p1'
    old_service = W05 / 'candidate-service-p1'
    history = read(L / 'Automation/Evidence/Station434/originals-for-claude.json')
    images = [dict(x, use='Historical MAIN434 only; source asset identities still match, not MAIN559 GPU acceptance.')
              for x in history['images'] if x['state'] in ['station-entry', 'station-return']]
    assert all(sha(Path(x['path'])) == x['sha256'] for x in images)
    code = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
    existing_sources = [assembly_path, L / 'Content/Industrial495/Data/assembly.json',
                        P0 / 'data/assembly.json', P0 / 'data/collision-proposal.json',
                        code / 'WayfarerStationInterior.cpp', code / 'WayfarerOuterArt.cpp']
    cameras = [dict(id='entry', eyeUeCm=[0, 6350, -5], targetUeCm=[0, 9000, -25]),
               dict(id='hall', eyeUeCm=[-60, 9930, -5], targetUeCm=[160, 10950, -30]),
               dict(id='return', eyeUeCm=[-150, 10560, -5], targetUeCm=[600, 9895, -25])]
    contract = dict(
        task='MAIN559', goal='Outer-belt three-site complete-route art upgrade', status='authorized-author-candidate',
        stage=1, site='outer_hub', baseline=dict(version=558, desktopReceipt=ref(L / 'Automation/Evidence/Hangar558/desktop-installation.json')),
        authorRoot=str(A / 'artifacts/gameplay-art/ART-WORLD-09-outer-hub-interior-v1'),
        main=dict(title='北辰气闸—通廊—服务大厅完整表面与局部结构', parts=[p for p in parts if p['id'] in main_ids],
                  uniqueMeshes=11, instances=12, sourceUniqueTriangles=sum(p['triangles'] for p in unique.values()),
                  limits=dict(netAdditionalUniqueTriangles=6000, newPbrSets=1, maxTextureSize=[2048,2048], privateMI=4,
                              geometricRule='All new geometry stays within each original closed solid, not merely its overall AABB. Preserve openings, floor top and contact surfaces.',
                              attempts=2),
                  style=['冷灰涂装与深色耐磨下沿，结构边缘有受控金属反射，保留现有暖色功能标识。',
                         '细节聚集在门框、柜台边和接缝，大面安静；不做每面同样的铆钉、脏污和发光条。',
                         '不是工业港换色复制；补给站保持清楚、可维护和更轻的服务空间。'],
                  geometry=['Floor_Connector/Floor_Interior承载面及边界高度不变；不造地面凹凸碰撞。',
                            '墙体及柜台只可在原实体内倒角/分层/内凹；不扩大到门扇、门槛、长椅、玻璃或楼外。',
                            '保留节点、轴心、槽名顺序、原有UV层数量，UV0允许改；不自动增UV1。']),
        backup=dict(title='现有三块短导向', parts=[p for p in parts if p['id'] in sign_ids],
                    labels={'outer_hub/interior/021':'泊位','outer_hub/interior/022':'交易','outer_hub/interior/023':'补给'},
                    limits=dict(newTriangles=0,newAtlasMaxSize=[512,256],newTextures=1,emissive=False,attempts=2),
                    reuseRule='先复用MAIN430的SignBlade UV、SVG字形和取行方式；若能直接复用则按原SHA引用。新图集只改必要标签，保留三行独立取样和mip边缘，禁止重做几何或加说明句。',
                    bindingRule='三实例各自私有材质参数/取行，不写共享MI或同一动态实例；备用可独立交付。'),
        reuseFirst=[dict(package=ref(old_material / 'SHA256SUMS.txt'),readme=ref(old_material / 'README.md'),
                        bindings=ref(old_material / 'data/bindings.json'),
                        rule='既有地板/图集/SVG/参数及CPU取景可复用；尚未安装，不当现装基线。墙面依赖旧WORLD04未验纹理，不冒充已验。不要重画同类候选而不比较旧成果。'),
                    dict(package=ref(old_service / 'SHA256SUMS.txt'),readme=ref(old_service / 'README.md'),
                         rule='只作局部结构参考。北辰现装为P0几何；不能直接换成这份更大服务几何并扩大原实体。')],
        coordinateRule=dict(source=author['fbxConvention'], placement=author['placement'],
                            runtime='Keep original FBX export convention. Runtime adds +90deg yaw once before table axes. Preserve author axis witnesses; do not convert twice.',
                            cameraFrame='Nominal north-hub station local cm with floor Z=-165; runtime floorShift is applied once to whole root.'),
        materialRule=dict(parent='/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior',
                          privatePrefix='/Game/Station434/Finish559/',
                          channels='BC sRGB Default/BC1; DirectX N linear Normalmap/BC5 no green flip; ORM linear Masks R=AO G=Roughness B=Metallic; UV0.',
                          tint='BaseColor texture multiplied by linear Tint; RoughnessScale/MetallicScale multiply ORM.G/B, neutral=1. Record color space, no baked lighting.',
                          sharedInstances='Do not change shared M/MI; four private main MIs maximum. Signs separate, non-emissive.',
                          fallbackNormal='Existing engine FlatNormal only when no meaningful normal relief; do not generate a meaningless normal copy.'),
        protection=dict(parts=[rows[p] for p in rows if p not in main_ids+sign_ids], contacts=assembly['contacts'],
                        shellAsset=assembly['shellAsset'], sourceHashes=[ref(p) for p in existing_sources],
                        servicePoints=[dict(id='station_trade',locationUeCm=[-316,10901,-65],normal=[0,-1,0]),
                                       dict(id='station_supply',locationUeCm=[997,10500,0],normal=[-1,0,0])],
                        serviceReachCm=220,
                        lighting=dict(sourceIntensity=2500,sourceUnit='runtime existing default; do not claim measured candelas',
                                      pointsUeCm=[[0,8750,105],[0,9450,105],[-500,10520,245],[500,10520,245]],
                                      attenuationRadiusCm=1000,sourceRadiusCm=30,colorLinear=[.89,.94,1],castShadows=False,
                                      rule='Author does not change lights/exposure. Engineering calibrates only if ordinary current evidence establishes a lighting defect.'),
                        scope='No changes to industrial_exchange, spacecraft, gameplay, player saves, Unity or frozen author/source packs.'),
        integration=dict(meshImport='Import Normals; scale1; convert_scene/convert_scene_unit true; force_front_x_axis false; no materials/textures auto-create; no collision auto-create; no Nanite.',
                         runtime='Only north assembly rows receive private paths. Keep exact24instances/34contactboxes/current shell, door state and service points; industrial table untouched.',
                         collision='All interior visible meshes NoCollision. Original contact boxes remain unchanged.',
                         rollback='Restore original asset path/material mapping for changed north rows; originals retained. Desktop program whitelist rollback before update.'),
        acceptance=dict(cameras=[dict(x,horizontalFov=76) for x in cameras],
                        captureBudget=dict(resolutions=[720,1080],beforeAfter=True,maxOriginals=12),
                        history=images,
                        criteria=['正常入口/大厅/回望视距有明显材质或结构改善，不以微小调色/极近镜头作为收益。',
                                  '通路、门洞、观察窗、服务目标和回船导向不新增遮挡；地面与原接触面一致。',
                                  '两档同状态同曝光无明显mip串色/密纹闪烁；静帧不声称运动或无上限帧率基准。',
                                  '候选原生检查和普通客户端实拍通过才安装发布；作者CPU图不改false标记。'],
                        engineerTests='Reuse exact accepted source/old gameplay proofs. Only candidate raw/native differences, two service reach rays and changed path collisions if geometry changes; no full economy replay.',
                        stop='Two substantiated attempts per item maximum; no normal-distance benefit means stop without installing, no extra full renders.'),
        deliverables=['Changed FBX/textures only + editable scripts; no duplicate unchanged assets.',
                      'Manifest/SHA256SUMS, per-instance slot binding, source→candidate→rollback mapping and three axis witnesses.',
                      'Source/geometry/UV/material/bounds change report; original solid containment for added structure.',
                      'Two CPU paired views for main, one for independent signs if needed; clearly labeled, no long video.',
                      'Source-work separate from frozen candidate; installed/unrealVerified/gpuVerified remain false.'],
        nativeBaseline=dict(reused=True, receipt=ref(L/'Automation/Evidence/Station434/assets/reload.json'),
                            geometryProof=ref(L/'Automation/Evidence/Planet428/world05-native/receipt.json'),
                            verifiedCurrentAssets=len(native['assets']), newUnrealRun=False),
        referencePrinciples=dict(source='Existing starship-aesthetics Cutter case, viewed local cutaway; coarse converted commercial reference only.',
                                 applied='Concentrate structural density around functional joints; maintain quiet broad surfaces and human-scale routes.',
                                 restriction='No commercial mesh/texture copied into project. Not a request to extract or download new references.')
    )
    write(C,contract)
    write(E/'baseline.json',dict(task='MAIN559',passed=True,contract=ref(C),sourceHashes=[ref(p) for p in existing_sources],
                               nativeReceipt=ref(L/'Automation/Evidence/Station434/assets/reload.json'),
                               nativeAssets=native['assets'],authorSources=[p['sourceFbx'] for p in parts],
                               mainInstances=12,uniqueMainMeshes=11,signInstances=3,
                               referenceImages=images,reusedNative=True,unrealStarted=False,gpuUsed=False,
                               personalSaveAccessed=False,productionChanged=False))
    prompt = '''MAIN559：开始外缘三地点美术目标第一阶段，北辰站内完整空间。
先读 ArtRequests MAIN559、《玩家界面文案必读》、《美术资源与优化清单》和契约 Docs/ArtContracts/ART-WORLD-09-outer-hub-interior-main559.json（位于Starship-Unreal-Lab）。

主项：outer_hub/interior/000–007、009、010、018、019，12实例/11网格，完整气闸—通廊—大厅墙地顶及补给窗口/柜台。源件和当前原生资产SHA已逐件锁定，仍是Station434安装的P0几何。只做原实体内局部倒角、分层、接缝和私有材质，地面承载面、门洞、服务位置不变。保留节点/轴心/槽名顺序/原有UV层数，最多一套2048 BC/N/ORM、4私有MI、净增6000三角。冷灰涂装、深色耐磨下沿、少量金属边缘与原暖色功能标识；功能位置集中细节、大面安静，不做工业港换色复制。

先复用WORLD05 candidate-material-p1（99f29bbf）的地面/导向源、参数和取景；它未安装，不能冒充现装。旧工业纹理依赖未验，若不合适只替必要部分。candidate-service-p1只作结构参考，不能把较大几何直接塞进P0包络。不要重做已经存在且可用的成果。

独立备用：021/022/023三块导向牌分别「泊位」「交易」「补给」。先用旧SVG字形和取行方式；几何、位置、尺寸不变，最多一张512×256新增图集，不发光、不加按键和规则句。三实例分别选行，不能一起变字。若复用已足够，交路径/SHA与映射即可。

在 ART-WORLD-09-outer-hub-interior-v1 新目录制作并冻结候选；旧包只读。给改件、可编辑源、逐槽/实例绑定、轴向见证、原实体包含证明和回退清单。主项两组低成本CPU对照，备用有需要再一组，不渲长片。每项最多两次有依据尝试，无正常视距收益停并报原因。灯光/曝光/碰撞/玻璃/活动门/玩法/存档/Unity不动，三个作者验证标记保持false。主项交齐后可直接完成独立备用，不等GPU；没有必要变化不重复出包。
'''
    (C.parent/'ART-WORLD-09-outer-hub-interior-main559-prompt.txt').write_bytes(prompt.encode('utf-8'))
    block='''## MAIN559 · 外缘三地点长期美术目标与北辰首批（Codex，2026-11-15）

用户已设目标并开始推进：MAIN558为基线，依次北辰站内、北辰进近/泊位、砾环作业区、寂静中继恢复表现、完整航线收口。保留船体/地点总轮廓、布局、航路、泊位与既有玩法；材质+原实体内局部结构。主目标已active，尚未完成；桌面保持已验MAIN558。

给Claude的完整提示词已先发聊天；主项北辰interior/000–007、009、010、018、019共12实例11件，≤2048一套PBR/4私有MI/净增6000三角；备用021–023三块短导向，≤512×256新图集/零几何。契约ART-WORLD-09-outer-hub-interior-main559.json锁源/现装/保护体/服务点/灯光/三机位，提示词同名-prompt.txt。新目录WORLD09制作；WORLD05旧材质99f29bbf与服务48f4f14a先复用，但不误称已安装，不改冻结源。

工程核对：Station434原生重开回执23资产逐SHA与当前一致，装配逐字段一致；11件主项及1件共用标牌FBX与冻结P0清单、原生三角/槽位对应，复用旧完整原生证据，不再启动Unreal重读。当前视觉仍是P0灰材质。历史434原图只用于定位，不作新候选GPU通过。回执Station559/baseline.json；工程只写契约/工具/记录，正式游戏资产与源码、个人档/Unity/冻结包未改，未拍新图。

集成边界：只改北辰私有资源路径，不影响工业港共享件；24实例/34原碰撞盒/玻璃/门扇/服务点保持。中继后续直接读Online，不增字段。每阶段最多3机位×两档×前后12图，只测新增风险、有收益才装并更新桌面。Claude占用新WORLD09源/候选；Codex占用Tools/Station559、契约和验收。首批等作者候选，已验内容不重打磨；其它地点按阶段补齐明确源清单后制作。

'''
    for p in [L/'Docs/ArtRequests.md',A/'docs/并行开发.md']:
        md.insert_before(p,'## MAIN558 ·',block,identity='## MAIN559 ·')
    p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();text=raw.decode('utf-8')
    first,sep,rest=text.partition('\r\n');assert first.startswith('当前阶段：MAIN556')
    stage='''当前阶段：MAIN559外缘三地点长期美术目标已启动，首批北辰站内与短导向已派工。MAIN558内墙/地坪保持完成；当前只完成来源与契约，尚无新候选或实拍。

## 当前长期目标 · MAIN559 外缘三地点完整航线（用户确认，2026-11-15）

完成边界：北辰→砾环→寂静中继→北辰的代表航线，进近能辨补给/采掘/废站用途，北辰下船服务与返回方向清楚，中继恢复前后可辨，普通客户端验证并更新桌面。不是全港装修、新地图或新玩法。

| 阶段 | 完整制作范围 | 状态 |
|---|---|---|
| 1 北辰站内 | 气闸—通廊—大厅墙地顶/补给窗口/柜台，备用三块现有短导向 | 源件/现装身份通过；MAIN559契约已就绪，等待作者候选 |
| 2 北辰进近与泊位 | 现有服务楼、补给臂、主结构和货物存储模块 | 已授权阶段；第一批后按实际装配锁件，不先复制全站 |
| 3 砾环作业区 | 装载门架、输送/破碎、矿料箱及邻近岩面 | 已授权阶段；保留布局/轮廓，不新增运转玩法 |
| 4 寂静中继 | 主结构、破损板、回收架、现有恢复阵列 | 已授权阶段；直接读现有Online，保留磨损历史 |
| 5 航线收口 | 一次现有代表航线，检查尺度/明暗/可读性/新增性能成本 | 前四段后；第二分辨率只补受影响镜头，不重做全部经济维修 |

执行：每阶段完整场景段、最多两次有依据尝试；不重开已过飞船/工业港/麦穗/启明仓库/仪表/量子。每批最多三机位两档前后12图，未变成果复用，无收益即停。保留个人档、Unity、冻结包与有效回退；必要GPU按最新授权运行、零OS窗口输入。清理只走现有计划/白名单，不删源和唯一证据。任务/占用仍以共享日志为准。
'''
    md.atomic_write(p,md.crlf(stage)+md.crlf(rest),expected=raw)
    print(f'MAIN559 contract ready: {sha(C)}; reused 23 installed native asset identities, no Unreal/GPU run.')


if __name__=='__main__':
    main()
