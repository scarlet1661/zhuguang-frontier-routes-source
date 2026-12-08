"""Only update this task's shared Markdown section."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import insert_before,replace_section
TITLE='## MAIN468 · 雪鸮完整冷链航次对照（Codex，2026-11-11）'
NEXT='## MAIN467 · 雪鸮备用冷却隔离候选'
def entry(body):
    block=TITLE+'\n\n'+body+'\n\n'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        if TITLE.encode() in p.read_bytes():replace_section(p,TITLE,NEXT,block)
        else:insert_before(p,NEXT,block,identity=TITLE)
if __name__=='__main__':
    entry('复用MAIN467六文件隔离候选及已验维修/货运机构，不动正式源码。本轮只在独立档用真实接单、装货、快速量子导航、交付、卸货和重进跑一趟雪鸮与满隔热冷链红隼对照，核实实际品质与到账收入；同一12U合同及确定泵故障，无玩家维修，不把等时温控实验当完整航次。另记录现有结算后维修入口与查看新订单的故障延续行为，不先假定故障会跨航次保留。\n\nDiscovery仍运行，GPU85.35%，不启动图形验收，MAIN464 r2和桌面/编辑器MAIN448保持。造价或故障限速仍待用户选择，不代替拍板。Claude继续MAIN465外观材质和同包绑定回退清单，未发现P7交付，不追加重做任务。工具占用Tools/Cold468及现有普通权限NullRHI临时宿主，无窗口/输入/GPU，个人档、Unity和作者冻结包保持。')
