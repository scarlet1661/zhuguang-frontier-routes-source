import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools'))
from Workflow.shared_markdown import insert_before,replace_section
TITLE='## MAIN469 · 冷却故障跨航次与交付后维修（Codex，2026-11-11，隔离候选）'
NEXT='## MAIN468 · 雪鸮完整冷链航次对照'
def entry(body):
    block=TITLE+'\n\n'+body+'\n\n'
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        if TITLE.encode() in p.read_bytes():replace_section(p,TITLE,NEXT,block)
        else:insert_before(p,NEXT,block,identity=TITLE)
if __name__=='__main__':
    entry('上轮MAIN468完整航次证明当前Fresh会清掉未修冷却故障。本轮只在Tools/Cold469隔离覆盖修此生命周期：新订单/接单/自由航次带上故障与维修步骤，已结算后仍可用现有泵芯维修；保留现有未完成维修禁止换船守卫，不增加新的损管系统或费用。跨序号的泵芯安装需要可选voyage.cooling_serial标明检查点所属航次，首次携带升级schema21/envelope30并沿用旧字节迁移归档，正式档不访问。补测拒写/原位重试/重进、旧安装流水、复测与换船出口，不重跑MAIN468长航线或已验实体船。\n\nDiscovery仍在运行、GPU91.35%，实拍与MAIN464 r2发布保持排队，桌面/编辑器MAIN448不变。造价/故障限速未选择，MAIN467备用温控仍是隔离候选。Claude继续MAIN465外观材质与同包绑定回退，无新派工或重包。')
