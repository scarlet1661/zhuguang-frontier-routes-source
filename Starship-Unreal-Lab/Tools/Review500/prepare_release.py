"""Incremental hall acceptance and diagnosis; prior economic campaign is retained."""
import shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review500';T=Path(__file__).parent
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import insert_before
H=L/'Automation/Work/Release382Assets';S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
def save(p,data):
    q=E/'release-before'/p.relative_to(L);assert not q.exists();q.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():shutil.copy2(p,q)
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    return dict(path=p.relative_to(L).as_posix(),before=sha(q) if q.exists() else None,after=sha(p))
rows=[];a=read(E/'native/assets.json');assert a['passed']
assets=read(L/'Automation/Evidence/Review497/asset-integration.json')
for n,h in a['assets'].items():
    assert sha(H/n)==h and not (L/n).exists();rows.append(save(L/n,(H/n).read_bytes()));assets['assets'][n]=h
p=L/'Content/Industrial495/Data/assembly.json';d=read(p)
for r in d['pieces']:
    if r['id'] in ('industrial_exchange/interior/001','industrial_exchange/interior/006'):
        r['asset']='/Game/Industrial495/Interior/'+('SM_W06I_HallFloor' if r['id'].endswith('001') else 'SM_W06I_HallWalls')
import json
rows.append(save(p,json.dumps(d,ensure_ascii=False,indent=2).encode('utf8')));assets['data'][str(p.relative_to(L))]=sha(p)
write(E/'asset-integration.json',assets)
p=S/'WayfarerVesselInterior.cpp';b=p.read_text('utf8');old='return Fail(TEXT("invalid vessel light: ")+Id);'
assert b.count(old)==1
b=b.replace(old,'return Fail(FString::Printf(TEXT("invalid vessel light: %s type=%s duplicate=%d direction=%s norm2=%.9f intensity=%.6f range=%.3f cone=%.3f"),*Id,*Type,LightIds.Contains(Id),*Direction.ToString(),Direction.SizeSquared(),Intensity,Range,Cone));')
rows.append(save(p,b.encode('utf8')))
# Keep north photometry unchanged; make industrial work lights explicit and legible.
p=S/'WayfarerStationInterior.cpp';b=p.read_text('utf8');old='L->SetMobility(EComponentMobility::Movable);L->SetRelativeLocation(At);L->SetIntensity(2500);'
assert b.count(old)==1
b=b.replace(old,'L->SetMobility(EComponentMobility::Movable);L->SetRelativeLocation(At);\n        if(Industrial){L->SetUseInverseSquaredFalloff(true);L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(600);}\n        else L->SetIntensity(2500);')
rows.append(save(p,b.encode('utf8')))
p=S/'WayfarerPackageAudit.cpp';b=p.read_text('utf8');a='#include "WayfarerLoading494Audit.inl"';assert b.count(a)==1
b=b.replace(a,a+'\n#include "WayfarerHall501Audit.inl"')
a='    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerInterstellar492")))'
assert b.count(a)==1
b=b.replace(a,'    if(Phase==126&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerHall501"))){if(auto Result=Hall501(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary industrial hall material and lighting"),B(Result,"passed"));Finish(R);}return;}\n'+a)
rows.append(save(p,b.encode('utf8')))
# Only release asset manifests vary; base author packages remain read-only.
p=L/'Tools/UI298/release.py';b=p.read_text('utf8');a="'Review497/asset-integration.json' if version>=498 else 'Review496/asset-integration.json'";assert b.count(a)==1
b=b.replace(a,"'Review500/asset-integration.json' if version>=501 else "+a);rows.append(save(p,b.encode('utf8')))
p=L/'Tools/Session370/capture.py';b=p.read_text('utf8')
b=b.replace('def campaign_flags(version):','def campaign_flags(version):\n    if version==501:return [\'-WayfarerDisplay494\',\'-WayfarerHall501\']')
a="normal_roots = {";assert b.count(a)==1;b=b.replace(a,a+"\n            (LAB/'Automation/Evidence/Review500/normal').resolve(): (501, 'Review500'),")
b=b.replace('normal_version in (494,497,498,499)','normal_version in (494,497,498,499,501)').replace('normal_version in (497,498,499)','normal_version in (497,498,499,501)').replace('({108},{126,127},{125,126,127})','({108},{126},{126,127},{125,126,127})')
rows.append(save(p,b.encode('utf8')))
write(E/'release-integration.json',dict(task='MAIN501',files=rows,installed=False,scope='Industrial hall private materials, industrial-only lighting, diagnostic error details and two-view optical audit. No economy/navigation/schema change.'))
# Use an actual earlier ordinary-client snapshot, without changing any state values.
r=read(L/'Automation/Evidence/Review499/client/terminal/shipping/720/phase-126.json')['presentationMetrics']
sample=next(x for x in r['samples'] if x['file']=='industrial-port.png')
write(E/'industrial-seed.json',sample['state'])
block='''## MAIN501 · 大厅材质与实拍阻断修复（Codex，2026-11-13）

MAIN498大厅32文件及两FBX边界独立通过，六私有资产隔离导入/重开通过，几何/法线/槽位/碰撞保持。MAIN499两档完整制造、跨星系、柜台交易拒写重试、步行和跨进程返航通过；实拍柜台过暗，C03灯光启动报错，故不发布。失败与24张预算保留，不改成通过。

本次仅补大厅入口/柜台和C03甲板各两档；复用499交易航行证据，不重跑整链。原生读取同一C03灯光参数及完整Scene.Build已通过，正在核对Shipping编译差异；不放宽校验。工业港四盏作业灯明确光度单位并校准，北辰/曝光不变。大厅六私有资产接入源工程候选，桌面和已安装编辑器保持483。已清489100233字节重复备份，恢复源逐项保留。

Claude仍执行MAIN500两块导向牌与只读路线核对，无范围变化、不重复派工。个人档完全不访问，Unity/冻结包不改，普通令牌无窗口输入。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    insert_before(p,'## MAIN500 · 接收大厅材质',block,identity='## MAIN501 · 大厅材质与实拍阻断修复')
print('MAIN501 source/asset delta staged; desktop remains MAIN483.')
