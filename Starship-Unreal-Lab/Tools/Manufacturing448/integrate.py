"""Promote accepted source into the development tree; desktop stays 441 until acceptance."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Manufacturing448'
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Manufacturing446')]
from Session370.capture import read,write,sha,sources
from Workflow.shared_markdown import insert_before
from overlay import build
assert not (E/'integration.json').exists(),'Inspect existing integration, do not overwrite it'
n=read(LAB/'Automation/Evidence/Manufacturing447/native-current.json');assert n['passed'] and n['productionSourceHashes']==sources()
candidate=build();changes={SRC/k:v for k,v in candidate.items()}
def edit(name,old,new,count=1):
    p=SRC/name;text=changes.get(p,p.read_bytes() if p.exists() else b'').decode('utf-8-sig')
    assert text.count(old)==count,(name,old,text.count(old))
    changes[p]=text.replace(old,new).encode('utf8')
edit('Public/WayfarerModelPreview.h','#include "Widgets/SCompoundWidget.h"','#include "Widgets/SCompoundWidget.h"\n#include "WayfarerData.h"')
edit('Public/WayfarerModelPreview.h','    void Suspend();','    WFData::Map Inspect()const{return WFData::Make({{"loaded",Capture!=nullptr},{"active",bool(Target)},{"captures",Captures},{"yaw",Yaw},{"pitch",Pitch},{"zoom",Zoom}});}\n    void Suspend();')
edit('Public/WayfarerModelPreview.h','    bool Dirty=true;','    int32 Captures=0;\n    bool Dirty=true;')
edit('Private/WayfarerModelPreview.cpp','Capture->CaptureScene();Dirty=false;LastCapture=Now;','Capture->CaptureScene();++Captures;Dirty=false;LastCapture=Now;')
edit('Public/WayfarerClientHUD.h','    WFData::Map AuditLayout()const;','    WFData::Map AuditLayout()const;\n    WFData::Map AuditManufacturingPreview(bool Exercise);')
edit('Private/WayfarerClientHUD.cpp','    Map AuditLayout()const{',(HERE/'preview-audit.inl').read_text('utf8')+'\n    Map AuditLayout()const{')
edit('Private/WayfarerClientHUD.cpp','WFData::Map AWayfarerClientHUD::AuditLayout()const{','WFData::Map AWayfarerClientHUD::AuditManufacturingPreview(bool Exercise){return WFPackageAudit::Requested()&&!IsRunningCommandlet()&&Interface.IsValid()?StaticCastSharedPtr<SWayfarerClient>(Interface)->AuditManufacturingPreview(Exercise):WFData::Make();}\nWFData::Map AWayfarerClientHUD::AuditLayout()const{')
edit('Private/WayfarerPackageAudit.cpp','#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerManufacturing.h"')
edit('Private/WayfarerPackageAudit.cpp','#include "WayfarerRapid441Audit.inl"','#include "WayfarerRapid441Audit.inl"\n#include "WayfarerManufacturing448Audit.inl"')
edit('Private/WayfarerPackageAudit.cpp','&&!FParse::Param(Cmd,TEXT("WayfarerRapid441"))','&&!FParse::Param(Cmd,TEXT("WayfarerRapid441"))&&!FParse::Param(Cmd,TEXT("WayfarerManufacturing448"))',2)
edit('Private/WayfarerPackageAudit.cpp','&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441"))','&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441"))&&!FParse::Param(FCommandLine::Get(),TEXT("WayfarerManufacturing448"))')
edit('Private/WayfarerPackageAudit.cpp','    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441")))',
     '    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerManufacturing448"))){if(auto Result=Manufacturing448(R,*Person)){PresentationMetrics=Result;Check(TEXT("manufacturing and real model preview"),B(Result,"passed"));Finish(R);}return;}\n    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRapid441")))')
changes[SRC/'Private/WayfarerManufacturing448Audit.inl']=(HERE/'audit.inl').read_bytes()
asset=read(LAB/'Automation/Evidence/Manufacturing446/model-native/asset.json');assert asset['passed'] and sha(Path(asset['path']))==asset['sha256']
target=LAB/'Content/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.uasset';assert not target.exists();changes[target]=Path(asset['path']).read_bytes()
records=[]
for p,data in changes.items():
    rel=p.relative_to(LAB);backup=E/'before'/rel
    if p.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
    records.append(dict(path=str(p),before=sha(p) if p.exists() else None,backup=str(backup) if p.exists() else None))
write(E/'integration-journal.json',dict(task='MAIN448',files=records,desktopUntouched=True,source='MAIN445/446/447 accepted overlay + current client-only audit'))
for p,data in changes.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
for row in records:row['after']=sha(Path(row['path']))
write(E/'integration.json',dict(task='MAIN448',files=records,sourceHashes=sources(),sourceIntegrated=True,assetIntegrated=True,desktopInstalled=False,editorModuleInstalled=False))
block='''## MAIN448 · 冷链组件制造与真实模型预览接入（Codex，2026-11-11，进行中）

上轮MAIN447已接受P2、修动态工期/详情512×384、补五状态与成本汇总，本轮不重做这些检查。首查无用户游戏、GPU瞬时1.536%，后续实拍仍走连续20秒≤15%门禁。现将已验22源及原生模型按原件SHA备份后合入开发工程；桌面/编辑器模块保持MAIN441直到同版普通客户端通过。

只补制造新增完整路径：启明报价/取消/拒写重试/实际卸料→一趟货运与回程使组件完工→回港安装拒写/重试→独立进程重进；复用445共享核心、迁移及446控制器证据。每档只三图：报价、保存失败（旋转后模型）、完工安装。内部Slate命中路径拖转/滚轮检查预览不改飞行/余额，静止捕获不增长；无OS键鼠或窗口。普通客户端和真实材质表现尚未验，不能发布。

Claude继续冻结UI16及模型，本轮无新增作者任务或返修。个人存档不访问，Unity、冻结包保持。工程回退清单Manufacturing448/integration-journal.json；验收和发布结果后续补本段。
'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN447 ·',block,identity='## MAIN448 · 冷链组件制造与真实模型预览接入')
print('Source and accepted preview asset integrated; desktop remains MAIN441.')
