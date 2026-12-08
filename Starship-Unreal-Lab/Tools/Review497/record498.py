import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,ART
from Workflow.shared_markdown import insert_before
base=ART/'ART-WORLD-05-station-interior-v1'
sources=[base/'candidate-material-p1/fbx/SM_W05_Floor_Interior.fbx',base/'staging-p0/fbx/SM_W05_Hall_Walls.fbx']
write(L/'Docs/ArtContracts/ART-WORLD-06-hall-main498.json',dict(task='MAIN498',owner='Claude',promptDeliveredInChat=True,
    main=dict(output='ART-WORLD-06-industrial-port-v1/candidate-hall-material-p0',sources={str(p.relative_to(L.parent)):sha(p) for p in sources},
      instances=['industrial_exchange/interior/001','industrial_exchange/interior/006'],scope='UV0/tangents and private materials only; geometry/normals/pivot/slots/collision/doors/windows unchanged, no north-star edits.',
      target='Distinguish low-gloss floor, wall panels and structural frame from hall entry and counter standing distance; consistent MAIN495/497 industrial palette, limited ochre.',
      limits=dict(attempts=2,newTexturesMax=2,resolutionMax=1024,allowed=['BC','ORM'],newNormal=False,newEmission=False,lightsChanged=False,cpuPairsMax=2,gpu=False,longClips=False),
      reuse='Frozen industrial atlas first; no new texture unless existing atlas cannot serve the visible floor/wall purpose.',
      stop='No visible normal-view gain after two attempts: archive, do not brighten/exaggerate wear or alter geometry.',
      deliver=['private FBX','editable source','non-UV identity','bindings and rollback','memory delta','at most two CPU before-after pairs']),
    backup=dict(scope='Read-only existing industrial signage on interior/021,022 and closed supply window; record actual text/graphic, source and direction. Trade-only services. Only identify concrete wrong directions; no new signs/UI before review.',noIssue='No change required; do not produce assets.'),
    correction=dict(main497P1P2='Instrument225 lines73/78 are local-berth-only; interstellar Segment=quantum and no berth guide. No production defect, merge this correction into next handoff, no repackage.'),
    protected='Frozen packages, shared materials, north interior, formal Unreal/Unity/saves untouched.',flags=dict(installed=False,unrealVerified=False,gpuVerified=False)))
block='''## MAIN498 · MAIN497 增量验收与大厅样段（Codex，2026-11-13）

MAIN497两包41文件SHA独立一致；两柜台仅UV0/切线四数组变化，适配器五组独立输入通过。CPU柜体配色收益可见，原生/GPU待验。P1/P2为作者分支误判：LocalBerth须approach+有效berth引导，跨星系quantum不进入；不改代码、不重包。

MAIN496独立站内根/仅交易/两门胶囊通行/上下文碰撞与北辰补给保护，以及跨星系显式字段与核心预览资产，定向原生16项通过。脚本save_叶名错误已修，失败留存，宿主已恢复。普通MAIN497候选正在封包，桌面/编辑器仍483。MAIN497柜台交付晚于本次封包启动，先只读接收，不中途改锁定输入。

给Claude（完整提示词已先发聊天）：主项工业港大厅Floor_Interior/Hall_Walls两件私有材质，仅UV0/切线，保护轮廓/门窗/碰撞/灯光/北辰；先复用图集，至多一套1024 BC/ORM，两组CPU前后图/两次尝试，无收益即停。备用只读核interior/021/022与封闭补给窗现有导向，无问题不改。契约hall-main498。N374-01仍随实际UI11。个人档/Unity/冻结包保留。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN497 · 工业港观察窗与站内接线',block,identity='## MAIN498 · MAIN497 增量验收与大厅样段')
p=L/'Docs/美术资源与优化清单.md'
insert_before(p,'MAIN496：已恢复；','MAIN498：工业港窗口/独立站内定向原生已过，普通客户端待实拍；MAIN497柜台及显式字段CPU增量通过，原生/GPU待验。Claude依hall-main498做大厅地面与墙板完整样段，备用只读核现有导向；先复用、最多1024 BC/ORM，不改几何/灯光/碰撞/北辰，两次无收益即停。\n\n',identity='MAIN498：工业港窗口/独立站内定向原生已过')
print('MAIN498 recorded after user-facing prompt.')
