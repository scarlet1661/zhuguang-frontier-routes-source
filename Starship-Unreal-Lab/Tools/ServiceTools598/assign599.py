"""An author-ready reuse stage; never ask for another copy/render of frozen art."""
from prepare import L,E,read,write,sha
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
old=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json';c=read(old)
ship={p['id']:p for p in read(L/'SourceData/ship.json')['parts']};bindings={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
rows=[];packages={}
for group,name in [('P1_centre_display_shell','staging-p1'),('P2_left_display_shell','staging-p2')]:
    for p in (q for q in c['referenceParts'] if q['group']==group):
        rel='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset'
        assert sha(L/rel)==p['nativeSha256'] and ship[p['id']]['matrix']==p['sourceTransform']
        b=bindings[p['id']];assert not b['mechanism'] and not b['collisionEnabled']
        rows.append(dict(p,currentNativeSHA256=sha(L/rel),currentRuntime=b,currentParent=ship[p['id']]['parent']))
    packages[name]=dict(path=str(A/name),manifestSHA256=sha(A/name/'manifest.json'),sumsSHA256=sha(A/name/'SHA256SUMS.txt'))
assert len(rows)==18
note=A/'staging-p1-notes-r1';packages[note.name]=dict(path=str(note),sumsSHA256=sha(note/'SHA256SUMS.txt'))
contract=dict(task='MAIN599',parentGoal='MAIN577',kind='Existing frozen art reuse map only; no resource authoring',
    originalContract=dict(path=str(old),sha256=sha(old)),packages=packages,parts=rows,
    main=dict(parts=c['groups']['P1_centre_display_shell'],package='staging-p1',goal='Central display housing, bevel/frame/handles/hood material hierarchy using existing candidate.'),
    backup=dict(parts=c['groups']['P2_left_display_shell'],package='staging-p2',goal='Independent left display housing; same reuse checks, no new scope.'),
    protected=c['protectedParts'],camera=c['camera'],
    currentEvidence='All18 native source files retain exact original-contract SHA; no newer native replacement. Current private selectors checked and do not target these IDs.',
    requirements=['Exact source/native/candidate3LOD references with SHA, source origin/parent transform, material and rollback map.',
        'Determine single usable EquipA texture source for P1+P2, UV partition compatibility and identical/different texture hashes; do not copy textures.',
        'Compare current console/native surrounding pieces with bake-time sources; report stale environment AO only if concrete changes affect it. No rebake.',
        'Screen planes/text/display rectangles/controls/collision protected; map screen visibility, original allowed handle fit and hood boundaries.',
        'Reuse P1 notes-r1 closed findings; no rerender, source generator run, package recreation or repeated full geometry checker.',
        'Stop after two maps; concrete incompatibilities report file/metric/expected value. No guessing runtime approval.'],
    forbidden=['Any frozen package edits','Unreal/Unity/save writes','New geometry/textures/MI','Reopen accepted console/glass/window/hull work','CPU images as native proof'],
    deliverable=str(A/'integration-main599'),minimalFiles=['replacement-map.json','README.md','handoff-main599.json','SHA256SUMS.txt'],flags=dict(installed=False,unrealVerified=False,gpuVerified=False))
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-reuse-main599.json';assert not p.exists();write(p,contract)
prompt='''先读ArtRequests顶部MAIN599、ART-FUT-DETAIL-02-reuse-main599.json、《玩家界面文案必读》和《美术资源与优化清单》。

主项复用staging-p1中央显示器part_00079–00087九件；备用独立复用staging-p2左侧显示器part_00112–00120九件。工程已核18件现装原生SHA等于基础契约原件，原点/装配保持。
在新integration-main599只交接入清单：逐件现装/候选三LOD路径SHA、父变换/原点/槽、私有绑定和回退。P1说明按notes-r1已关闭结论。查清EquipA两包版本与UV半区，指定唯一共用纹理来源；核现装邻件与旧AO烘焙关系，有具体过时阴影才报告，不重烘焙。屏面/文字/显示矩形/台面/碰撞/控件/玩法保护，列屏幕视线、把手贴合、罩边界的工程检查点。
不建模、不渲染、不运行生成器或重复完整几何检查，不复制冻结资源，不重开已通过内容。最小交付replacement-map.json、README、handoff-main599.json和SHA256SUMS。两组齐即停；不兼容只报具体文件/差异，不改源。工程负责原生与普通客户端验收，三个标记false。
'''
(E/'claude-main599.txt').write_bytes(prompt.encode())
block=f'''## MAIN599 · 驾驶舱中央与左显示器旧候选接入准备（Codex，2026-11-17）

已先在聊天告知并给完整提示词。MAIN595工具交付转MAIN598工程验收，阀轮无收益停止，不派返修。下一主项复用DETAIL02 P1中央显示器9件，备用复用P2左显示器9件；18件现装原生SHA仍等于基础契约原件，非重做已安装资产。目标是用已有壳体宽面/框/握把/遮光罩改善正常驾驶视距的设备层次，收益仍待普通客户端判断。

契约ART-FUT-DETAIL-02-reuse-main599.json（{sha(p)[:8]}）；作者新integration-main599只交18件源/候选三LOD/SHA/父变换/槽/绑定回退，图集A唯一来源与旧AO邻件兼容、屏面与文字保护表。P1 notes-r1已关闭结论沿用。不建模/重烘焙/重渲/复制冻结资源/重复全检；缺口报告文件和差异，两组齐即停。屏幕内容/台面/玻璃/碰撞/玩法不动。工程导入与两档实拍后才决定安装，作者标记false。

提示词ServiceTools598/claude-main599.txt；18件当前身份已写契约。MAIN577继续，个人档/Unity/冻结包保持。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(path,'## MAIN598 ·',block,identity='## MAIN599 ·')
print('MAIN599 ready:',sha(p))
