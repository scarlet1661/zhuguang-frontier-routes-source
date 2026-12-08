"""Resume checkpoint and the bounded author follow-up, using shared Markdown writer."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,E,W,ART
from Workflow.shared_markdown import insert_before
contract=dict(task='MAIN496',owner='Claude',sourceBatch='MAIN495',
    main=dict(output='ART-WORLD-06-industrial-port-v1/candidate-window-p1',
      geometrySource='ART-WORLD-05-station-interior-v1/candidate-window-p1/fbx/SM_W04_Hub_Terminal.fbx',
      geometrySha256=sha(ART/'ART-WORLD-05-station-interior-v1/candidate-window-p1/fbx/SM_W04_Hub_Terminal.fbx'),
      appearanceSource='ART-WORLD-06-industrial-port-v1/candidate-exterior-p0',
      scope='Reuse the installed Station434 open-window shell geometry unchanged. Adapt UV0/tangent frame only to the frozen MAIN495 industrial atlas; same slots/order/pivot/door/opening/collision geometry. No new textures, no shared material changes.',
      materials=['MI_W06_Industrial_Hull','MI_W06_Industrial_Frame','MI_W04_GreyGlass'],
      deliver=['one private FBX','editable source','binding/rollback','six observation rays','unchanged door/geometry proof']),
    engineeringDecisions=dict(window='use existing Station434 opening geometry, private industrial appearance',root='independent industrial_exchange interior; existing local Station434 frame',door='reuse existing two airlock interfaces and transforms; native attachment/walk review by Codex',services=['trade']),
    backup=dict(scope='Readonly industrial interior lighting and trade entry adaptation table. Reuse Station434 lighting and service point, MAIN495 interior assembly. List light positions/targets, trade point/direction, door protection, omitted supply interaction. No new assets/services; unknown fields stay explicit.'),
    limits=dict(attempts=2,images=2,imageSizeMax=640,newTextures=0,gpu=False),
    stop='If existing atlas cannot cover the opening, identify exact faces and stop that item; never edit frozen atlas or redo accepted packages.',
    cleanup='Only own regenerable duplicate exports/render/cache after explicit paths/sizes; retain editable source/final/unique failure/frozen/Unity/saves.',
    flags=dict(installed=False,unrealVerified=False,gpuVerified=False),promptDeliveredInChat=True)
write(L/'Docs/ArtContracts/ART-WORLD-06-window-main496.json',contract)
block='''## MAIN496 · 恢复开发与 MAIN495 批次验收（Codex，2026-11-13）

用户已恢复目标并要求验收MAIN495。五包128文件SHA独立核对一致；六外观FBX只差UV0及切线/副切线，三道具/三连接件/核心预算通过。初次检查器误把原始四边面当三角，已按FBX多边形边数独立计三角，未修改作者包。CPU图已审，尚非原生/GPU通过。

当前未检测到用户游戏，GPU约4%；正式实拍仍需连续20秒门禁。MAIN494已过14项原生复用，普通发布尚未做；本轮先隔离导入MAIN495，核实私有绑定/碰撞不变及核心预览，补实际显示缺口。个人档完全不访问，Unity/冻结包不动，桌面和已安装编辑器仍483。

给Claude（已先在聊天发完整提示词）：主项只用WORLD05已开窗的312面航站楼几何，适配MAIN495工业图集UV0，另目录candidate-window-p1，零新纹理、不改轮廓/门/几何。工程采用独立工业港站内根与原两道门接口，仅交易。备用为同包站内灯光/交易入口适配表，复用现装、不加模型服务。最多两试两张640图，无法兼容记具体面后停；原五包不重渲重包。契约ART-WORLD-06-window-main496.json。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN495 · 用户暂停 Codex，Claude 连续制作批次（2026-11-12）',block,identity='## MAIN496 · 恢复开发与 MAIN495 批次验收')
insert_before(L/'Docs/美术资源与优化清单.md','MAIN495：用户暂停Codex至主动恢复；',
    'MAIN496：已恢复；MAIN495五包身份通过，隔离原生/GPU待验。作者主项是复用Station434开窗几何适配工业图集，备用同包工业站内灯光/交易点适配表；依window-main496契约，不重做已有五包。',identity='MAIN496：已恢复；MAIN495五包身份通过')
marker=L/'Automation/stop-shipping-acceptance'
if marker.exists():
    before=marker.read_bytes()
    assert before.decode('utf8').strip()=='User pause MAIN495. Do not clear or resume until an explicit user message.'
    write(E/'resume.json',dict(userExplicitResume=True,oldMarker=before.decode(),priorCheckpoint=str(L/'Automation/Evidence/Interstellar494/pause-handoff.json'),personalSaveAccessed=False))
    marker.unlink()
print('MAIN496 recorded; only the exact MAIN495 user-pause marker cleared.')
