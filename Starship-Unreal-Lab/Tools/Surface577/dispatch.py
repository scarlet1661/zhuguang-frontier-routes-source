"""Lock MAIN577 sources and publish the already-announced Claude scope once."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(L / 'Tools/Workflow'))
import shared_markdown as md
from diagnose import A, BASE, E, PACKAGE, read, ref, sha, write

CONTRACT = L / 'Docs/ArtContracts/ART-WORLD-14-surface-readability-main577.json'
TITLE = '## MAIN577 · 正常视距去除橡皮泥感：母岩断裂与设备接合样段（Codex，2026-11-15）'


def main():
    assert not CONTRACT.exists(), 'Do not replace an issued contract; review a revision explicitly.'
    assert not (E / 'dispatch.json').exists()
    # These are frozen art and engine-owned synthetic evidence, never personal saves.
    mother = PACKAGE / 'fbx/SM_W14_MotherRock.fbx'
    worksite = A / 'ART-WORLD-11-belt-mine-worksite-v1/candidate-main-p0'
    old_rocks = A / 'ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0'
    assert sha(PACKAGE / 'SHA256SUMS.txt') == '152994cae36f92f7e1198b68451292bda4b1f4d1814d6bf6fbc5a9c2eb5cc467'
    fixed = {
        mother: '4ddf9133f6f76f7835e820ba371a47283d08b53734d5a83412895f7a47ab736b',
        worksite / 'fbx/SM_W04_Mine_Conveyor.fbx': '2268061c6495bf9b5df4e2518492fc218091af9d43916efa5c5e131dd18c6ae2',
        worksite / 'fbx/SM_W04_Mine_Crusher.fbx': '45369ac22feb9bd938f54973712e26baa90a4259c117b061aca5dc55612fa1c4',
    }
    for p, expected in fixed.items():
        assert sha(p) == expected, str(p)
    source_files = list(fixed) + [PACKAGE / 'SHA256SUMS.txt', PACKAGE / 'source/f4_build.py',
        PACKAGE / 'reports/build-report.json', BASE / 'originals-for-claude.json',
        BASE / 'runtime-pad.json', L / 'Automation/Evidence/Environment571/protection.json',
        L / 'Content/World428/Data/assembly.json', L / 'Content/World428/Data/environment571.json',
        L / 'Content/World428/Foundation574/Meshes/SM_W14_MotherRock.uasset',
        L / 'Docs/ArtContracts/ART-WORLD-14-mother-rock-main576-review.json',
        E / 'surface-diagnosis.json', E / 'views.json']
    for folder, stem in ((old_rocks, 'T_W13_BeltRock'), (worksite, 'T_W11_MineWorksite')):
        source_files += [folder / f'textures/{stem}_{suffix}.png' for suffix in ('BC', 'N', 'ORM')]
    for name, folder in [('MI_W13_RockMass', 'Finish568'), ('MI_W11_CutFace', 'Finish563'),
                         ('MI_W11_MineShell', 'Finish563'), ('MI_W11_MineFrame', 'Finish563')]:
        source_files.append(L / f'Content/World428/{folder}/{name}.uasset')
    sources = [ref(p) for p in source_files]
    materials = {
        'rock': '/Game/World428/Finish568/MI_W13_RockMass',
        'cut': '/Game/World428/Finish563/MI_W11_CutFace',
        'shell': '/Game/World428/Finish563/MI_W11_MineShell',
        'frame': '/Game/World428/Finish563/MI_W11_MineFrame',
        'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'}
    c = dict(task='MAIN577', parentGoal='MAIN577', status='author-ready; new candidate not yet received',
        request='保留现有船体轮廓，优先改变正常游玩观感；六方向目标分阶段完成，不以派工或CPU检查替代最终验收。',
        baseline=dict(release='MAIN576 r3', clientSHA256='45ed8c631736856215a6d29148b5adaed3f214e7df90d91b6ed5ca920b2939a3',
                      oldGoal='MAIN571完整构图已完成；本轮按用户新反馈做表面与结构观感，不重开已验岩带布局。'),
        sources=sources, materials=materials,
        main=dict(target='母岩面向实际+X进近的一整面、同一正常靠泊视野的自然/切削表面层次',
            output=dict(root=str(PACKAGE.parent), source='source-surface-p1', candidate='candidate-surface-p1'),
            mesh=ref(mother), installedAsset='/Game/World428/Foundation574/Meshes/SM_W14_MotherRock',
            row='belt_mine/foundation574/rock00',
            geometry=dict(allowed='自然岩壳朝+X半面的断层、断口和局部错台；在原母岩体量内向内细化，整体包围盒不得外扩。',
                protected='原切削台地/进近槽的几何、设备和平台接触区域、既有岩体的列明埋接区域、原点/装配变换保持。不是全母岩重新生成。',
                changeDomain='先在源三角编号上列改动域：天然slot0且面全部在X>=0的区域；共享边界点锁定，不牵动未列面。需要跨界才能闭合时先报告具体源面，不自行扩大。',
                outside='范围外三角角点逐点相同；不限制全件UV0改为同一米制铺展。法线可为新断层切分，保持平滑岩面内连续，不能把所有三角硬化冒充断裂。',
                budget=dict(meshesMax=1, lod0TrianglesMax=16000, slotsMax=2),
                collision='新几何需原生query及保护体增量核对，原碰撞不改；不可用NoCollision绕过净空。'),
            surface=dict(problem='自然岩面624x312图集域覆盖数百米，源面较模糊方向面积加权中位数约0.57px/m；与16m铺展切面约128px/m差距大。此为源纹理密度，不是屏幕mip测量。',
                allowed='允许一套可平铺BC/DirectX N/ORM，每图<=2048，私有MI<=2，复用原两槽；源纹理先查复用。BC sRGB、N不翻绿、ORM线性。',
                scale='以米记录各层实际尺度，用正常机位确定断层/切痕宽度；不再把小图集岛拉满整个母岩。自然与人工切面同尺度逻辑，不硬性追求同一纹理密度。',
                restrictions='不得把固定阴影/AO黑三角烘焙进BC；不得均匀加噪点、8K贴图或改变共享MI。母材质参数按现有接口，新增宏观变化如确需单列最小接法与成本，工程决定。',
                memory='交BC1/BC5/Masks完整mip显存估算；工程复用贴图时不重复导入。')),
        backup=dict(target='北侧破碎机—输送机可见连接、底座与结构分层，独立交付不依赖母岩完成',
            output=dict(root=str(A / 'ART-WORLD-11-belt-mine-worksite-v1'),
                        source='source-connections-p1', candidate='candidate-connections-p1'),
            parts=[dict(row='belt_mine/001', name='SM_W04_Mine_Conveyor', source=ref(worksite / 'fbx/SM_W04_Mine_Conveyor.fbx'),
                        installedAsset='/Game/World428/Finish563/Meshes/SM_W04_Mine_Conveyor', triangles=140),
                   dict(row='belt_mine/002', name='SM_W04_Mine_Crusher', source=ref(worksite / 'fbx/SM_W04_Mine_Crusher.fbx'),
                        installedAsset='/Game/World428/Finish563/Meshes/SM_W04_Mine_Crusher', triangles=384)],
            allowed='在各自原实体包络内细化可见底座、法兰、罩壳、承重架的接合，保持整机轮廓、工作面、原点和装配。小螺丝不作为主要收益。',
            limits=dict(extraTrianglesTotalMax=1500, newTextures=0, privateMaterialInstancesMax=2, slotsPerMeshMax=2),
            materialBinding=dict(MI_W04_GreyStructure=materials['shell'], MI_W04_GreyDark=materials['frame']),
            query='仅替换Finish563视觉层；保留旧query组件。装载门架、吊架、矿箱、平台、其它旧件不改。'),
        views=ref(E / 'views.json'),
        inheritedProtection=[ref(L / 'Automation/Evidence/Environment571/protection.json'), ref(BASE / 'runtime-pad.json')],
        engineering=dict(reuse='MAIN576原生槽位/输入约定/未变航路与既有DF阴影根因直接复用；新几何不假定500cm偏置仍最佳，只按新实拍检查新增阴影。',
            nativeImport='沿用原单位/轴向/节点变换，Import Normals；不建共享材质；隔离路径 /Game/World428/Surface577/。有收益才替换正式引用。',
            acceptance=['普通客户端相同相机/灯光/曝光，720/1080不放大也能辨断裂与切削；不能仅改变平均亮度。',
                        '备用同泊位视距可辨机壳、底座和架体接合；被遮挡或只有微小螺丝变化不算通过。',
                        '只核新面/材质的法线、UV接缝、mip重复、深度阴影和净空，未改变的玩法不全量回归。',
                        '按已记录near/berth各两档前后共8图复用同一批取景；只有无法判断的具体问题才补视角。',
                        '短帧时与资产开销有实测增量，不把面数/检查数作为画面合格依据；通过后更新桌面与保留回退。']),
        delivery=['编辑源、仅改件FBX、贴图与物理尺度、逐槽绑定、变更面域及未改区域身份。',
                  '最小替换/复用/回退表、预算与显存、原相机CPU前后图和限制；主备分目录可独立停。',
                  '沿用现有检查器，只增加真实新风险，不重跑未变的旧包验收，不写工程或冻结包。'],
        stops=dict(attemptsPerItemMax=2, mainCpuPairs720Max=2, backupCpuPairs720Max=1, longRender=False,
                   condition='正常视距无收益、需要破坏受保护轮廓/功能净空、或达预算仍无效时停止并列具体原因；不为保持忙碌重复出包。'),
        excluded=['本批不做红隼全船或新增舰型。', '本批不装中央泊位短支座，保留3.17–3.85m历史间隙观察，列入后续结构阶段。',
                  '不调整光照/曝光/相机/航路/碰撞规则/玩法/存档。个人档不访问；Unity、作者冻结包保持。',
                  'N374-01仅随下一次实际UI11交付；UI19仍待工程接入，不催重复样板。'],
        installed=False, unrealVerified=False, gpuVerified=False)
    write(CONTRACT, c)
    prompt = f'''# MAIN577 给 Claude：母岩断裂与设备接合样段

先读 ArtRequests 最新 MAIN、《玩家界面文案必读》、《美术资源与优化清单》及 `{CONTRACT.name}`。
契约 SHA256：{sha(CONTRACT)}。完整来源 SHA、范围、预算、材料路径和保护体在契约内。

主项在 WORLD14/source-surface-p1、candidate-surface-p1：以已装 MAIN576 的 MotherRock 为源，改善正常 +X 进近可见的一整面。保持总体体量、切削台地、进近槽和平台/原岩接合；只在获准天然岩面内部做断裂、错台、硬软面转折。整件最多 16000 三角、两槽。按源面编号列改动域，边界和域外角点不动。

允许一套 <=2048 可平铺 BC/DirectX N/ORM 与最多两个私有实例；记录米制尺度。不要再用624×312旧图集小块覆盖数百米，也不要只加脏点、裂纹贴纸或放大纹理。自然岩和切削面应能在正常视距分辨。新贴图优先复用现有来源，不能修改共享材质。MAIN576 的 DF 黑三角已由工程修复，不烘焙进资源。

独立备用在 WORLD11/source-connections-p1、candidate-connections-p1：只细化 belt_mine/001 输送机和 /002 破碎机的可见底座、罩壳、法兰与承重架接合。现装视觉源是 Finish563，不是旧 Placed；完整源件 SHA 见契约。保留整机轮廓/位置和旧查询碰撞；总增面 <=1500，复用 MineShell/MineFrame 和旧贴图，零新贴图、最多两个私有实例。

直接使用 Surface577/views.json 中近进近与靠泊的完整相机基向量、太阳和曝光，原图只读引用。主项最多两组720 CPU前后对照，备用一组，各最多两次尝试，不做长片。没有正常视距收益就停，写明具体限制。交编辑源、仅改件、绑定、变更面域、复用/回退和预算；CPU图不称实机通过，不改游戏、Unity、存档或冻结包。

工程负责隔离原生导入、普通720/1080同位对照和桌面更新；作者交付后无需为未变内容重渲或重包。红隼硬表面及中央泊位短支座另阶段，不在这批同时展开。
'''
    (E / 'claude-prompt.md').write_bytes(prompt.encode())
    block = f'''{TITLE}

用户已将六方向设为目标：岩体中尺度断裂、米制纹理、船体硬表面、材料区分、连接/人尺度、照明反射。先做砾环完整可见样段，再按实拍推进红隼与必要连接；首批派工或CPU检查不等于总目标完成。桌面MAIN576保持，原MAIN571区域构图阶段已完成。

已先在聊天给Claude完整主备提示词。主项WORLD14/source-surface-p1 → candidate-surface-p1，母岩+X自然面在原体量内细化，台地/槽/接点/未列面保持，最多16000三角/两槽；允许一套<=2048 BC/N/ORM、两个私有MI，米制铺展。备用WORLD11/source-connections-p1 → candidate-connections-p1，belt_mine/001输送机与002破碎机接合，保轮廓/旧query，增面<=1500、零新图、最多两个私有MI。契约{CONTRACT.name}（{sha(CONTRACT)[:8]}）；可复制提示词Surface577/claude-prompt.md。

工程独立源面测量：自然岩图集域624×312，较模糊方向面积加权中位数约0.57源像素/米；切面约128。自然侧壁仅四层深部环，整体平滑法线不能代替断裂平面。报告Surface577/surface-diagnosis.json；不是屏幕/mip实测。MAIN576已修复的DF黑斑不重验、不烘焙。Surface577/views.json直接引用两档原生near/berth四张原图、完整相机与太阳，避免作者再强制朝向。

每主备最多两次尝试，CPU主两组/备一组，不长渲。工程只验新增风险、普通两档同位对照有明显收益才安装并更新桌面。母岩新候选尚未收到；中央泊位3.17–3.85m短支座间隙列后续，不以遮住算接触。个人档不访问，Unity/冻结包/既有已验成果保持；本轮不封包、不改正式游戏资源。
'''
    md.insert_before(L / 'Docs/ArtRequests.md', '## MAIN576 ·', block, identity=TITLE)
    md.insert_before(A.parents[1] / 'docs/并行开发.md', '## MAIN576 ·', block, identity=TITLE)
    checklist = L / 'Docs/美术资源与优化清单.md'
    raw = checklist.read_bytes()
    assert raw == md.crlf(raw)
    anchor = '## 已完成阶段 · MAIN568'.encode()
    assert raw.count(anchor) == 1
    prefix = '''## 当前长期目标 · MAIN577 正常视距的结构与材料质感（用户确认，2026-11-15）

目标：在既有轮廓与玩法下，正常游玩不放大也能分清岩石、漆面金属、裸金属、橡胶与玻璃，设备有可信连接，岩体有断裂与切削层次。固定普通720/1080同机位、同曝光对照，效果通过后更新桌面；派工/面数/CPU报告不等于目标完成。

| 顺序 | 阶段范围 | 完成条件与状态 |
|---|---|---|
| 1 | 母岩迎进近面及自然/切削纹理尺度；备用北侧破碎机—输送机接合 | MAIN577契约已发，源码密度与相机已独立盘点，待作者新候选；原台地、通道、轮廓与旧query保护 |
| 2 | 红隼正常游玩可见硬表面及材料层次 | 下一批再依据整船实拍划完整样段，保外轮廓；不重复已过部件、不堆不可见螺丝 |
| 3 | 必要支承与人尺度接点 | 只补实拍可见的连接缺失；包括中央泊位与母岩3.17–3.85m间隙的真实短支座，不能以遮挡代替接触 |
| 4 | 光照/反射与连续游玩收口 | 先区分材质、法线与渲染问题；不靠增曝光、均匀高光或加雾掩盖模型；只复测新风险，合格后桌面发布 |

六方向均保留：岩体形状、纹理尺度、硬表面、材料区分、连接/尺度、照明反射。第一批主备与明确来源/预算见 ArtContracts/ART-WORLD-14-surface-readability-main577.json；提示词已先在聊天给出并存 Surface577/claude-prompt.md。母岩允许一套<=2048可平铺PBR和最多16000三角；备用两设备增面<=1500、零新图。每项两次有依据尝试，无正常视距收益停止，不扩为全港重建。

MAIN576原生太阳/相机/四张普通near/berth图只读复用。自然岩旧图集624×312覆盖数百米，面积加权较模糊方向约0.57源像素/米；切面约128，此项源密度测量不代表屏幕观感通过。已经修好的母岩距离场黑斑沿用证据，不重复GPU诊断；新几何的阴影仍按增量验收。保存个人档、Unity、冻结包和回退，不访问个人存档，不为本轮文档/CPU工具封包。

## 已完成阶段 · MAIN571 砾环区域依托与层次（MAIN576发布，2026-11-15）

61块中远景岩带及9920三角大型母岩已安装。MAIN576普通两档自然航路和12张前后原图通过，近进近读成岩上基地、靠泊由虚空变为岩面；原岩群、设备、泊位、路线保持。主目标的区域构图完成，不代表所有底部接合和任意视角完工。MAIN572细梁不独立发布；中央泊位短支座缺口转MAIN577第三阶段。桌面当前MAIN576 r3，UI19星图已登记待工程接入，不催作者重包。

'''
    before_prefix = raw[:raw.index(anchor)]
    # Keep the exact previous prefix as small audit evidence, no whole-log copy.
    (E / 'checklist-before-prefix.md').write_bytes(before_prefix)
    md.atomic_write(checklist, md.crlf(prefix) + raw[raw.index(anchor):], expected=raw)
    write(E / 'dispatch.json', dict(task='MAIN577', contract=ref(CONTRACT), prompt=ref(E / 'claude-prompt.md'),
        sourceIdentities=len(sources), sharedEntries=[str(L / 'Docs/ArtRequests.md'), str(A.parents[1] / 'docs/并行开发.md')],
        sourceIdentityVerified=True, candidateReceived=False, releaseChanged=False,
        checks='Read-only source identities and analytic UV-density checks only; no new native/GPU run.',
        next='Claude主备候选制作；工程收到后仅验新增几何/材质风险及普通同位观感。'))
    print(json.dumps({'contractSHA256': sha(CONTRACT), 'sources': len(sources), 'dispatch': str(E / 'dispatch.json')}))


if __name__ == '__main__':
    main()
