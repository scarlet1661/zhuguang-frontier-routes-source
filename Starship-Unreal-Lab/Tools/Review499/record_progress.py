import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import insert_before
block='''## MAIN499 · 工业港真实柜台流程修复与合并发布（Codex，2026-11-13）

MAIN497作者两包41文件SHA、原始FBX边界和显式字段适配器通过。两柜台原生导入/重开通过：相对契约service-P1仅UV/切线；相对现装P0增976三角、包络≤0.01cm、沿用原碰撞盒，仅工业港010/018/019，北辰不动。原图与失败留Review497。

MAIN497普通720实拍发现StationService旧outer_hub守卫下一帧关闭工业港页面，已改核实际DockedPort并保留距离/朝向/场景守卫。MAIN498普通720已证明页面持续60tick、E退出与实际往返步行；后续审计把角色留在搬运通道，装卸按原规则避让停止。只调整审计为站内完成买卖/装卸再登船，不改玩法。MAIN499重新封包；未通过的完整回执不发布，旧失败不覆盖。

Claude继续MAIN498大厅地面/墙板私有材质完整样段与只读导向备用，范围不变，不重复派工。P1/P2标签问题已证实为LocalBerth分支误判，下一交接合并勘误即可。桌面/已安装编辑器仍MAIN483；候选模块498已编译未装。个人档完全不访问，Unity与冻结包不动，后台普通令牌、零OS窗口输入。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN498 · MAIN497 增量验收与大厅样段',block,identity='## MAIN499 · 工业港真实柜台流程修复与合并发布')
print('Checkpoint updated; no new author assignment.')
