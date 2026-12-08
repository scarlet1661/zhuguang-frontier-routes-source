"""Append current evidence to the existing checkpoint without newline conversion."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Station434'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md

def main():
    n=read(E/'native-current.json');folder=Path(n['folder'])
    walk=read(folder/'walk.json');reopen=read(folder/'reopen.json')
    assert walk['passed'] and reopen['passed'] and n['hostRestored']
    art=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/candidate-service-p1'
    a=read(E/'service-author-check.json');assert a['passed']==a['total']==8
    review=dict(task='MAIN434',package=str(art),sha256sums=sha(art/'SHA256SUMS.txt'),cpuAccepted=True,
        authorCheck=str(E/'service-author-check.json'),blockers=[],
        observations=['Counter middle surface is 0.6 cm below edge; interaction point remains on front fascia, no object placed on top.',
            'Backboard panels recessed 2.5 cm; future labels must follow actual face.',
            'Supply booth has no NPC space; current service is unattended interaction, no NPC planned.',
            'CPU views show the new support structure; game lighting and materials are not yet accepted.'],
        unrealVerified=False,gpuVerified=False,installed=False,authorReworkRequired=False)
    write(LAB/'Docs/ArtContracts/ART-WORLD-05-service-main434-review.json',review)
    cleanup=read(E/'cleanup.json')
    block=f'''## MAIN434 · 北辰服务区通行与服务接入（Codex，2026-11-10，进行中）

当前长期目标为可持续探索、经营和成长的船长生涯。按顺序推进北辰站内完整通行与服务、寂静中继站持久恢复任务、船舶专长与第二轻型船、生产造船、第二星系。当前先完成前两项，不以一次代码检查代替整个目标。

北辰新增隔离 Station434 资产：17件已验P0加观察窗，24实例、34查询碰撞、4局部工作灯。原生创建与重开通过；当前仍为灰材质，作者P1材质和服务细化尚未安装。完整地图的实际角色胶囊连续走通船内→门梯→泊位→气闸→大厅→柜台，并原路回船；单程 {walk['metrics']['outboundWalkSeconds']:.2f} 秒模拟时长。柜台按看向/距离/遮挡出现，E打开共用服务；交易拒写钱货队列不变，原报价重试只提交一次，船外装货、选当地委托、补给报价、离船禁启航、回船快捷服务与启航均通过。独立进程重进恢复完整已购货物账本，返回船内安全点、不恢复过期柜台。证据 {folder.relative_to(LAB).as_posix()}。

首轮合成控制器不驱动物理及零余额夹具错误均已修在验收器；使用既有成功外缘航次挣得7982CR及其完整账本，不伪造本金、不放宽存档校验。legacy harness顶层finalState是未用的模板档，实际终态见metrics.persistedAshore / restoredState，已在cpu.json说明。个人档未访问。

普通MAIN434候选正在封包；新增玩家路径每档只拍入口、柜台、回船3张，采购后续航跨进程重开合并在同一次验收。不重复原有UI、维修和货运全套。最后一次门禁无用户游戏、GPU约2.1%，实际启动仍须连续20秒≤15%。普通实拍/发布未通过前桌面与编辑器维持MAIN431。

Claude MAIN432 的candidate-service-p1已交，清单 {review['sha256sums']}，22文件；作者8项只读复跑通过，四件1744三角、槽/轴/包络保持。两张正常视距CPU图已审；台面低0.6cm、背板后退2.5cm、补给柜不可站人均与现有无人服务边界相容，无作者阻断，不重包重渲。原生/实际灯光另验，回执 ART-WORLD-05-service-main434-review.json。

清理已结束CPU测试的12个同哈希重复回退文件，释放 {cleanup['bytes']} 字节；一份完整回退、失败证据、热缓存、作者冻结包、Unity和存档保留。共享文档用shared_markdown.py按段原子CRLF写入。

**给Claude**：MAIN432四件候选CPU通过，无明确返修，不重复出包。当前工程先验北辰完整办事流程，再合入已交材质与结构增量；下一完整制作阶段将依据中继恢复任务的实际状态和安装边界另发契约，不猜服务、金额或挂点。N374-01仍只随下一次实际UI-11交付合并。

'''
    for f in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        md.replace_section(f,'## MAIN434 · 北辰服务区通行与服务接入','## MAIN433 · 外缘矿带首版已发布',block)
    p=LAB/'Docs/总体策划.md';old=p.read_bytes()
    text='''**MAIN434执行补充（2026-11-10）**：下一阶段目标为“船长生涯”，让现有地点值得反复访问、经营成果能改变地区、收入有明确成长用途。近期先完成北辰可进入的服务空间与一条寂静中继站恢复任务；随后推进船舶专长/第二轻型船、生产模块/委托造船，再扩展有不同资源与风险的第二星系。每次只贯通一条可体验流程；旧服务保留快捷入口，已验界面不反复重做。中继恢复须留下可见且可保存的地区变化；第二星系和造船尚未实现，不因本补充同时开工。\n\n'''
    if b'**MAIN434' not in old:
        md.insert_before(p,'**MAIN426执行补充',text,identity='**MAIN434执行补充')
    print('MAIN434 native checkpoint and incremental author review recorded; ordinary client pending.')

if __name__=='__main__':main()
