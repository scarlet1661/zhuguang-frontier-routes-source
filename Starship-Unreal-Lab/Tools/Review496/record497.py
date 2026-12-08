import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,E,ART
from Workflow.shared_markdown import insert_before
base=ART/'ART-WORLD-05-station-interior-v1/candidate-service-p1/fbx'
write(L/'Docs/ArtContracts/ART-WORLD-06-counter-main497.json',dict(task='MAIN497',owner='Claude',promptDeliveredInChat=True,
    main=dict(output='ART-WORLD-06-industrial-port-v1/candidate-counter-material-p0',
      sources={str(p.relative_to(L.parent)):sha(p) for p in [base/'SM_W05_Counter.fbx',base/'SM_W05_CounterBackboard.fbx']},
      scope='Industrial trade counter only. UV0/tangent and private materials, unchanged geometry/pivot/normals/slots/collision. Preserve outer_hub.',
      target='Distinguish working top, cabinet and backboard at standing trade distance; reuse frozen industrial palette.',
      limits=dict(attempts=2,texturesMax=2,resolutionMax=1024,allowed=['BC','ORM'],gpu=False,longClips=False),
      stop='If no normal-view improvement after two attempts, stop; no brightness/exposure, extra grime or geometry workaround.',
      deliver=['private FBX only if UV changes','editable source','binding/rollback','non-UV identity','memory','one CPU before/after pair']),
    backup=dict(output='ART-UI-14-quantum-chain-v1/work-interstellar-p1',
      fields=['FSnapshot.Interstellar','FSnapshot.CanCancelInterstellar','FSnapshot.InterstellarResumeRequired'],
      scope='Read explicit snapshot booleans instead of Message parsing; X label 取消跃迁 only when cancellable; C continue only on resume-required. Eta read-only, cross-system distance —. Preserve ordinary quantum behavior, missing fields hidden.',
      tests='Changed pure branches plus at most one representative image per resolution; no unchanged screenshots repeated.'),
    protected='MAIN495/496 and all other frozen packages, shared materials, formal Unreal/Unity/saves untouched; clean own regenerable duplicates only.',
    flags=dict(installed=False,unrealVerified=False,gpuVerified=False)))
block='''## MAIN497 · 工业港观察窗与站内接线（Codex，2026-11-13）

MAIN495五包128文件已核；18原生资产导入/重开通过，记录Review496/native-r3。原生工具三处错误均已定位修正并保留失败：UE5.8材质setter无条件返回false，改核实际参数；BodySetup须get_editor_property；连接件按实际使用槽绑定，空槽原生会剔除。作者包无对应返修。

MAIN496开窗增量已收，独立原生验收进行中。采用工业港独立站内根、原两气闸门、仅交易点；高度沿当前船体泊位基准，不向工业港开放补给/船坞/制造。MAIN496七项工程源码接线尚未编译或发布，桌面/编辑器仍483；后续验新增字段、模型预览、私有外观与通行，未变经济/存档复用证据。

给Claude（已先发完整提示词）：MAIN497主项仅工业港Counter/CounterBackboard私有材质样段，几何取WORLD05 candidate-service-p1，最多一套1024 BC/ORM、两次尝试；不改几何/灯光/碰撞/共享资产。备用UI14显式读取FSnapshot三字段，去Message推断、X取消跃迁、重进C继续。契约counter-main497，零长片；旧包不重做。个人档/Unity/冻结包保留。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN496 · 恢复开发与 MAIN495 批次验收',block,identity='## MAIN497 · 工业港观察窗与站内接线')
print('MAIN497 contract and shared handoff recorded.')
