"""Player entry points for the verified isolated manufacturing/corridor candidate."""
import hashlib,json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;C=H/'candidate';SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not C.exists()
shutil.copytree(L/'Tools/Interstellar488/candidate',C)
B=json.loads((L/'Tools/Interstellar488/baseline.json').read_text('utf-8'))
for n in ('Private/WayfarerManufacturing446.inl','Private/WayfarerClientHUD.cpp','Private/WayfarerRoutePreview.cpp','Public/WayfarerRoutePreview.h'):
    shutil.copy2(SRC/n,C/n);B[n]=hashlib.sha256((SRC/n).read_bytes()).hexdigest()
(H/'baseline.json').write_text(json.dumps(B,indent=2)+'\n',encoding='utf-8',newline='\n')
def edit(n,reps):
    p=C/n;s=p.read_text('utf-8')
    for a,b in reps:
        assert s.count(a)==1,(n,a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8',newline='\n')
edit('Public/WayfarerRoutePreview.h',[
 ('// Read-only stellar planning.', 'class FWayfarerSession;\n\n// Read-only stellar planning.'),
 ('WAYFARERRUNTIME_API FString Summary', 'WAYFARERRUNTIME_API WFData::Map ForSession(const FWayfarerSession& Session,const FString& Destination);\nWAYFARERRUNTIME_API FString Summary')])
edit('Private/WayfarerRoutePreview.cpp',[
 ('#include "WayfarerRoutePreview.h"', '#include "WayfarerRoutePreview.h"\n#include "WayfarerSession.h"\n#include "WayfarerInterstellar.h"\n#include "WayfarerManufacturing.h"\n#include "WayfarerRelayProject.h"'),
 ('FString WFRoutePreview::Summary', '''Map WFRoutePreview::ForSession(const FWayfarerSession& Session,const FString& Destination)
{
    const auto Origin=Session.Dock();
    const auto From=WFInterstellar::SystemForPort(Origin),To=WFInterstellar::SystemForPort(Destination);
    if(From.IsEmpty()||To.IsEmpty()||From==To)return Query(Origin,Destination,Session.RapidQuantumCandidate);
    auto Result=Make({{"valid",false},{"visible",false},{"interstellar",true},{"reason","当前港没有这条跨星系航道。"}});
    const auto Plan=WFInterstellar::CorridorPlan(Origin,Destination);
    if(!Session.InterstellarCandidate||!Plan.Valid)return Result;
    Set(Result,"visible",true);Set(Result,"origin",Origin);Set(Result,"destination",Destination);
    Set(Result,"durationSeconds",Plan.Duration());
    const auto E=M(Session.Data(),"economy");FString Why;
    if(!WFRelayProject::Online(E))Why=TEXT("需先恢复寂静中继站。");
    else if(!WFManufacturing::OwnedJump(E))Why=TEXT("需安装跃迁核心。");
    else if(Session.ReadOnly)Why=TEXT("只读存档无法启航。");
    else if(!Session.FreeFlight())Why=TEXT("请先完成当前委托。");
    Set(Result,"valid",Why.IsEmpty());Set(Result,"reason",Why);
    return Result;
}
FString WFRoutePreview::Summary'''),
 ('    return S(Preview,"destinationType")', '    if(B(Preview,"interstellar"))return TEXT("跨星系跃迁 · 约 ")+Seconds(N(Preview,"durationSeconds"));\n    return S(Preview,"destinationType")'),
 ('    return TEXT("两港直线距离 ")','    if(B(Preview,"interstellar"))return TEXT("准备、跃迁及退出约 ")+Seconds(N(Preview,"durationSeconds"))+TEXT("，离港与停靠另计。");\n    return TEXT("两港直线距离 ")')])
edit('Private/WayfarerManufacturing446.inl',[
 ('        const auto View=ModulePanel446.Read(G);', '''        if(FactoryProduct446==TEXT("jump"))ModulePanel446.SelectRecipe(TEXT("jump_core_v1"));
        else if(FactoryProduct446==TEXT("module"))ModulePanel446.SelectRecipe(TEXT("cold_chain_v1"));
        const auto View=ModulePanel446.Read(G);'''),
 ('if(FactoryProduct446.IsEmpty())FactoryProduct446=B(View,"active")?TEXT("module"):TEXT("parts");', '''if(FactoryProduct446.IsEmpty())FactoryProduct446=B(View,"active")?(S(View,"recipe")==TEXT("jump_core_v1")?TEXT("jump"):TEXT("module")):TEXT("parts");
        if(B(View,"active")&&FactoryProduct446!=TEXT("parts"))FactoryProduct446=S(View,"recipe")==TEXT("jump_core_v1")?TEXT("jump"):TEXT("module");
        const bool Jump=FactoryProduct446==TEXT("jump");'''),
 ('for(FString Id:{TEXT("parts"),TEXT("module")}){','for(FString Id:{TEXT("parts"),TEXT("module"),TEXT("jump")}){\n            if(Id==TEXT("jump")&&!G.Session.InterstellarCandidate)continue;'),
 ('Id==TEXT("parts")?TEXT("工程配件"):TEXT("冷链组件")', 'Id==TEXT("parts")?TEXT("工程配件"):Id==TEXT("jump")?TEXT("跃迁核心"):TEXT("冷链组件")'),
 ('if(FactoryProduct446!=TEXT("module"))','if(FactoryProduct446==TEXT("parts"))'),
 ('        if(!FactoryPreview446)FactoryPreview446', '        if(!Jump){\n        if(!FactoryPreview446)FactoryPreview446'),
 ('        Line(Detail,TEXT("冷链组件"),30);', '        Line(Detail,TEXT("冷链组件"),30);'),
 ('FactoryPreview446.ToSharedRef()]]]];','FactoryPreview446.ToSharedRef()]]]];\n        }else{if(FactoryPreview446)FactoryPreview446->Suspend();Line(Detail,TEXT("跃迁核心"),30);\n            Line(Detail,TEXT("解锁跨星系航道"),22);Row298(Detail,TEXT("占用货舱"),TEXT("4 U"));}'),
 ('            Line(Detail,TEXT("已拥有"),22);','            Line(Detail,Jump?TEXT("本船已安装"):TEXT("已拥有"),22);\n            if(Jump)return;')])
edit('Private/WayfarerClientHUD.cpp',[
 ('FactoryProduct446==TEXT("module")&&', '(FactoryProduct446==TEXT("module")||FactoryProduct446==TEXT("jump"))&&'),
 ('const auto Preview=WFRoutePreview::Query(G.Flight.State.Dock,Place.Id,G.Session.RapidQuantumCandidate);', '''const auto Preview=WFRoutePreview::ForSession(G.Session,Place.Id);
                        if(B(Preview,"interstellar")&&!B(Preview,"visible"))continue;
                        const FString RouteCaption=B(Preview,"interstellar")?WFRoutePreview::Summary(Preview):WFUI225::RouteRow(G.Flight.State.Dock,Place.Id,G.Session.RapidQuantumCandidate);'''),
 ('TEXT(" · ")+WFUI225::RouteRow(G.Flight.State.Dock,Place.Id,G.Session.RapidQuantumCandidate)', 'TEXT(" · ")+RouteCaption'),
 ('const auto Selected=WFRoutePreview::Query(G.Flight.State.Dock,G.Flight.Destination,G.Session.RapidQuantumCandidate);','const auto Selected=WFRoutePreview::ForSession(G.Session,G.Flight.Destination);')])
print('MAIN489 isolated player entry overlay prepared')
