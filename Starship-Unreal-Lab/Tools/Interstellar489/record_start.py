import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from Session370.capture import write
block='''## MAIN489 · 跃迁核心制造与航道界面入口（进行中，Codex，2026-11-12）

MAIN488已完成制造/按船安装/首次跨星系入港的原生增量，29项及存储通过，无新增公共核心失败。本轮只接隔离玩家入口：制造页在原配件/冷链列表加跃迁核心，复用报价/原位失败/安装动作；核心不冒用冷链3D预览，没有新模型。航行页仅在真实航道端点显示跨星系目标，读中继恢复、按船核心和只读/委托守卫，异星系不计算直线距离，非端点不显示不可达港。原本星系预览保持。

只编译和原生验证新增只读呈现/守卫，复用MAIN488事务存储及MAIN487导航，不重复完整核心与制造航程。未更新正式工程/桌面；Shipping、字体行距、第二星系场景与贸易继续待接。普通令牌NullRHI，无GPU/窗口/输入/个人档访问，Unity与冻结包保持。Claude P15任务不变。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN488 · 制造跃迁核心与按船准入',block,identity='## MAIN489 · 跃迁核心制造与航道界面入口')
write(L/'Docs/ArtContracts/INTERSTELLAR-player-entry-main489.json',dict(task='MAIN489',testOnly=True,installed=False,
    source='MAIN488 verified isolated candidate',scope=['existing factory list adds jump_core_v1; same command IDs and transaction backend',
    'no fake cold-chain model for jump core; brief benefit and cargo space next to quote',
    'only corridor endpoints list cross-system destination; no subtraction of system coordinates',
    'same-system route output byte-identical, admission guards remain authoritative in session'],
    tests=['read-only core/missing-core/readonly/remote endpoint route states','factory selection, existing job identity, local retry area',
           'compile affected Slate includes; GPU and actual visible layout remain pending']))
s=(L/'Tools/Interstellar488/verify.py').read_text('utf-8').replace('Interstellar488','Interstellar489').replace('MAIN488','MAIN489').replace('WF488','WF489').replace('save_interstellar488_','save_interstellar489_')
s=s.replace("if p.suffix in ('.h', '.cpp')", "if p.suffix in ('.h', '.cpp', '.inl')")
a=s.index("    write(E/'test-plan.json'");b=s.index('    fixture =',a)
s=s[:a]+'''    write(E/'test-plan.json', create(list(identity),task='MAIN489',test_only=True,impacts=('ui','navigation'),
        scope_review='Only player factory/route entry presentation and read-only guards. MAIN488 transaction/schema and MAIN487 navigation proof reused. Compile Slate include; no full replay; GPU layout and actual world pending.'))
    prior=read(L/'Automation/Evidence/Interstellar488/native-current.json');prior_folder=Path(prior['folder'])
    seed=prior_folder/'installed-core.json'
    prior_review=L/'Automation/Evidence/Interstellar488/review.json'
    write(out/'reused-checks.json',dict(review=dict(path=str(prior_review),sha256=sha(prior_review)),
        candidateHashes=prior['candidateHashes']))
'''+s[b:]
a=s.index("    write(out/'inputs.json'");b=s.index('    engine, project',a)
s=s[:a]+'''    write(out/'inputs.json',dict(seed=dict(path=str(seed),sha256=sha(seed)),fixture=str(fixture)))
    env=dict(os.environ,WAYFARER_COMMANDLET='1',WF489_FIXED='MAIN489',WF489_OUT=str(out),WF489_FIXTURE=str(fixture),
        WF489_PRIOR=str(prior_folder),DOTNET_CLI_TELEMETRY_OPTOUT='1',PYTHONDONTWRITEBYTECODE='1')
'''+s[b:]
s=s.replace("for phase in ('native','reopen','core'):","for phase in ('entry',):")
a=s.index('            old, new=');b=s.index('        finally:',a)
# The save-audit block contains its own finally, so select the rollback loop's marker.
b=s.index('        finally:\n            for p,data in before.items():',a)
s=s[:a]+s[b:]
s=s.replace('Manufactured core admission and storage checks finished;', 'Player entry read-only checks finished;')
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n');compile(s,str(H/'verify.py'),'exec')
print('MAIN489 entry scope recorded')
