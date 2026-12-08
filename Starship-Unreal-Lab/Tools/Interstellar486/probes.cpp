#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerSession.h"
#include "WayfarerSaveStore.h"
#include "WayfarerInterstellar.h"
#include "WayfarerQuantumNavigation.h"
#include "WayfarerRelayProject.h"
#include "WayfarerEconomy.h"
#include "WayfarerCatalog.h"
#include "WayfarerReliabilityAudit.h"
#include "WayfarerTransportAudit.h"
#include "WayfarerFarmTradeAudit.h"
#include "WayfarerMineTradeAudit.h"
#include "WayfarerRepairAudit.h"
#include "WayfarerEngineerAudit.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Hash/Blake3.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString Text;FFileHelper::LoadFileToString(Text,*P);return Text;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerSession> Session;
    bool WriteOk=true;int Writes=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){Store=FWayfarerSaveStore::Fixture(Root);auto D=Store->Load();Session=MakeUnique<FWayfarerSession>(D,[this](const Map& X){if(!WriteOk)return false;++Writes;return Store->Persist(X);},[](int,int){return 99;});Session->ReadOnly=Store->ReadOnly;}
    Map D()const{return Session->Data();}Map E()const{return M(D(),"economy");}
    bool Seed(const Map& X){if(!Store->Persist(X))return false;Session.Reset();Open();return Session->IsValid();}
    bool Depart(const FString& Target){auto F=FWayfarerSession::FlightFrom(D());F.SceneContext=Session->Dock();F.Dock.Empty();F.Position+=FVector3f(0,0,-100);return Session->DepartFree(FWayfarerSession::FlightData(F),Target);}
    bool Dock(const FString& Port){auto F=FWayfarerSession::FlightFrom(D());F.Dock=F.SceneContext=Port;F.Position=FWayfarerFlight::Port(Port);F.Yaw=F.Pitch=0;return Session->SaveFlight(FWayfarerSession::FlightData(F));}
    bool Begin(){return Session->BeginInterstellarTransfer(FWayfarerSession::FlightFrom(D()),S(M(D(),"flight"),"scene_context"));}
    bool Advance(double Seconds){while(Seconds>0){const double Step=FMath::Min(5.,Seconds);if(!Session->AdvanceInterstellarTransfer(Step))return false;Seconds-=Step;}return true;}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet()
{IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF486_FIXED"))!=TEXT("MAIN486")||
       !FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("processing268-marker.json")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF486_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF486_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF486_PHASE"));
    bool Passed=true;List Checks;
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("JUMP486 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"passed",Passed},{"task","MAIN486"},{"checks",Checks},{"fixtureRoot",Root},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false},{"scope","Real Session and SaveStore atomic transactions in synthetic campaigns. No actual flight renderer/input, admission cost, foreign trade or publication."}}));return Passed?0:7;};
    if(Mode==TEXT("core")){
        Save(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},
            {"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},
            {"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));
        return Finish();
    }
    FRun F(Root/TEXT("save_journey"));
    auto Transfer=[&](){return M(M(F.D(),"flight"),"interstellar_transfer");};
    auto SameAssets=[&](const Map& Before){return Equal(Get(Before,"credits"),Get(F.D(),"credits"))&&
        Equal(Get(M(Before,"economy"),"hold"),Get(F.E(),"hold"));};
    if(Mode==TEXT("native")){
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF486_SEED"))));
        if(!Check(TEXT("existing synthetic restored relay campaign loads without migration"),F.Seed(Seed)&&WFRelayProject::Online(F.E())&&I(F.D(),"state_schema")==16))return Finish();
        Check(TEXT("seed returned byte-equivalent from real SaveStore"),Json(F.D())==Json(Seed));
        // Place the independent fixture at the source port through session APIs;
        // this is preparation, not a claim that a renderer flew the local route.
        if(!Check(TEXT("source fixture retains earned money and ledger at restored relay"),F.Session->Stage()==TEXT("available")&&
           F.Session->ChooseDestination(TEXT("silent_relay")).Ok&&F.Depart(TEXT("silent_relay"))&&F.Dock(TEXT("silent_relay"))&&
           F.Session->Trade(F.Session->Quote(TEXT("parts"),1,true)).Ok))return Finish();
        const auto Before=Clone(F.D());const auto Disk=Read(F.Store->Path());Save(TEXT("before-jump.json"),Before);
        Check(TEXT("unapproved gameplay admission remains closed by default"),!F.Session->ChooseDestination(TEXT("industrial_exchange")).Ok&&Json(F.D())==Json(Before));
        F.Session->InterstellarCandidate=true;F.WriteOk=false;
        Check(TEXT("failed explicit opt-in preserves exact old envelope and configuration"),!F.Session->ChooseDestination(TEXT("industrial_exchange")).Ok&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==Disk);F.WriteOk=true;
        if(!Check(TEXT("explicit route selection upgrades only the synthetic campaign to schema23 envelope32"),F.Session->ChooseDestination(TEXT("industrial_exchange")).Ok&&I(F.D(),"state_schema")==23&&I(Parse(Read(F.Store->Path())),"version")==32&&SameAssets(Before)))return Finish();
        TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v25-*")),true,false);bool Exact=false;
        for(const auto& Name:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/Name)==Disk;
        Check(TEXT("version migration retains an exact older envelope archive"),Exact);
        Check(TEXT("jump cannot start at berth"),!F.Begin());
        if(!Check(TEXT("normal departure produces a valid clear entry without changing cargo or money"),F.Depart(TEXT("industrial_exchange"))&&SameAssets(Before)))return Finish();
        const auto Entry=Json(F.D()),EntryDisk=Read(F.Store->Path());F.WriteOk=false;
        Check(TEXT("failed corridor entry does not create a transfer"),!F.Begin()&&Json(F.D())==Entry&&Read(F.Store->Path())==EntryDisk);F.WriteOk=true;
        if(!Check(TEXT("retry creates one transfer and refuses repeated entry"),F.Begin()&&!F.Begin()))return Finish();
        const auto Started=Clone(F.D());Save(TEXT("started.json"),Started);
        auto Dropped=FWayfarerSession::FlightFrom(F.D());Dropped.InterstellarTransfer.Reset();
        Check(TEXT("generic checkpoint cannot discard an active crossing"),!F.Session->SaveFlight(FWayfarerSession::FlightData(Dropped)));
        if(!Check(TEXT("mid-crossing can pause durably with original context and market"),F.Advance(11)&&F.Session->SetInterstellarPaused(true)&&
           S(M(F.D(),"flight"),"scene_context")==TEXT("silent_relay")&&S(M(F.E(),"market"),"last_port")==TEXT("silent_relay")))return Finish();
        int Writes=F.Writes;const auto Frozen=Json(F.D());
        Check(TEXT("paused ticks and repeated pause write nothing and consume no voyage time"),F.Advance(50)&&F.Session->SetInterstellarPaused(true)&&Writes==F.Writes&&Json(F.D())==Frozen);
        Save(TEXT("outbound-paused.json"),F.D());
        {FRun C(Root/TEXT("save_cancel"));if(!Check(TEXT("cancellation fixture seeds exact entry checkpoint"),C.Seed(Started)))return Finish();
         const auto Snap=Json(C.D()),Bytes=Read(C.Store->Path());C.WriteOk=false;
         Check(TEXT("failed cancellation retains live transfer and disk"),!C.Session->CancelInterstellarTransfer()&&Json(C.D())==Snap&&Read(C.Store->Path())==Bytes);C.WriteOk=true;
         Check(TEXT("alignment cancellation commits once in origin and directs return to source port"),C.Session->CancelInterstellarTransfer()&&!C.Session->CancelInterstellarTransfer()&&S(C.D(),"destination")==TEXT("silent_relay")&&!Has(M(C.D(),"flight"),"interstellar_transfer")&&C.Session->Dock().IsEmpty());}
        auto Bad=Clone(F.D());Set(Bad,"state_schema",22);
        Check(TEXT("new transfer cannot be relabelled as old campaign"),!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Bad)));
        {FRun Newer(Root/TEXT("save_future"));Check(TEXT("future fixture retains genuine prior checkpoint"),Newer.Seed(F.D()));
         auto Future=Clone(F.D());Set(M(M(Future,"flight"),"interstellar_transfer"),"rules",2);
         const auto FutureText=FWayfarerSaveStore::Encode(Future);FFileHelper::SaveStringToFile(FutureText,*Newer.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
         Newer.Open();Check(TEXT("future corridor rules protect file instead of recovering older cargo"),Newer.Store->ReadOnly&&Read(Newer.Store->Path())==FutureText&&!Newer.Store->Persist(F.D()));}
        FString Error;Check(TEXT("nine locations use system-local frames and only same-system ordinary routes"),WFStellar::Validate(Error)&&!WFQuantumNavigation::Plan(TEXT("silent_relay"),TEXT("industrial_exchange"),FVector3d(0,0,-100)).Valid&&!WFStellar::Plan(TEXT("industrial_exchange"),TEXT("haven")).Valid);
        return Finish();
    }
    if(Mode==TEXT("outbound_reopen")){
        const auto Expected=Parse(Read(Out/TEXT("outbound-paused.json")));
        if(!Check(TEXT("new process reloads exact paused crossing and owned cargo"),F.Session->IsValid()&&Json(F.D())==Json(Expected)&&N(Transfer(),"elapsed")==11&&B(Transfer(),"paused")))return Finish();
        Check(TEXT("cannot cancel an entered crossing or resume merely by loading"),!F.Session->CancelInterstellarTransfer()&&F.Advance(5)&&Json(F.D())==Json(Expected));
        if(!Check(TEXT("explicit resume advances to final two seconds without changing system"),F.Session->SetInterstellarPaused(false)&&F.Advance(15)&&N(Transfer(),"elapsed")==26))return Finish();
        const auto Before=Clone(F.D());const auto Disk=Read(F.Store->Path());const auto Market=Clone(M(F.E(),"market"));
        F.WriteOk=false;Check(TEXT("failed final crossing commit preserves original context goods money and file"),!F.Advance(2)&&Json(F.D())==Json(Before)&&Read(F.Store->Path())==Disk);F.WriteOk=true;
        if(!Check(TEXT("retry commits destination context once with undocked approach and no market refresh"),F.Advance(2)&&S(M(F.D(),"flight"),"scene_context")==TEXT("industrial_exchange")&&F.Session->Dock().IsEmpty()&&!Has(M(F.D(),"flight"),"interstellar_transfer")&&Equal(V(Market).Data,Get(F.E(),"market"))&&SameAssets(Before)))return Finish();
        const auto Arrived=Json(F.D());const int ArrivalWrites=F.Writes;
        Check(TEXT("repeated completion cannot replay arrival or write again"),!F.Advance(1)&&F.Writes==ArrivalWrites&&Json(F.D())==Arrived);
        F.WriteOk=false;const auto ApproachDisk=Read(F.Store->Path());
        Check(TEXT("failed docking does not refresh market or expose a berth"),!F.Dock(TEXT("industrial_exchange"))&&F.Session->Dock().IsEmpty()&&Json(F.D())==Arrived&&Read(F.Store->Path())==ApproachDisk);F.WriteOk=true;
        if(!Check(TEXT("docking retry advances one market cycle and preserves the same wallet and goods"),F.Dock(TEXT("industrial_exchange"))&&I(M(F.E(),"market"),"cycle")==I(Market,"cycle")+1&&SameAssets(Before)))return Finish();
        const auto Docked=Json(F.D());Check(TEXT("same-berth checkpoint does not restock twice"),F.Dock(TEXT("industrial_exchange"))&&Json(F.D())==Docked);
        Check(TEXT("foreign prices and contracts are not fabricated before economic integration"),!B(F.Session->Quote(TEXT("parts"),1,true),"ok")&&!B(F.Session->OrderOffer(TEXT("relief")),"acceptable"));
        Save(TEXT("foreign-docked.json"),F.D());
        F.Session->InterstellarCandidate=true;
        if(!Check(TEXT("same campaign starts a return with unchanged assets and durable paused progress"),F.Session->ChooseDestination(TEXT("silent_relay")).Ok&&F.Depart(TEXT("silent_relay"))&&F.Begin()&&F.Advance(10)&&F.Session->SetInterstellarPaused(true)))return Finish();
        Save(TEXT("return-paused.json"),F.D());return Finish();
    }
    if(Mode==TEXT("return_reopen")){
        const auto Before=Parse(Read(Out/TEXT("before-jump.json"))),Expected=Parse(Read(Out/TEXT("return-paused.json")));
        if(!Check(TEXT("third process preserves return origin destination pause cargo and ledger"),F.Session->IsValid()&&Json(F.D())==Json(Expected)&&S(M(F.D(),"flight"),"scene_context")==TEXT("industrial_exchange")))return Finish();
        const auto Frozen=Json(F.D());F.Session->ReadOnly=true;
        Check(TEXT("protected session cannot unpause or advance"),!F.Session->SetInterstellarPaused(false)&&!F.Advance(1)&&Json(F.D())==Frozen);F.Session->ReadOnly=false;
        if(!Check(TEXT("explicit resume reaches home approach then one durable docking"),F.Session->SetInterstellarPaused(false)&&F.Advance(18)&&S(M(F.D(),"flight"),"scene_context")==TEXT("silent_relay")&&F.Dock(TEXT("silent_relay"))))return Finish();
        Check(TEXT("roundtrip retains exact owned goods cost and credits with exactly two new market ticks"),SameAssets(Before)&&I(M(F.E(),"market"),"cycle")==I(M(M(Before,"economy"),"market"),"cycle")+2);
        const auto End=Json(F.D());F.Open();Check(TEXT("completed roundtrip reopens without another arrival or restock"),Json(F.D())==End&&F.Session->IsValid()&&!F.Advance(1)&&F.Dock(TEXT("silent_relay"))&&Json(F.D())==End);
        Save(TEXT("roundtrip-final.json"),F.D());return Finish();
    }
    return 2;
}
