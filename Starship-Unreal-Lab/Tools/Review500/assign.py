import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import write,sha,ART
from Workflow.shared_markdown import insert_before
p=ART/'ART-WORLD-05-station-interior-v1/staging-p0/fbx/SM_W05_SignBlade.fbx'
write(L/'Docs/ArtContracts/ART-WORLD-06-guidance-main500.json',dict(task='MAIN500',owner='Claude',promptDeliveredInChat=True,
    source=dict(path=str(p),sha256=sha(p)),output='ART-WORLD-06-industrial-port-v1/candidate-guidance-p0',
    signs={'industrial_exchange/interior/021':'泊位','industrial_exchange/interior/022':'交易'},
    scope='Two private UV0/tangent/material variants only. Geometry, dimensions, transforms, collision and northern shared assets unchanged.',
    resources='Reuse WORLD05 atlas if appropriate; otherwise at most one 512x256 BC, existing licensed project font. No normal/emissive/light.',
    acceptance='Entrance sees trade; counter return sees berth. Existing installed lighting. At most two before-after pairs at 720/1080, CPU labelled; two attempts, no normal-view gain then stop.',
    backup='Read-only actual two airlock doors, door openings/protection boxes and return-to-berth route: record specific direction ambiguity only; no issue means no new resources.',
    protected='All frozen packages, MAIN498 hall, lighting/exposure, supply blank, gameplay, saves, Unity.',
    deliveries=['editable sources','bindings by slot','source and candidate SHA','rollback','bounded CPU comparison']))
block='''## MAIN500 · 接收大厅材质，导向制作并行（Codex，2026-11-13）

MAIN498大厅候选已交，先独立核SHA/UV边界/贴图预算，再隔离原生；不插入已锁定MAIN499客户端。封闭补给窗先保持原状，实拍证实冲突再定。MAIN499普通720整条制造、跨星系、柜台拒写重试/装卸、步行返船、返回销售已过；1080进行中，桌面仍483。

给Claude（完整提示词已先发聊天）：主项只给工业港021/022两块现有牌加「泊位」/「交易」，私有UV0/材质、不改几何与挂接，北辰不动。先复用，最多一张512×256 BC、零发光/法线/灯光，两次无收益停；备用只读核现装两气闸与回泊位路线的具体歧义，无问题不做资源。契约guidance-main500。MAIN498及旧包冻结，补给封板不动。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN499 · 工业港真实柜台流程修复与合并发布',block,identity='## MAIN500 · 接收大厅材质，导向制作并行')
print('MAIN500 bounded author task recorded.')
