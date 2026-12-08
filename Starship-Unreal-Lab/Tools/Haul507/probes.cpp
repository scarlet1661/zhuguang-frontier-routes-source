#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerNpcHaul.h"
#include "WayfarerFleet.h"
#include "WayfarerBusiness.h"
#include "WayfarerEconomy.h"
#include "WayfarerShipyardPanel.h"
#include "WayfarerReliabilityAudit.h"
#include "WayfarerContractAudit.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerGameplay> G;FWayfarerCargo Cargo;bool WriteOk=true;
    FRun(const FString& P):Root(P){Open();}
    void Open(){G.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto D=Store->Load();Cargo=FWayfarerCargo();
        G=MakeUnique<FWayfarerGameplay>(D,Cargo,[this](const Map& R){return WriteOk&&Store->Persist(R);});
        G->Session.ReadOnly=Store->ReadOnly;G->Session.VesselCandidate=G->Session.ShipbuildingCandidate=true;
        G->Resume();G->External=true;G->Feet=FVector3f(1.3,.08,1.4);}
    Map D(){return G->Session.Data();}Map E(){return M(D(),"economy");}
    bool Seed(const Map& D){if(!Store->Persist(D))return false;Open();return G->Session.IsValid();}
    // Transaction endpoints only. Ordinary Shipping verifies actual travel separately.
    bool Move(const FString& Port){auto F=FWayfarerSession::FlightFrom(D());F.Dock.Empty();
        if(!G->Session.SaveFlight(FWayfarerSession::FlightData(F)))return false;
        F.Dock=F.SceneContext=Port;F.Position=FWayfarerFlight::Port(Port);
        if(!G->Session.SaveFlight(FWayfarerSession::FlightData(F)))return false;Open();return true;}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF507_FIXED"))!=TEXT("MAIN507")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF507_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF507_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF507_PHASE"));
    bool Passed=true;List Checks;const FString Target=TEXT("commissioned-1");
    auto Save=[&](const FString& Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("HAUL507 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(Mode+TEXT("-result.json"),Make({{"passed",Passed},{"checks",Checks},{"personalSaveAccessed",false},{"gpuVerified",false},{"flightEndpoints","Synthetic session checkpoints, not flight acceptance"}}));return Passed?0:7;};
    FRun F(Root/TEXT("save_haul"));FWayfarerShipyardPanel Panel;
    auto Frame=[&](const FString& Name){Save(Name+TEXT("-state.json"),F.D());Save(Name+TEXT("-panel.json"),Panel.Read(*F.G));};
    if(Mode==TEXT("start")){
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF507_SEED"))));
        if(!Check(TEXT("existing earned second ship seed remains valid without migration on load"),F.Seed(Seed)&&I(F.D(),"credits")==1062&&I(F.D(),"state_schema")==19))return Finish();
        Frame(TEXT("idle"));
        Check(TEXT("current driving ship and missing ship cannot be dispatched"),!B(F.G->Session.HaulQuote(TEXT("haul_dispatch"),WFFleet::Active(F.E())),"ok")&&!B(F.G->Session.HaulQuote(TEXT("haul_dispatch"),TEXT("absent")),"ok"));
        if(!Check(TEXT("existing fleet panel quotes one spare ship with fee 150 and unchanged balance"),Panel.Preview(*F.G,TEXT("haul_dispatch"),0,Target)&&I(F.D(),"credits")==1062&&I(M(Panel.Read(*F.G),"quote"),"afterCredits")==912))return Finish();
        Frame(TEXT("quote"));const auto Q=Clone(M(Panel.Read(*F.G),"quote"));const auto Before=Json(F.D()),Disk=Read(F.Store->Path());F.WriteOk=false;
        Check(TEXT("dispatch refusal retains quote money vessel and exact disk"),!Panel.Confirm(*F.G)&&Panel.Quoted()&&Before==Json(F.D())&&Disk==Read(F.Store->Path())&&!WFNpcHaul::Reserved(F.E(),Target));
        Frame(TEXT("dispatch-refused"));F.Open();F.WriteOk=true;Panel.Cancel();
        if(!Check(TEXT("reopen original action dispatches once and reserves ship atomically"),Before==Json(F.D())&&Panel.Preview(*F.G,TEXT("haul_dispatch"),0,Target)&&Panel.Confirm(*F.G)&&I(F.D(),"credits")==912&&WFNpcHaul::Reserved(F.E(),Target)&&!F.Cargo.Busy()))return Finish();
        Check(TEXT("duplicate old quote and second click cannot charge twice"),!Panel.Confirm(*F.G)&&!F.G->Session.ConfirmHaul(Q).Ok&&I(F.D(),"credits")==912);
        Check(TEXT("assigned vessel cannot be switched or dispatched a second time"),!B(F.G->Session.VesselQuote(Target),"ok")&&!B(F.G->Session.HaulQuote(TEXT("haul_dispatch"),Target),"ok"));
        TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v28-*")),true,false);bool Archived=false;
        for(const auto& N0:Archives)Archived|=Read(FPaths::GetPath(F.Store->Path())/N0)==Disk;
        Check(TEXT("first dispatch preserves byte-exact schema19 recovery envelope"),Archived&&I(F.D(),"state_schema")==26);
        Frame(TEXT("outbound"));return Finish();
    }
    if(Mode==TEXT("continue")){
        if(!Check(TEXT("second process restores one dispatch and no offline progress"),I(F.D(),"credits")==912&&I(WFNpcHaul::Status(F.D()),"remaining")==2&&WFNpcHaul::Reserved(F.E(),Target)))return Finish();
        const auto Before=Json(F.D());for(int J=0;J<4;J++){F.G->Session.Flush();F.Open();}
        Check(TEXT("idle flush and repeated reopen never advance the haul"),Before==Json(F.D())&&I(WFNpcHaul::Status(F.D()),"remaining")==2&&!B(F.G->Session.HaulQuote(TEXT("haul_collect"),Target),"ok"));
        if(!Check(TEXT("first distinct arrival changes outbound to returning without payment"),F.Move(TEXT("relay"))&&I(WFNpcHaul::Status(F.D()),"remaining")==1&&I(F.D(),"credits")==912))return Finish();
        Frame(TEXT("returning"));
        const auto Cycle=I(M(F.E(),"market"),"cycle");F.G->Session.SaveFlight(FWayfarerSession::FlightData(FWayfarerSession::FlightFrom(F.D())));
        Check(TEXT("same berth checkpoint is not another arrival"),I(M(F.E(),"market"),"cycle")==Cycle&&I(WFNpcHaul::Status(F.D()),"remaining")==1);
        if(!Check(TEXT("second arrival returns ship without automatic income or renewal"),F.Move(TEXT("haven"))&&I(WFNpcHaul::Status(F.D()),"remaining")==0&&I(F.D(),"credits")==912))return Finish();
        Frame(TEXT("ready"));
        if(!Check(TEXT("returned job is explicitly quoted for settlement"),Panel.Preview(*F.G,TEXT("haul_collect"),0,Target)))return Finish();
        F.WriteOk=false;const auto Disk=Read(F.Store->Path());
        Check(TEXT("settlement refusal preserves payout reservation and original retry"),!Panel.Confirm(*F.G)&&Panel.Quoted()&&I(F.D(),"credits")==912&&WFNpcHaul::Reserved(F.E(),Target)&&Disk==Read(F.Store->Path()));
        Frame(TEXT("collect-refused"));return Finish();
    }
    if(Mode==TEXT("finish")){
        if(!Check(TEXT("third process preserves unpaid returned job"),I(F.D(),"credits")==912&&S(WFNpcHaul::Status(F.D()),"phase")==TEXT("ready")))return Finish();
        F.G->Session.ReadOnly=true;Check(TEXT("protected campaign cannot settle or create quote"),!Panel.Preview(*F.G,TEXT("haul_collect"),0,Target));F.G->Session.ReadOnly=false;
        if(!Check(TEXT("retry settles 650 once and releases only the assigned ship"),Panel.Preview(*F.G,TEXT("haul_collect"),0,Target)&&Panel.Confirm(*F.G)&&I(F.D(),"credits")==1562&&!WFNpcHaul::Reserved(F.E(),Target)&&B(F.G->Session.VesselQuote(Target),"ok")))return Finish();
        Check(TEXT("second confirmation has no transaction"),!Panel.Confirm(*F.G)&&!B(F.G->Session.HaulQuote(TEXT("haul_collect"),Target),"ok"));
        Frame(TEXT("settled"));Save(TEXT("business.json"),WFBusiness::Summary(F.D()));
        Check(TEXT("ledger reports 500 net and keeps player cargo empty"),I(M(WFBusiness::Summary(F.D()),"ongoing"),"haulNet")==500&&WFEconomy::Units(F.E())==0);
        const auto Before=Json(F.D());F.Open();Check(TEXT("reopen keeps one result and no automatic next job"),Before==Json(F.D())&&!B(WFNpcHaul::Status(F.D()),"active")&&I(F.D(),"credits")==1562);
        auto Tamper=Clone(F.D());Set(A(M(Tamper,"economy"),"ledger").Last()->AsObject(),"delta",800);
        Check(TEXT("forged payout rejected by independent ledger replay"),!FWayfarerSession::Valid(Tamper)&&!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Tamper)));
        Tamper=Clone(F.D());Set(M(M(Tamper,"economy"),"npc_haul"),"next_id",99);
        Check(TEXT("forged job book rejected rather than silently reset"),!FWayfarerSession::Valid(Tamper));
        const auto Legacy=WFContractAudit::Run(),Storage=WFReliabilityAudit::Storage();Save(TEXT("contracts.json"),Legacy);Save(TEXT("storage.json"),Storage);
        Check(TEXT("unchanged signed contracts and SaveStore recovery still pass"),B(Legacy,"passed")&&B(Storage,"passed"));
        return Finish();
    }
    return 2;
}
