"""Verify the frozen UI candidate; register and back up the bounded MAIN387 implementation."""
from pathlib import Path
import hashlib,json
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review387';OUT.mkdir(parents=True,exist_ok=True)
PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-p0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(PKG/'SHA256SUMS.txt')=='26c531fa21f36a3070f2fc80072ca5a88faeb6feb611a20c86a11b90af8cb462'
rows=[]
for line in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
 if not line.strip():continue
 digest,name=line.split(maxsplit=1);p=PKG/name.lstrip('* ')
 assert p.resolve().is_relative_to(PKG.resolve()) and sha(p)==digest,(name,sha(p))
 rows.append(dict(path=name,sha256=digest))
assert len(list(PKG.rglob('*')))>len(rows)
(OUT/'package.json').write_text(json.dumps(dict(passed=True,files=rows,manifestSHA=sha(PKG/'SHA256SUMS.txt'),packageFiles=sum(p.is_file() for p in PKG.rglob('*')),frozenUntouched=True),ensure_ascii=False,indent=2),'utf8')
def change(path,a,b):
 p=LAB/path;s=p.read_text('utf-8-sig');assert s.count(a)==1,(path,a[:60])
 backup=OUT/'backup'/path;backup.parent.mkdir(parents=True,exist_ok=True)
 if not backup.exists():backup.write_bytes(p.read_bytes())
 p.write_text(s.replace(a,b),'utf8')
CPP='Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerClientHUD.cpp'
change(CPP,'    FString StructureKey()const{','    FString StructureKey()const{')
p=LAB/CPP;s=p.read_text('utf8');a=s.index('        if(Runtime->PursuitPractice.IsSet()&&Runtime->PursuitPractice->Patch.IsSet()){',s.index('    FString StructureKey()const{'));b=s.index('        if(Runtime->PursuitPractice.IsSet())return',a)
s=s[:a]+'        if(Runtime->PursuitPractice.IsSet()&&Runtime->PursuitPractice->Patch.IsSet())return PatchStructure387();\n'+s[b:]
s=s.replace('auto& G=*Runtime->Game;ReadPresentation(G);','auto& G=*Runtime->Game;ReadPresentation(G);UpdatePatch387();')
s=s.replace('ReadPresentation(*Runtime->Game);BuildTree(StructureKey());','ReadPresentation(*Runtime->Game);UpdatePatch387();BuildTree(StructureKey());')
s=s.replace('#include "WayfarerWorkbench298.inl"','#include "WayfarerWorkbench298.inl"\n#include "WayfarerPracticeHUD387.inl"')
s=s.replace('        if(Runtime->PursuitPractice.IsSet()){\n            auto Body=', '        if(Runtime->PursuitPractice.IsSet()&&Runtime->PursuitPractice->Patch.IsSet()){BuildPatch387();return;}\n        if(Runtime->PursuitPractice.IsSet()){\n            auto Body=')
s=s.replace('    bool SetAuditIconsMissing(bool Value)', '    Map AuditPractice387(){RefreshStructure();return InspectPatch387();}\n    bool AuditPracticeKey387(bool Repeat){if(!WFPackageAudit::Requested())return false;return OnPreviewKeyDown(GetCachedGeometry(),FKeyEvent(EKeys::Escape,FModifierKeysState(),0,Repeat,0,0)).IsEventHandled();}\n    bool SetAuditIconsMissing(bool Value)')
s+='\nWFData::Map AWayfarerClientHUD::AuditPractice387(){return Interface.IsValid()?StaticCastSharedPtr<SWayfarerClient>(Interface)->AuditPractice387():WFData::Make();}\nbool AWayfarerClientHUD::AuditPracticeKey387(bool Repeat){return Interface.IsValid()&&StaticCastSharedPtr<SWayfarerClient>(Interface)->AuditPracticeKey387(Repeat);}\n'
p.write_text(s,'utf8')
change('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerClientHUD.h','    bool AuditTitleKeys(bool Protected);','    bool AuditTitleKeys(bool Protected);\n    WFData::Map AuditPractice387();\n    bool AuditPracticeKey387(bool Repeat);')
change('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl','EBenchControl Role=EBenchControl::Action){\n        const auto Ink=','EBenchControl Role=EBenchControl::Action,int FontSize=19){\n        const auto Ink=')
change('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerWorkbench298.inl','.Text(T(Caption)).Font(Style(19))','.Text(T(Caption)).Font(Style(FontSize))')
note='''## MAIN387 · UI-12 紧凑抢修演练 HUD（Codex，2026-11-06）

只读验收作者 staging-p0 26c531fa…：统一“接应区”及六处状态文案；只替换 patch 演练 Pane298，其它演练和正式玩法不改。左下状态卡、固定四列动作、右下暂停/结果页；缺席动作是固定 SBox/SNullWidget，不创建可点隐藏按钮；共用 BenchButton 防双击，点击后焦点回游戏视口。CrewBlocked 以 P.Elapsed 连续0.5s去抖，数值不进结构键，无存档或新键位。

先原生无图形/输入回归，再普通 Shipping 两档实际状态、暂停/失焦、双击、进入/错过及正常货运航行；通过后更新编辑器与桌面。开工无用户游戏、GPU约7.5%，每次图形启动仍走连续20秒门禁。作者冻结包/Unity/个人档不读写，独占 ClientHUD 的 patch 分支及 Review387。尚未安装；源码和实际证据分别记录，不用作者检查数代替实机。

**给Claude**：保持P0冻结，先按Review386原图与SHA核白灯遮挡，不重复制作已有交互。接续MAIN386局部动效完整阶段（可中断、减少动态、不改变命令与点击区），备用做同样板的键盘/焦点/减少动态终态核对，合并交付；不渲染长片、不改世界/模型。确有实拍阻断再新目录最小修复。N374-01留下一次实际UI-11。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
 s=p.read_text('utf-8-sig');assert '## MAIN387' not in s;i=s.index('## MAIN386');p.write_text(s[:i]+note+s[i:],'utf8')
print('Frozen package verified; MAIN387 registered and source backed up.')
