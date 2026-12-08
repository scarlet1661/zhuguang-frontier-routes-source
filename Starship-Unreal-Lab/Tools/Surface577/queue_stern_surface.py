"""Issue a bounded new tail-face sample; do not reopen completed panels."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
from diagnose import L, E, A, read, write, sha, ref
sys.path.insert(0, str(L/'Tools'))
from Workflow import shared_markdown as md

P = A/'ART-K01-01-exterior-refinement-v1'
B = P/'candidate-drive-material-p3/backup/centre-panel.json'
S = E/'large-panels/corrected/part_02484.fbx'
scope = read(B)
assert sha(S) == '5b48a588c36254a6d8f11be4d221d95d808a312b9159f7c3e597cbd4bef23896'
assert scope['panel']['faceSet']['sourcePolygons'] == list(range(2006,2166))
assert read(E/'drive-material/final-review.json')['decision'] == 'stop-no-install'
rock = A/'ART-WORLD-14-belt-environment-v1/candidate-surface-p2'
contract = L/'Docs/ArtContracts/ART-K01-01-stern-surface-main577.json'
assert not contract.exists()
sources = [S, B, E/'originals-drive-for-claude.json', E/'drive-material/final-review.json',
           L/'Content/Exterior408/Materials/M_K01_Surface.uasset',
           L/'Content/Wayfarer/Materials/Instances/MI_mat_0237.uasset',
           L/'SourceData/import-manifest.json', rock/'source/s6_texture.py',
           rock/'SHA256SUMS.txt']
images = [r for r in read(E/'originals-drive-for-claude.json')['images'] if r['state']=='drive-rear-before']
q = dict(task='MAIN577-stern-surface',parentGoal='MAIN577',status='author-ready',
    sources=[ref(p) for p in sources],
    target='At the existing rear whole-ship view, a restrained coated closure field and process edge band are readable as separate material zones. No invented machinery or giant blank bright patch.',
    role='Original continuous stern hull closure. Load-bearing/access-cover/radiator function has not been established and must not be invented.',
    sourcePart='part_02484',sourceTriangles=7443,sourceSlots=scope['panel']['partSlots'],
    faceSet=scope['panel']['faceSet'],camera=scope['camera'],baselines=images,
    baselineNote='Current ordinary r9 BEFORE is r8 ship geometry/materials. Rejected engine materials are not the baseline. Keep lighting/exposure/normal-size camera.',
    output=dict(root=str(P),source='source-stern-surface-p4',candidate='candidate-stern-surface-p4'),
    allowed=['Only selected 160 source faces may change UV0 and matching tangent/binormal data.',
             'Append one private material slot mat_k01stern after the existing five. Only the 160 faces change material assignment to it; all other face assignments stay exact.',
             'One private MI using /Game/Exterior408/Materials/M_K01_Surface; at most one 1024x1024 BC and one ORM atlas. No Normal or Emission.',
             '12–15 cm process border within the existing face boundary, quiet dark-grey coated field with restrained broad variation. Do not paint fake bevel shadows or highlights. A metal border is optional only if visually justified; no universal metal coating.'],
    protected=['Every geometry position, index winding, normal, UV1, node/pivot/bounds; total 7443 triangles unchanged.',
               'All nonselected UV0 corner values and five existing slots/order/MI, MAIN550 markings, both upper panels, shoulders, engines, doors and interiors.',
               'All shared textures/materials, collision, lights/exposure, gameplay, personal saves, Unity and frozen packages.'],
    textureSettings=dict(BaseColor='sRGB / Default BC1',ORM='linear / Masks, R AO G roughness B metallic',
                         MetallicScale=1,RoughnessScale=1,coatingMetallic=0),
    minimumDelivery=['Single FBX, source/candidate per-corner difference whitelist and original five plus new slot mapping.',
                     'BC/ORM, private binding and rollback instructions, editable source.',
                     'One rear 720p whole-ship CPU pair with equivalent baseline shader inputs; explicitly disclose any remaining native-shader approximation.',
                     'No magnified crop, pixel-change count or new dirt as substitute for normal-size benefit.'],
    acceptance=['Selected region is more legible at normal 720/1080 ordinary distance; no brighter overall ship, seams/mip bleed or noisy panel fill.',
                'Geometry and all unselected corners/slots remain unchanged; source winding fixes remain intact.',
                'Engineering isolated import/reopen and ordinary paired view required before install. No unrelated gameplay regression.'],
    backup=dict(task='Read-only P2 rock brush-mark source decomposition',source=str(rock/'source/s6_texture.py'),
        evidence=str(E/'revision/main-review.json'),
        minimum='Short JSON/MD table of source expressions, world-scale frequencies, height/slope amplitudes and the one Normal input to neutralize in an engineering diagnostic. Distinguish inference from measurement.',
        boundaries='No assets or texture edits, no rerender, no third rock version. Existing P2 remains rejected.'),
    attemptsMax=2,stop='Stop on no normal-distance benefit after at most two meaningful variants; do not reopen failed engine materials or previously accepted panels.',
    installed=False,unrealVerified=False,gpuVerified=False)
write(contract,q)
prompt='''先读 ArtRequests 最新 MAIN、《玩家界面文案必读》和《美术资源与优化清单》。机匣 candidate-drive-material-p3 原生绑定正确，但普通两档正常整船视距收益不足，停止不装、不做第三次；原图索引 Surface577/originals-drive-for-claude.json。

按 Docs/ArtContracts/ART-K01-01-stern-surface-main577.json 开始新主项：红隼船尾封闭面材料样段，source-stern-surface-p4 / candidate-stern-surface-p4。使用工程修正 part_02484.fbx，只限原多边形2006–2165共160面约10.65m²。几何、轮廓、法线、UV1、上部板面与标识保持；仅这160面UV0及切线、末尾追加一个私有槽mat_k01stern，原五槽和其它面归属不变。最多一套1024 BC/ORM和一个私有MI；无新法线图、碰撞或发光。

现有边界内做约12–15cm工艺边带，中央保留安静深灰涂装，以材料/粗糙度区分。没有散热器或检修盖的用途证据，不加假机械、螺丝或假凹槽/高光。原图用r9 before，它保留r8材质，不用被拒的机匣作为新基线。最小交付为FBX、贴图、逐面差异/绑定/回退表和同机位同曝光720p整船前后图。最多两次，无正常视距收益即停。

独立备用：只读分析WORLD14 candidate-surface-p2的s6_texture.py，列出高度/法线各分量的世界尺度、幅度和工程平法线对照应切的唯一Normal输入。只交简短表，分清推断与实测；不改图、不重渲、不出第三版母岩。

不改Unreal、Unity、存档、共享材质或冻结包，作者三个验证标记保持false。完整源SHA、保护面和验收标准见上述契约。
'''
(E/'claude-stern-surface.txt').write_bytes(prompt.encode('utf8'))
block='''MAIN577 工程补充 N577-23：机匣P3已完成普通r9 720/1080后斜四张前后实拍，原生路径/私有材质、机位/曝光、几何/碰撞/合成档保持均通过；目视仅弱明度变化，现装原来已有环带与防热色差，未达到正常整船视距的明显收益。停止、不安装、不追加第三次。完整候选、两次脚本失败及原生证据保留；三个生产源码/封包增量按前置SHA精确回退，新增观察器归档，七资产仍仅隔离宿主。桌面r8及快捷方式未变，个人档未访问。回执ART-K01-01-drive-material-main577-review.json，原图Surface577/originals-drive-for-claude.json。不是技术导入失败，不以CPU弱基线判通过。

MAIN577 工程补充 N577-24：已先在聊天给完整主备提示词并落盘ART-K01-01-stern-surface-main577.json。新范围仅part_02484尾部封闭面的160面（2006–2165，10.65m²）UV/材料，允许追加末尾私有槽，原五槽和其余面保持、零增面；不重开已验上部板面或失败机匣。主项工艺边带/安静深灰场，最多1024 BC/ORM和一MI，两试无正常收益即停。备用只读分解母岩P2法线源码，工程将做未曾执行的单输入平法线诊断；不发第三次岩石制作。源/原图/停止边界齐全，可直接开工。整体质感目标仍active。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-23：')
p=L/'Docs/ArtRequests.md';raw=p.read_bytes()
start=raw.index('**当前有效状态（N577-21'.encode());end=raw.index(b'\r\n\r\n',start)
header='**当前有效状态（N577-24，2026-11-16）**：桌面MAIN577 r8保持。机匣P3原生与两档实拍完成，正常视距收益不足，停止不装；r9候选生产绑定已精确撤回。Claude新主项为尾部封闭面160面材料样段，备用只读母岩P2法线来源，完整契约已落盘。整体质感目标未完成。下方旧记录按时序保留。'
md.atomic_write(p,raw[:start]+md.crlf(header)+raw[end:],expected=raw)
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes()
old='作者最多两试 |'.encode();assert raw.count(old)==1
new='作者两试和普通两档实拍完成，收益不足停止不装；桌面r8保持。N577-24新范围为尾部封闭面160面UV/材料样段（零增面），原五槽与已验上部板面保护；备用只读母岩法线分解 |'.encode()
md.atomic_write(p,raw.replace(old,new,1),expected=raw)
print(dict(contract=ref(contract),prompt=str(E/'claude-stern-surface.txt'),authorReady=True))
