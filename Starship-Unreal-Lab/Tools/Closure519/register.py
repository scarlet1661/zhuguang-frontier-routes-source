import sys
from common import *
sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import insert_before
block='''## MAIN519 · 第一阶段P23封板：隔离导入与普通客户端对照（Codex，2026-11-14）

MAIN518长期美术目标继续。P23已交candidate-p23-cockpit-closure（af60f0bc…）；独立核工作区SHA、92三角/单槽/两UV/朝后法线及与船壳、内衬、玻璃、甲板的真实三角面截面，相交0。作者“三维精确”检查实际含采样，本轮补真实平面交线核对，不重复作者整组射线或渲染。

允许上沿由约195提高到205厘米进入隔离验收：原屏面/玻璃保护不变，以普通客户端可见结果决定是否安装；剩余上下细缝不宣称已修。只新增独立NoCollision网格，绑定现装P22私有mat_0028，不改灯/曝光/其它网格。证据Closure519；隔离路径Inspection519/C03Closure。两档走近/坐姿前后及左右转头各6图，只验新封板、视线、材料与接缝；不重跑已验交易、航行和P22材质。

灯光备用分析已收到：两灯参数与现装一致，点光不能靠转向改善；helm_stair倾35度收益有限且减弱最下级台阶，当前不改灯。先看封板后的实机，再决定结构剩余缝与材质/照明的下一完整任务。Claude当前无重复返修、重包或重渲要求。存档、Unity和冻结包保留；桌面在实拍通过前仍MAIN517。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN518 · 长期美术目标已启用',block,identity='## MAIN519 · 第一阶段P23封板')
print('MAIN519 scope registered in existing records.')
