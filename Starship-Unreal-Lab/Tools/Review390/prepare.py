"""Freeze the current inputs; never write author packages or personal profiles."""
import hashlib,json,shutil,sys,time
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review390';E.mkdir(parents=True,exist_ok=True)
P=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-main389r1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
assert sha(P/'SHA256SUMS.txt')=='2f63e9eab280fe1f0a894c47777434996bcab849c671b112302fd1a9e5f85920'
rows={}
for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 if not line.strip():continue
 h,n=line.split(maxsplit=1);n=n.lstrip('* ');p=P/n
 assert p.resolve().is_relative_to(P.resolve()) and sha(p)==h,n
 rows[n]=h
assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(rows)|{'SHA256SUMS.txt'}
write(E/'package.json',dict(passed=True,manifestSHA=sha(P/'SHA256SUMS.txt'),files=rows))
names=['Private/'+n for n in ('WayfarerClientHUD.cpp','WayfarerTitle316.inl','WayfarerPractice387Audit.inl','WayfarerPackageAudit.cpp')]+['Public/WayfarerClientHUD.h']
for n in names:
 src=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/n;dst=E/'backup'/n;dst.parent.mkdir(parents=True,exist_ok=True)
 assert not dst.exists();shutil.copy2(src,dst)
sys.path.insert(0,str(L/'Tools/Playable273'));from package import guard
players=guard.player_activity(guard.processes());g=guard.GpuLoad()
try:time.sleep(1);gpu=g.sample()
finally:g.close()
write(E/'gpu-gate.json',dict(players=players,gpu=gpu,eligibleForSustainedGate=not players and gpu['externalBusyPercent']<=15))
note='''## MAIN390 · 开始界面与旧演练输入收口（Codex，2026-11-07）

只读验收staging-main389r1（2f63e9ea…）。本轮处理F389-01焦点/描边不同步、F389-02旧窗格与标题双击透传、F389-03暂停覆盖结果与无效动作仍亮。复用MAIN389源码和独立档，只改交互呈现，不改玩法、键位、存档或作者包。先复核作者脚本与原生行为，再用普通Shipping两档实际Slate事件/截图验证；未验不替换桌面389。GPU仅无玩家并持续20秒低负载后启动，无窗口、无OS输入。

**给Claude（先行）**：现有包冻结，三项由工程修复，无需重包。主要阶段收口UI-12开始界面→四种演练→暂停/结果→返回的输入矩阵，只补这三项修复后的预期与待工程机位，不重复此前已核内容；备用检查暂停/结束时不可执行操作是否明确禁用。引用既有源码和原图，不能把旧窗格推算标实拍。合并一份增量记录，没有新问题即停止，不出新页面、不渲染。N374-01仍随下一实际UI-11交付。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
 t=p.read_text('utf8');assert '## MAIN390' not in t;i=t.index('## MAIN389');p.write_text(t[:i]+note+t[i:],'utf8')
print(json.dumps(dict(files=len(rows)+1,players=players,gpu=gpu['externalBusyPercent']),ensure_ascii=False))
