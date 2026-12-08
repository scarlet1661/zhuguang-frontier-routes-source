"""Read-only author receipt and bounded F388-01 engineering work."""
import hashlib,json,shutil
from pathlib import Path
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Review389'; E.mkdir(parents=True,exist_ok=True)
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main388'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'SHA256SUMS.txt')=='afa4bc8ad3c7cac6b9735f95df4a892954148540540ff8c1aa11ef34253e9c81'
rows={}
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 if not line.strip():continue
 h,n=line.split(maxsplit=1);n=n.lstrip('* ');p=P/n
 assert p.resolve().is_relative_to(P.resolve()) and sha(p)==h,n
 rows[n]=h
assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(rows)|{'SHA256SUMS.txt'}
(E/'package.json').write_text(json.dumps(dict(passed=True,manifestSHA=sha(P/'SHA256SUMS.txt'),files=rows,frozenUntouched=True),indent=2),'utf8')
files=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'+n for n in ('WayfarerClientHUD.cpp','WayfarerWorkbench298.inl','WayfarerPracticeHUD387.inl','WayfarerPractice387Audit.inl')]+['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerClientHUD.h','Tools/Session370/capture.py','Tools/Workflow/gpu_queue.py']
for n in files:
 p=E/'backup'/n;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():shutil.copy2(L/n,p)
note='''## MAIN389 · 演练取消点击后的键盘焦点（Codex，2026-11-06）

接收 staging-main388 afa4bc8a…，当前基线0d75c2f4，源码已有MAIN388未提交成果保留。F388-01为工程焦点缺口：鼠标按下后移出松开不执行点击回调，焦点可能留在演练按钮，Enter/空格误执行命令。仅将演练按钮改为不可键盘聚焦，完整点击仍回游戏视口；普通工作台与标题键盘导航保持。旧演练同类Cmd一并定向处理，不改布局、命令、键位、灯、玩法和存档。Codex独占ClientHUD、Workbench298、PracticeHUD387与定向审计；作者包只读。

先验作者引用与遮挡记录，原生无GPU验证旧机制与新焦点设置，再在两档普通客户端走按下→移出→松开→Enter/空格，并检查上升、正常点击、Esc、双击及返回开始。开工Tarkov运行/GPU约63%，图形不启动；编辑器MAIN388、桌面MAIN387保留，修复未验不发布。MAIN388旧待发布队列不得跳过本修复发布，后续以新候选替代。个人存档、Unity和冻结包保持，证据Review389。

**给Claude（先行）**：P0、动效包与本次增量记录冻结，不重出。F388-01由工程复现修复。主要阶段只查现有演练同类按钮键盘焦点风险，交受影响入口、依据、最小建议；备用核对暂停、结果页退出路径。复用现有源码与原图，不改布局、不加文字、不重复渲染；合并一份增量记录，无问题收口。N374-01留下一次实际UI-11。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 t=p.read_text('utf8');assert '## MAIN389' not in t;i=t.index('## MAIN388');p.write_text(t[:i]+note+t[i:],'utf8')
print(json.dumps(dict(packageFiles=len(rows)+1,passed=True)))
