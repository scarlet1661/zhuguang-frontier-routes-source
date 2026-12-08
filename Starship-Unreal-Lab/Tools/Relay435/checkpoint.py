"""Record the exact incremental acceptance without changing frozen author content."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Relay435'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
def main():
    n=read(E/'native-current.json');assert n['passed'] and n['hostRestored']
    assets=read(E/'assets/reload.json');assert assets['passed']
    author=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-relay-restoration-v1/candidate-p0'
    inputs=read(E/'assets/inputs.json');assert sha(author/'SHA256SUMS.txt')==inputs['packageSHA256']
    review=dict(task='MAIN435',package=str(author),sha256sums=inputs['packageSHA256'],cpuAccepted=True,unrealImportVerified=True,
        sourceReceipt=str(E/'author-check.json'),nativeReceipt=str(E/'assets/reload.json'),triangles=180,blockers=[],
        authorReworkRequired=False,gpuVerified=False,installed=False,
        scope='Only silent_relay/004 visual; original query collider and 005/006 remain unchanged. Native slot order, bounds and reload verified.',
        observations=['Author CPU images are not gameplay evidence. Installed gray materials used; uninstalled P1 colors not assumed.',
            'Near view can distinguish the restored panel; no claim of long-range recognizability along the edge-on approach.'],
        nextAuthorWork='No re-export, re-render or new assets required for this restoration. Engineering performs ordinary-client visual and persistent-state acceptance; only a proven blocker opens a new repair directory.')
    write(LAB/'Docs/ArtContracts/ART-WORLD-06-restoration-main435-review.json',review)
    block='''## MAIN435 · 寂静中继站持久恢复（Codex，2026-11-10，实机验收准备）

当前只集中完成回收→准备配件→运回安装→设施恢复→后续经营机会。桌面和编辑器仍MAIN434；本轮源码/原生通过不等于实机或发布通过。

经营逻辑已实现：回收结算解锁准备，自备4U配件在寂静提交并复用卸货；下一次异港到站后阵列上线。只开一个备件补给点，初始库存0；北辰新增8U补给委托，交付入库，上限24U；购买配件/抢修包扣同一库存，不自动补满。加工复用启明4矿料+80CR→4配件，也可购买现成件。材料成本记地区建设，不额外扣现金。项目首次写入才schema16/envelope25，旧档只读不迁移；升级前原字节副本、失败回滚和重试一次保留。

原生独立档完成真实加工、安装拒写/重试、异港激活、三次补给、库存购买和另进程恢复。save-core通过；共享核心与Outer425基线相比无新增失败，原freight/transport/mine的旧失败仍保留，不能称全部绿色。证据Relay435/native-current.json及其journeyFolder，未重跑未变的旧业务。

作者candidate-p0（19807af3…）只读7/7、180三角原生导入与重开通过，槽位/包络不变。新增私有恢复态网格只用于silent_relay/004；005/006仍破损。运行时保留原查询碰撞，新增显示件NoCollision，随持久状态和地点加载切换。已接普通客户端验收脚本：两档各5图（恢复前、拒写、安装中、恢复后、补给），三进程验证航程接管/暂停、重进和实际库存。作者CPU图不是实拍，800m以上侧立难辨不作返修。

首轮普通封包因新增局部变量Ready遮蔽World已有成员而失败，已改为Configured；原失败日志与冻结计划保留normal/，修后从normal-r1增量续构建，不重跑已验事务。当前尚未获得本轮游戏原图；发布前保持MAIN434和原存档参数。

**给Claude**：阵列原包无作者阻断，不重包、不重渲、不再加几何或纹理。本阶段所需资源齐全，工程先完成实机与发布；只针对实际发现的导入/遮挡/辨识问题另开最小返修。原生采用现装灰材质，未安装的WORLD04/05材质不写成已发布。备用的远近可读性与替换清单已经随包完成，不重复制作。下一主要阶段须有明确玩法/挂点边界后再派，不为保持忙碌制造重复样板。N374-01仍随实际UI-11交付合并。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        md.replace_section(p,'## MAIN435 · 寂静中继站持久恢复','## MAIN434 · 北辰服务区通行与服务接入',block)
    print('Existing MAIN435 checkpoint updated; frozen art and live client unchanged.')
if __name__=='__main__':main()
