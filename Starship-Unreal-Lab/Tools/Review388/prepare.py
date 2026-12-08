"""MAIN388: bounded motion-only change, frozen-package identity and source rollback."""
from pathlib import Path
import hashlib,json
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review388'
OUT.mkdir(parents=True,exist_ok=True)
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-motion'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(PKG/'SHA256SUMS.txt')=='e076defcac39f1f58f1835d5b66d22a190b02c318bf3ff9f92dc87ed49e6628b'
rows={}
for line in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 if not line.strip():continue
 digest,name=line.split(maxsplit=1);name=name.lstrip('* ');p=PKG/name
 assert p.resolve().is_relative_to(PKG.resolve()) and sha(p)==digest,name
 rows[name]=digest
actual={p.relative_to(PKG).as_posix() for p in PKG.rglob('*') if p.is_file()}
assert actual==set(rows)|{'SHA256SUMS.txt'}
(OUT/'package.json').write_text(json.dumps(dict(passed=True,files=rows,manifestSHA=sha(PKG/'SHA256SUMS.txt'),packageFiles=len(actual),frozenUntouched=True),indent=2),'utf8')
for folder in ('Plugins/WayfarerRuntime/Source/WayfarerRuntime','Tools/Workflow','Tools/Session370'):
 for p in (LAB/folder).rglob('*'):
  if p.is_file() and p.suffix in ('.cpp','.inl','.h','.cs','.py'):
   dest=OUT/'backup'/p.relative_to(LAB);dest.parent.mkdir(parents=True,exist_ok=True)
   if not dest.exists():dest.write_bytes(p.read_bytes())
note='''## MAIN388 · UI-12 演练局部动效（Codex，2026-11-06）

只读核对 staging-motion e076defc…，P0 已安装。仅接状态底带180ms、当前琥珀动作160ms两条绘制装饰；独立播放器，共用减少动态开关，不改变输入几何、命令、灯、玩法或存档。暂停/结果/重开/切视/尺寸变化清除，恢复不补播；同一提示快速重入保持当前亮度。

独占 WorkbenchMotion、PracticeHUD387、ClientHUD 局部及 Review388。先原生无图形和作者只读浏览器复核，再普通 Shipping 两档时序实拍、原操作链与货运航行，全部通过后更新桌面/编辑器。冻结包、Unity、个人存档不访问或修改；所有图形启动仍需无用户游戏且20秒GPU≤15%。当前尚未安装，证据写Review388。

**给Claude（先行）**：P0和staging-motion保持冻结，无需重出。先用Review387/originals-for-claude.json的同版原图更新三灯遮挡核对，去掉镜像估计，仅交增量记录。随后完整核对进入演练、暂停、重新演练和返回开始界面的连续操作，按《玩家界面文案必读》只报可复现的重复说明、焦点或退出问题与最小建议；备用检查同一路径减少动态和键盘终态，不重复布局/渲染。没有问题不为保持忙碌改页面；N374-01仍随下一次实际UI-11交付。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
 s=p.read_text('utf-8-sig');assert '## MAIN388' not in s;i=s.index('## MAIN387');p.write_text(s[:i]+note+s[i:],'utf8')
print(json.dumps(dict(passed=True,files=len(actual))))
