#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerFlightGuidance.h"
#include "WayfarerInterface225.h"
#include "WayfarerWorld.h"
#include "WayfarerWorldReference.h"
#include "WayfarerMechanisms.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "EngineUtils.h"
#include "Misc/ScopeExit.h"
#include "Components/BoxComponent.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerManufacturing.h"
#include "WayfarerManufacturingPanel.h"
#include "WayfarerTradePanel.h"
#include "WayfarerShipProfile.h"
#include "WayfarerFleet.h"
#include "WayfarerBusiness.h"
#include "WayfarerReliabilityAudit.h"
#include "WayfarerTransportAudit.h"
#include "WayfarerFarmTradeAudit.h"
#include "WayfarerMineTradeAudit.h"
#include "WayfarerRepairAudit.h"
#include "WayfarerEngineerAudit.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerGameplay> G;FWayfarerCargo Cargo;
    bool WriteOk=true,RejectDock=false;int Writes=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){
        G.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto Initial=Store->Load();
        G=MakeUnique<FWayfarerGameplay>(Initial,Cargo,[this](const Map& D){if(!WriteOk||(RejectDock&&S(M(D,"flight"),"dock")==TEXT("industrial_exchange")))return false;++Writes;return Store->Persist(D);},[](int,int){return 99;});
        G->Session.ReadOnly=Store->ReadOnly;G->StellarEnabled=true;
        G->Session.RapidQuantumCandidate=G->Session.InterstellarCandidate=true;
        G->Flight.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},
            [](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();},
            [](const FWayfarerFlightSnapshot& A,const FWayfarerFlightSnapshot& B){return !A.Position.ContainsNaN()&&!B.Position.ContainsNaN();});
        Cargo.Sync(Initial);
    }
    Map D()const{return G->Session.Data();}Map E()const{return M(D(),"economy");}
    bool Seed(const Map& X){if(!Store->Persist(X))return false;Open();return G->Session.IsValid();}
    void Remote(){G->External=true;G->Resume();}
    bool Until(TFunction<bool()> End,int Max=24000){for(int I=0;I<Max&&!End();++I){G->TickNavigation(.02f,true);if(G->Flight.SaveFailed)break;}return End();}
    bool Fly(const FString& Port){return G->ChooseDestination(Port)&&G->Travel()&&Until([&](){return G->Session.Dock()==Port;});}
    bool Drain(){for(int I=0;I<20000&&Cargo.Busy();++I)Cargo.Tick(.05f,true);return !Cargo.Busy();}
};
int Count(const Map& E,const FString& Kind){int N=0;for(auto V:A(E,"ledger"))if(S(V->AsObject(),"kind")==Kind)++N;return N;}
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_FIXED"))!=TEXT("MAIN494")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("DISPLAY494 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN494"},{"passed",Passed},{"checks",Checks},{"scope","Native map world, physical context and read-only sky/quantum snapshot checks. Not GPU or ordinary Shipping acceptance."},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};
    const FString Proof=FPlatformMisc::GetEnvironmentVariable(TEXT("WF494_PROOF"));
    FRun F(Root/TEXT("save_foreign"));
    if(!Check(TEXT("load accepted foreign berth"),F.Seed(Parse(Read(Proof/TEXT("foreign-before-trade.json"))))))return Finish();
    F.Remote();const auto Before=Json(F.D());
    Check(TEXT("foreign default is reachable return corridor without changing save"),F.G->Flight.Destination==TEXT("silent_relay")&&WFEconomy::Destination(F.D())==TEXT("silent_relay")&&Json(F.D())==Before);
    Check(TEXT("home defaults unchanged"),WFEconomy::Other(TEXT("haven"))==TEXT("relay")&&WFEconomy::Other(TEXT("meadow"))==TEXT("haven"));
    FRun Crossing(Root/TEXT("save_crossing"));
    if(!Check(TEXT("load accepted paused crossing"),Crossing.Seed(Parse(Read(Proof/TEXT("return-paused.json"))))))return Finish();
    auto Paused=WFUI225::Read(*Crossing.G);auto Space=WFFlightSpace::Read(*Crossing.G);
    Check(TEXT("paused preparation keeps source scene and hides dynamic clock"),Space.Valid&&!Space.QuantumPassesMatter&&Space.Transit.ShowQuantum&&!Paused.DynamicVisible&&Paused.Eta<0&&WFFlightGuidance::Readout(Paused)==TEXT("—"));
    Crossing.Remote();if(!Check(TEXT("C resumes real crossing"),Crossing.G->Travel()))return Finish();
    WFInterstellar::FPlan P;WFInterstellar::FState State;
    if(!Check(TEXT("advance actual preparation into crossing"),Crossing.Until([&](){Crossing.G->InterstellarSample(P,State);return WFInterstellar::Phase(P,State)==WFInterstellar::EPhase::Crossing;})))return Finish();
    auto UI=WFUI225::Read(*Crossing.G);Space=WFFlightSpace::Read(*Crossing.G);
    Check(TEXT("crossing mode and clock come from live phase"),WFInterstellar::Phase(P,State)==WFInterstellar::EPhase::Crossing&&UI.Mode==TEXT("跨星系跃迁")&&UI.Eta==FMath::CeilToDouble(P.Duration()-State.Elapsed)&&WFFlightGuidance::Readout(UI).Contains(TEXT("秒")));
    Check(TEXT("no invented cross-system speed or source port visibility"),Space.Valid&&Space.QuantumPassesMatter&&UI.Quantum&&UI.Segment==TEXT("quantum")&&UI.Distance.IsEmpty());
    bool Stop=false;for(auto K:A(WFFlightGuidance::Read(*Crossing.G).Card,"keyRows"))Stop|=S(K->AsObject(),"actionId")==TEXT("stop");
    Check(TEXT("crossing detail does not offer unavailable X"),!Stop&&!WFInterstellar::CanCancel(P,State));
    const auto Durable=Json(Crossing.D());Crossing.G->Stop();
    Check(TEXT("X rejection retains real corridor state"),Json(Crossing.D())==Durable&&Crossing.G->Flight.State.InterstellarTransfer);
    Crossing.G->Pause();const auto Frozen=WFUI225::Read(*Crossing.G);
    Check(TEXT("pause keeps display clock suppressed"),Frozen.Eta<0&&!Frozen.DynamicVisible&&WFFlightGuidance::Readout(Frozen)==TEXT("—"));
    Crossing.G->Resume();
    if(!Check(TEXT("advance only to exit phase"),Crossing.Until([&](){Crossing.G->InterstellarSample(P,State);return WFInterstellar::Phase(P,State)==WFInterstellar::EPhase::Exiting;})))return Finish();
    UI=WFUI225::Read(*Crossing.G);Space=WFFlightSpace::Read(*Crossing.G);
    Check(TEXT("exit retains source ownership and hides source meshes until commit"),UI.Mode==TEXT("跃迁退出")&&Space.QuantumPassesMatter&&Space.FrameId==TEXT("industrial_exchange"));
    Save(TEXT("display-values.json"),Make({{"mode",UI.Mode},{"eta",UI.Eta},{"defaultDestination",F.G->Flight.Destination},{"durableUnchangedByRead",Json(F.D())==Before}}));
    return Finish();
}
