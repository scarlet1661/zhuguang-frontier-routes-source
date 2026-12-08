#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameplay.h"
#include "WayfarerManufacturingPanel.h"
#include "WayfarerRoutePreview.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
Map Read(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return Parse(T);}
struct FReadGame {
    FWayfarerCargo Cargo;TUniquePtr<FWayfarerGameplay> G;int Writes=0;
    FReadGame(const Map& D){G=MakeUnique<FWayfarerGameplay>(D,Cargo,[this](const Map&){++Writes;return false;},[](int,int){return 99;});
        G->Session.InterstellarCandidate=G->Session.RapidQuantumCandidate=true;G->External=true;G->Resume();Cargo.Sync(D);}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF489_FIXED"))!=TEXT("MAIN489")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF489_OUT")),Prior=FPlatformMisc::GetEnvironmentVariable(TEXT("WF489_PRIOR"));
    bool Passed=true;List Checks;
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("ENTRY489 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));};
    Map Frames=Make();
    auto Capture=[&](const char* Id,const Map& D){Set(Frames,Id,D);};
    FReadGame Home(Read(Prior/TEXT("installed-core.json"))),Foreign(Read(Prior/TEXT("foreign-docked.json"))),Before(Read(Prior/TEXT("before-manufacture.json"))),Work(Read(Prior/TEXT("working.json"))),Cold(Read(Prior/TEXT("cold-regression.json")));
    Check(TEXT("five snapshots remain valid with real installed or in-progress ownership"),Home.G->Session.IsValid()&&Foreign.G->Session.IsValid()&&Before.G->Session.IsValid()&&Work.G->Session.IsValid()&&Cold.G->Session.IsValid());
    const auto ForeignState=Json(Foreign.G->Session.Data());
    auto Route=WFRoutePreview::ForSession(Foreign.G->Session,TEXT("silent_relay"));Capture("route-with-core",Route);
    Check(TEXT("installed ship at corridor endpoint sees valid return and truthful duration only"),B(Route,"valid")&&B(Route,"visible")&&B(Route,"interstellar")&&N(Route,"durationSeconds")==28&&!Has(Route,"straightMetres")&&!Has(Route,"quantumMetres"));
    Check(TEXT("cross-system caption and detail never fabricate a coordinate distance"),WFRoutePreview::Summary(Route)==TEXT("跨星系跃迁 · 约 28秒")&&!WFRoutePreview::Detail(Route).Contains(TEXT("km")));
    Check(TEXT("remote ports are hidden rather than offered as direct cross-system flights"),!B(WFRoutePreview::ForSession(Foreign.G->Session,TEXT("haven")),"visible")&&!B(WFRoutePreview::ForSession(Home.G->Session,TEXT("industrial_exchange")),"visible"));
    Foreign.G->Session.ReadOnly=true;Route=WFRoutePreview::ForSession(Foreign.G->Session,TEXT("silent_relay"));Capture("route-readonly",Route);
    Check(TEXT("readonly endpoint keeps route visible but disables commitment with one reason"),B(Route,"visible")&&!B(Route,"valid")&&S(Route,"reason")==TEXT("只读存档无法启航。"));Foreign.G->Session.ReadOnly=false;
    Foreign.G->Session.InterstellarCandidate=false;
    Check(TEXT("unpublished feature gate hides corridor choice"),!B(WFRoutePreview::ForSession(Foreign.G->Session,TEXT("silent_relay")),"visible"));Foreign.G->Session.InterstellarCandidate=true;
    const auto Input=Read(Prior/TEXT("inputs.json"));const auto SeedPath=S(M(Input,"seed"),"path");FReadGame NoCore(Read(SeedPath));
    Route=WFRoutePreview::ForSession(NoCore.G->Session,TEXT("industrial_exchange"));Capture("route-needs-core",Route);
    Check(TEXT("restored source without core sees disabled destination and exact requirement"),B(Route,"visible")&&!B(Route,"valid")&&S(Route,"reason")==TEXT("需安装跃迁核心。"));
    bool Local=true;for(const FString Id:{TEXT("relay"),TEXT("agri_surface"),TEXT("haven")}){
        const auto A=WFRoutePreview::ForSession(Home.G->Session,Id),B0=WFRoutePreview::Query(Home.G->Session.Dock(),Id,true);Local&=Equal(V(A).Data,V(B0).Data);}
    Check(TEXT("existing local route previews are returned unchanged"),Local);
    FWayfarerManufacturingPanel Panel;Panel.SelectRecipe(TEXT("jump_core_v1"));
    auto View=Panel.Read(*Before.G);Capture("factory-core-browse",View);
    Check(TEXT("core selected in existing factory reads actual quantity fee space and action"),S(View,"recipe")==TEXT("jump_core_v1")&&I(View,"inputUnits")==8&&I(View,"fee")==600&&I(View,"space")==4&&S(View,"action")==TEXT("module:quote"));
    Check(TEXT("quote opens without transaction and cancel returns to selected core"),Panel.Preview(*Before.G)&&B(Panel.Read(*Before.G),"quoted"));Capture("factory-core-quote",Panel.Read(*Before.G));Panel.Cancel();
    Check(TEXT("changing products clears previous quote and restores original cold values"),([&](){Panel.SelectRecipe(TEXT("cold_chain_v1"));auto V0=Panel.Read(*Before.G);return !B(V0,"quoted")&&I(V0,"inputUnits")==4&&I(V0,"fee")==150&&S(V0,"recipe")==TEXT("cold_chain_v1");})());
    View=Panel.Read(*Work.G);Capture("factory-core-working",View);
    Check(TEXT("existing core job identifies itself even after selecting cold component"),B(View,"active")&&S(View,"recipe")==TEXT("jump_core_v1")&&I(View,"space")==4&&I(View,"remaining")==2);
    Panel.SelectRecipe(TEXT("jump_core_v1"));View=Panel.Read(*Home.G);Capture("factory-core-owned",View);
    Check(TEXT("installed core is owned not offered for another charge"),B(View,"owned")&&S(View,"phase")==TEXT("owned")&&!B(View,"canAct")&&I(View,"space")==4&&!Has(View,"action"));
    View=Panel.Read(*Cold.G);Capture("factory-cold-owner-selects-core",View);
    Check(TEXT("owning cold component alone does not mark the core installed"),!B(View,"owned")&&S(View,"recipe")==TEXT("jump_core_v1"));
    Before.G->Session.ReadOnly=true;View=Panel.Read(*Before.G);Capture("factory-readonly",View);
    Check(TEXT("readonly factory reason disables core quote at its action"),!B(View,"canAct")&&S(View,"reason")==TEXT("只读存档无法制造或安装。")&&!Panel.Preview(*Before.G));
    Check(TEXT("all preview interactions leave saved state and writers untouched"),Home.Writes+Foreign.Writes+Before.Writes+Work.Writes+Cold.Writes+NoCore.Writes==0&&Json(Foreign.G->Session.Data())==ForeignState);
    auto Save=[&](const TCHAR* Name,const Map& D){FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    Save(TEXT("panel-snapshots.json"),Frames);
    Save(TEXT("entry-result.json"),Make({{"task","MAIN489"},{"passed",Passed},{"checks",Checks},{"gpuVerified",false},{"installed",false},
        {"scope","Read-only session route/factory presentation with actual MAIN488 fixtures; Slate code compiled, not rendered or clicked."}}));return Passed?0:7;
}
