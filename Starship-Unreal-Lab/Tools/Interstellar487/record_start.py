import hashlib, json, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
H=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from Session370.capture import write,sha,read

text='''## MAIN487 · 跨星系实际导航适配（进行中，Codex，2026-11-12）

上轮分类为实际增量：MAIN486已完成隔离Session/SaveStore往返与拒写/重进；本轮不重复其未变事务或全量存储回归。用户已明确选择“制造并安装跃迁核心”，准入方向已确认，不再等待选择；下一步沿现有制造链核算费用/占位并接入，尚未修改个人档或正式准入。

本轮Tools/Interstellar487只覆盖隔离Gameplay/Flight/TransitPresentation：真实Travel与TickNavigation离港进入航道、X只在准备期取消、暂停/面板冻结、重进按C继续、出口提交后交还原当地进近与停靠。无跨星系坐标混算，未持久化出口不切场景；失败停在最后检查点。沿用MAIN486核心与存档候选，不编造工业港价格。独立合成档、NullRHI、普通令牌、3动作低优先级；无GPU/OS窗口/输入，不修改生产、Unity、存档或冻结包，桌面/编辑器保持MAIN483。物理场景、普通客户端画面、准入核心与异地贸易尚未完成。

Claude仍按MAIN484完成P15左舷作业灯，没有新交付身份，不改派或重复提示词。航道暂复用现有资源。测试完成后在本段回填实际证据，不以编译代表可玩发布。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN486 · 跨星系会话与存档隔离接入',text,identity='## MAIN487 · 跨星系实际导航适配')
write(L/'Docs/ArtContracts/INTERSTELLAR-navigation-main487.json',dict(
    task='MAIN487',testOnly=True,installed=False,baseline='MAIN486 session/storage overlay; production MAIN483',
    admissionDecision=dict(method='manufacture_and_install_jump_core',userConfirmed=True,fee=None,cargoSpace=None,implemented=False),
    scope=['Actual FWayfarerGameplay Travel/Stop/TickNavigation/CheckpointNavigation',
           'pause and panels freeze; fresh load requires C; no cue replay',
           'durable exit then existing local approach/docking; one market cycle per port'],
    unchanged=['MAIN486 Session/SaveStore/core','production code/assets','personal saves','Unity','frozen art'],
    tests=['same synthetic campaign outbound and return using actual local navigation',
           'cancel alignment then return; X denied once crossing; manual local takeover',
           'pause/panel/load; refused checkpoint and exit; retry; local sweep callback refuses docking',
           'one existing same-system route; reuse unchanged MAIN486 core/storage evidence'],
    limits=['No physical station meshes, GPU, human input or ordinary client',
            'Admission still synthetic test flag; manufacturing implementation follows this adapter',
            'No foreign trade prices/services; no release']))

# Reuse the tested temporary-host lifecycle. Replace only test identity, phases
# and checks; source and binary rollback, process guard and resource caps remain.
s=(L/'Tools/Interstellar486/verify.py').read_text('utf-8')
s=s.replace('Interstellar486','Interstellar487').replace('MAIN486','MAIN487').replace('WF486','WF487').replace('save_interstellar486_','save_interstellar487_')
a=s.index('    compatibility_only =');b=s.index("    write(E/'test-plan.json'",a)
s=s[:a]+'''    prior=read(L/'Automation/Evidence/Interstellar486/native-current.json')
    reused={}
    for name,value in prior['candidateHashes'].items():
        if '/candidate/' in name.replace('\\\\','/'):
            relative=name.replace('\\\\','/').split('/candidate/',1)[1]
            assert sha(HERE/'candidate'/relative)==value, 'MAIN486 changed: do not reuse its checks'
    for name in ('review.json','native-current.json'):
        p=L/'Automation/Evidence/Interstellar486'/name
        reused[name]=dict(path=str(p),sha256=sha(p))
    write(out/'reused-session-storage.json',reused)
'''+s[b:]
a=s.index('        scope_review=');b=s.index('    fixture =',a)
s=s[:a]+'''        scope_review='Isolated navigation adapter only; inherited Session/SaveStore/core files byte-identical to MAIN486 and receipts reused. Actual gameplay C/X and local flight, pause/panels, checkpoint rejection/retry, fresh-process return, callback clearance and representative same-system route. No physical meshes, GPU, new equipment prices, production installation or publication.'))
    prior_journey=L/'Automation/Evidence/Interstellar486/native/20261112-144743-657016'
    seed=prior_journey/'before-jump.json'
'''+s[b:]
s=s.replace('        baselineCore=dict(path=str(baseline_core),sha256=sha(baseline_core)),fixture=str(fixture)))','        fixture=str(fixture)))')
s=s.replace("(('core',) if compatibility_only else ('native','outbound_reopen','return_reopen','core'))", "('native','outbound_reopen','return_reopen')")
a=s.index('            old, new=');b=s.index('        finally:',a)
# The first nested finally belongs to save-audit; remove through the outer one.
b=s.index('        finally:\n            for p,data in before.items()',b)
s=s[:a]+s[b:]
s=s.replace('Cross-system session roundtrip and storage checks finished;', 'Gameplay corridor navigation checks finished;')
(H/'verify.py').write_text(s,encoding='utf-8',newline='\n')
compile(s,str(H/'verify.py'),'exec')
print('MAIN487 decision and isolated scope recorded; runner ready')
