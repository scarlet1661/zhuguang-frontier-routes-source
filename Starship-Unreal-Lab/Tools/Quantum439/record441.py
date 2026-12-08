"""One guarded project-log entry for the actual navigation increment."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before
block='''## MAIN441 · 快速离港与自动量子链普通客户端验收（Codex，2026-11-10，进行中）

上轮重发MAIN440既有作者任务，无新增游戏功能；本轮推进MAIN439工程候选。已用正式MAIN437编辑器模块复现旧transit的同六项失败，108条名称/结果向量一致；不把基线失败称全绿，也不靠改断言消除失败。证据Quantum439/legacy-baseline.json。新候选原生首次航行、独立进程恢复、共用核心对比与save-core均完成，native-current.json指向20261110-213704-885059；固定宿主源码/模块/原Makefile已恢复。

新增：现有局部船体扫掠通过后，站点沿离港方向100m、地表升至50m进入新版本导航；再4.5s短位移/姿态调整+1s充能。56条规范路线自动直达或按候选25Gm分段，普通巡航15–28s总预算，不逐跳重复充能、收费或结算。量子可穿实体；物质态扫掠、安全进出与手动净空保留。X先减速至安全位置再手动，期间量子层保持且不提前播放中断；C、暂停、拒写重试、在天体内量子读回与伪造拒绝已验。旧在途rules2/3/4/5保留，预估页和交易比较使用当前新航路，已载入航程详情仍读自己的计划。

CPU本地驾驶器计时：六个空间地点从启航到量子8.66s，两个地表港9.68s，正常指令同档也通过。此计时只使用有限值净空回调，尚不能证明实际船体或自然客户端表现；真实门梯收起用时另记，不跳过机构。急返港旧rules5规则未重构，不宣称所有改航已转换为新链。

普通MAIN441候选仅在封包配置开启RapidQuantumRoutes，正式编辑器配置与桌面仍MAIN437。复用上述CPU证据，只补普通客户端三进程：启明外缘补给→长链存档/重进→北辰交付→青禾着陆和收成返航。站点/地表离港按自然帧计时，其余赶路加速并注明；同分辨率四张计划图：驾驶量子、减速、追尾链、地表起飞量子。不得用CPU或旧图代过，实拍仍需无玩家与持续20秒GPU≤15%。工具首轮包含锚点未找到，在写入前拒绝；改用真实PackageAudit包含头后完成，不重跑CPU航行。

Claude继续MAIN440主项与备用，不改契约、不重出P0或重复六图。当前等待其source-p1/staging-p1；本轮不新增作者返修。个人存档不枚举/读写/哈希/复制，Unity、冻结包及作者源保留。程序发布、实拍与清理结果以后续本段收口为准，不将封包启动记为完成。

'''
for path in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(path,'## MAIN440 · 量子航线总览与驾驶呈现接入稿',block,identity='## MAIN441 · 快速离港与自动量子链普通客户端验收')
print('Recorded MAIN441 actual increment; Claude MAIN440 scope retained.')
