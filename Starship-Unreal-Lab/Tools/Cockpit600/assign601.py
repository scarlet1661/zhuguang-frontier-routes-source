"""Give the author only the missing current integration delta, not repeated art work."""
from prepare import L,E,read,write,sha
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
A=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1'
old=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-equipment.json';c=read(old)
addendum=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-p34-addendum.json'
ship={p['id']:p for p in read(L/'SourceData/ship.json')['parts']};bindings={p['actor']:p for p in read(L/'SourceData/runtime-bindings.json')['actors']}
hidden=['part_00135','part_00136','part_00137'];rows=[];packages={}
for group,name in [('P3_control_modules','staging-p3'),('P4_insert_and_connection_surfaces','staging-p4')]:
    for p in (q for q in c['referenceParts'] if q['group']==group and q['id'] not in hidden):
        rel='Content/'+p['nativeAsset'].removeprefix('/Game/')+'.uasset'
        assert sha(L/rel)==p['nativeSha256'] and ship[p['id']]['matrix']==p['sourceTransform']
        b=bindings[p['id']];assert not b['mechanism'] and not b['collisionEnabled']
        rows.append(dict(p,currentNativeSHA256=sha(L/rel),currentRuntime=b,currentParent=ship[p['id']]['parent']))
    packages[name]=dict(path=str(A/name),manifestSHA256=sha(A/name/'manifest.json'),sumsSHA256=sha(A/name/'SHA256SUMS.txt'))
assert len(rows)==19
proof=[]
for n in ('cpu-review.json','native-buffer-review.json','review.json'):
    p=L/'Automation/Evidence/CockpitBatches-20261028'/n;proof.append(dict(path=str(p),sha256=sha(p)))
contract=dict(task='MAIN601',parentGoal='MAIN577',kind='Reuse delta map; no new art or renders',originalContract=dict(path=str(old),sha256=sha(old)),addendum=dict(path=str(addendum),sha256=sha(addendum)),packages=packages,parts=rows,
    main=dict(package='staging-p3',parts=[p['id'] for p in rows if p['group']=='P3_control_modules'],goal='Existing stick, throttle, controls and keys distinguish painted, rubber and metal surfaces at normal seated distance.'),
    backup=dict(package='staging-p4',parts=c['groups']['P4_insert_and_connection_surfaces'],goal='Independent three insert surfaces; must not be assumed prerequisite for the controls.'),
    protected=dict(original=c['protectedParts'],hiddenOriginalRings=hidden,acceptedDisplayParts=read(E/'cpu.json')['parts'],displayReview=dict(path=str(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json'),sha256=sha(L/'Docs/ArtContracts/ART-FUT-DETAIL-02-cockpit-main600-review.json'))),camera=c['camera'],
    ordinaryViews=dict(path=str(E/'originals-for-claude.json'),sha256=sha(E/'originals-for-claude.json')),priorEvidence=proof,
    requirements=['Use existing per-part source/candidate three-LOD references, material slots, pivots/parent transforms and rollback; add only current deltas.',
        'Specify the unique EquipB atlas source and verify P3/P4 sharing; do not copy textures or rebuild maps.',
        'Check runtime movement/extra component binding, throttle crossbar support and authorised boot-skirt exception against current installation.',
        'Evaluate existing AO with MAIN600 display shells and unchanged original console; report concrete incompatible dependency, no rebake.',
        'Separate P4 optional benefit and dependencies from P3. Reuse original accepted geometry and MAIN204 closed decisions by SHA.',
        'Old 4m/8m dynamic LOD distance proof failed; do not claim full acceptance or ask to rerun unchanged complete suites.',
        'Stop when both maps are delivered, or report exact file/metric/expected decision if blocked.'],
    forbidden=['Any frozen edits/copies','New geometry/textures/MI/renders/bakes','Unreal/Unity/save writes','Reopen accepted MAIN600 shells, screen text, console primary shell, glass, collision or gameplay'],
    deliverable=str(A/'integration-main601'),minimalFiles=['replacement-map.json','README.md','handoff-main601.json','SHA256SUMS.txt'],flags=dict(installed=False,unrealVerified=False,gpuVerified=False))
p=L/'Docs/ArtContracts/ART-FUT-DETAIL-02-controls-reuse-main601.json';assert not p.exists();write(p,contract)
prompt='''先读ArtRequests MAIN601、ART-FUT-DETAIL-02-controls-reuse-main601.json、《玩家界面文案必读》和《美术资源与优化清单》，以及Cockpit600/originals-for-claude.json。
主项复用DETAIL02 staging-p3的16件摇杆、油门和按键；备用独立核对staging-p4三块嵌板。part_00135/136/137三片隐藏护套环保持原件。工程已核19件原生SHA/变换与基础契约一致。
新integration-main601只交当前接入差异：源件→候选三LOD、原点/父变换/槽、EquipB图集唯一来源、私有绑定及回退；复用MAIN204/206已通过几何证据，不重跑全检。重点油门横档承托、护套裙边授权例外、已装MAIN600显示器与旧AO关系、运行时额外运动绑定。P4收益与依赖独立，不预设主项必装。
保护屏面文字、台面主壳、已装显示器、碰撞、玩法、存档、Unity与冻结包。不建模、不烘焙、不渲染、不复制资源。遇不兼容只报文件/差异/工程决定；两组齐即停止。旧动态LOD距离测试未过，勿称已验。最小交付replacement-map.json、README、handoff-main601.json及SHA256SUMS，三个作者标记false。
'''
(E/'claude-main601.txt').write_bytes(prompt.encode())
block=f'''## MAIN601 · 驾驶舱操纵器与嵌板既有资源接入差异（Codex，2026-11-17）

已先在聊天说明并给完整提示词。主项DETAIL02 P3操纵器/油门/按键16件，备用P4嵌板3件；19件现装原生SHA和变换仍等于基础契约原件，EquipB未安装。正常MAIN600左看/低头实拍可见原操纵器仍圆钝同质，准备复用既有资源；不是重做已装显示器。隐藏护套环135/136/137保持。

契约ART-FUT-DETAIL-02-controls-reuse-main601.json（{sha(p)[:8]}）。只交integration-main601接入差异清单：三LOD/SHA/原点/槽/父变换/私有绑定回退、EquipB唯一来源、承托/裙边授权例外、当前运动绑定与MAIN600邻件AO。P4独立列收益依赖；复用MAIN204/206几何证据，旧动态距离失败不冒称通过。不建模/渲染/重烘焙/复制冻结件/反复全检。两组齐即停，具体冲突报文件与差异，工程原生和实拍再定安装。

屏面、文字、台面主壳、玻璃、已验显示器、碰撞、玩法、存档、Unity均保护。原图Cockpit600/originals-for-claude.json；完整提示词Cockpit600/claude-main601.txt。作者三个标记false。

'''
for path in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(path,'## MAIN600 ·',block,identity='## MAIN601 ·')
print('MAIN601 author scope ready:',sha(p))
