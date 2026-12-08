"""Resume the already-built patrol candidate; do not alter authors' working files."""
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ART = LAB.parent / 'Starship-Interior'
OUT = LAB / 'Automation/Evidence/Review383'
OUT.mkdir(parents=True, exist_ok=True)
entry = '''## MAIN383 · 补完巡逻接应灯排队验收（Codex，2026-11-06）

MAIN382桌面/编辑器实际身份已再次核对；沙箱不能读取桌面快捷方式造成的索引“未匹配”已由宿主只读核验恢复，不改快捷方式。Claude货箱材质candidate-p0仍在制作，未见完整清单/冻结交付，不运行作者脚本或写入其目录；继续MAIN382主阶段与绑带备用任务。

本轮完成NEED-05既有GPU缺口：复用MAIN334已封好的隔离Shipping候选1b818fd2…，运行队列27/28，同帧原两灯/节奏/三灯/零增益参照，核对2–3km可见亮斑、近界遮挡和进入状态。开工GPU约7%、无用户游戏；每次启动仍需连续20秒≤15%、普通令牌、零OS窗口/输入/端点/UAC、独立合成档。当前候选基于MAIN333，不把其结果冒称桌面382新画面；不改存档、Unity、作者包或直接发布testOnly程序。原始失败/成功证据保留。

本轮先验收，不扩大接应判定、航路或玩法。实拍之后按证据决定是否允许工程接入；若效果不足，仅给具体问题，不为保持作者忙碌反复出包。Claude继续既定任务，N374-01仍并下次实际UI-11交付。

'''
for p in (LAB/'Docs/ArtRequests.md', ART/'docs/并行开发.md'):
    text = p.read_text('utf-8-sig')
    assert '## MAIN383' not in text
    pos = text.index('## MAIN382')
    p.write_text(text[:pos]+entry+text[pos:], encoding='utf-8')
plan = json.loads((LAB/'Automation/Evidence/Workflow290/current-test-plan.json').read_bytes())
plan.update(task='MAIN383', scope='existing immutable testOnly patrol candidate GPU acceptance',
            pendingQueue=[27,28], desktopUnchanged='MAIN382', personalSaveAccessed=False)
(OUT/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN383 registered; no game/author content changes')
