import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from Session370.capture import write
block='''## MAIN488 · 制造跃迁核心与按船准入（进行中，Codex，2026-11-12）

用户已选择制造并安装跃迁核心。接MAIN487已通过的实际导航候选，复用现有制造工单、材料成本、两次异港抵达和回港空舱安装，不另造生产系统。隔离试算：8U自营工程配件+600CR制造费，两段航程，安装占4U货舱，与冷链4U相加；一次装配随船保留，不按趟收费，不做拆装/转卖/故障树。数值用于小样，不是正式平衡发布。制造在启明港；红隼/雪鸮均可，原冷链配方与已有记录保持。

Tools/Interstellar488候选：制造配方识别、按具体船只读取module_fit、容量扣减、航道选择/起飞/入场三处检查已安装核心；panel读取实际配方和费用，账本按配方改名。schema24/envelope33仅首次制造明确升级，旧档加载不改。计划同一独立档下单拒写/重试、两段往返、安装拒写/重进、一次装配不变冷链与核心身份、安装后首次航道、旧冷链配方与存储/核心受影响回归。UI选择入口、场景、GPU、普通客户端发布未完成。

普通权限/NullRHI/3动作低优先级，无GPU/OS窗口/输入；生产/个人档/Unity/冻结包不动，桌面/编辑器MAIN483。Claude的P15任务不变，本轮没有新作者包或新派工。前轮MAIN487实际增量已完成且未变航行证据复用，不重跑全部导航。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN487 · 跨星系实际导航适配',block,identity='## MAIN488 · 制造跃迁核心与按船准入')
write(L/'Docs/ArtContracts/INTERSTELLAR-jump-core-main488.json',dict(task='MAIN488',testOnly=True,installed=False,
    userDecision='manufacture and install jump core',trialRecipe=dict(id='jump_core_v1',parts=8,feeCR=600,arrivals=2,port='haven',cargoSpaceU=4),
    rules=['existing manufacturing job, one job at a time, no new production system','install at haven with empty hold; paid once; attached to active ship',
           'cold-chain recipe remains 4U/150CR/2 arrivals; do not treat jump fit as cold fit','4U space adds to cold-chain offset',
           'no new fare, removal, selling, faults, assets or production toggle'],
    tests=['atomic failed start/retry/reopen, failed fit/retry/reopen, duplicate protection','factory asset cost becomes equipment investment once',
           'uninstalled core blocks corridor; installed core permits it','old recipe, common core and storage regression'],
    limits=['synthetic saves only','Slate selection, physical scene, GPU and ordinary client pending']))
s=(L/'Tools/Interstellar486/verify.py').read_text('utf-8').replace('Interstellar486','Interstellar488').replace('MAIN486','MAIN488').replace('WF486','WF488').replace('save_interstellar486_','save_interstellar488_')
a=s.index('    compatibility_only =');b=s.index("    write(E/'test-plan.json'",a);s=s[:a]+s[b:]
s=s.replace("(('core',) if compatibility_only else ('native','outbound_reopen','return_reopen','core'))", "('native','reopen','core')")
a=s.index('        scope_review=');b=s.index('    prior =',a)
s=s[:a]+'''        scope_review='Isolated second manufacturing recipe and ship-specific corridor admission. Actual panel/session/storage refused start/fit, retry/reopen, existing recipe, first admitted flight. Schema24/envelope33 requires existing core/storage regression. MAIN487 navigation sources unchanged and reused beyond first flight; no production, GPU or personal saves.'))
    seed=L/'Automation/Evidence/Interstellar486/native/20261112-144743-657016/before-jump.json'
'''+s[b:]
s=s.replace('Cross-system session roundtrip and storage checks finished;', 'Manufactured core admission and storage checks finished;')
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n');compile(s,str(H/'verify.py'),'exec')
print('MAIN488 scope and trial recipe recorded')
