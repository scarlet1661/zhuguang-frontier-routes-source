"""Prepare scoped MAIN401 journal and source plan. No author resource mutations."""
from pathlib import Path
import sys
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Recovery401'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write
E.mkdir(parents=True,exist_ok=True)
prompt='继续 MAIN400 的 NEED-03 工具放置候选，按 ART-GP-012-mount-main400.json 做诊断台单一位置、开盖105°与向上取件12cm净空。冻结工具和诊断台、机器人、碰撞不改；最多三张CPU关键帧，无合格空间交结论。完成后做备用：四件×三LOD、槽位、贴图和轴向的接入映射，按原SHA引用，不重包、不重渲。船坞收费由工程接现有页面，本轮不制作新UI。'
(E/'claude-prompt.txt').write_text(prompt,'utf-8')
entry='''## MAIN401 · 港修恢复与一趟高危货运（Codex，2026-11-08，进行中）

按用户本轮精简范围落实：暂定首版每侧推进工时80 CR，自备抢修包消耗1件，港供件按本港工程配件单件买价另计。仅修报价选中侧，恢复推力、清破口与临修标记；拒写不扣款不耗件，原报价可重试；变化或成功后旧报价失效。明确的新请求覆盖MAIN400仅预览/暂不定价的旧边界。旧档读取不升级，首次彻修信封21保留旧文件。

完整路径复用现有高危伤情/返港/装卸/结算，不扩展武器、演练和制造系统。独立档走签约、受损、改航启明、维修、续运原目的地与结算重进。原生覆盖收费来源、拒写/重试、单侧范围、旧档及重放；普通客户端只拍受损返港、报价失败、修复和结算两档代表图，并做必要跨进程货运恢复。现有演练界面不重验。通过后更新桌面及编辑器；分发版不变。无个人档访问、Unity和冻结包改写、OS输入/窗口。

**给Claude**：'''+prompt+'\n\n'
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
 t=p.read_text('utf-8-sig');anchor=t.find('## MAIN400')
 assert anchor>=0 and '## MAIN401 ' not in t
 p.write_text(t[:anchor]+entry+t[anchor:],'utf-8')
write(E/'scope.json',dict(task='MAIN401',fee=80,perSide=True,portMaterial='current one-unit parts buy quote',preserveOtherSide=True,fullHighRiskJourney=True,expandPursuitRules=False,personalSaveAccessed=False))
