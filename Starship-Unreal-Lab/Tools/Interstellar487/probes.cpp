#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerQuantumNavigation.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString T;FFileHelper::LoadFileToString(T,*P);return T;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerGameplay> G;FWayfarerCargo Cargo;
    bool WriteOk=true,RejectExit=false,BlockHull=false;int Writes=0,Sweeps=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){
        G.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto Initial=Store->Load();
        G=MakeUnique<FWayfarerGameplay>(Initial,Cargo,[this](const Map& D){
            if(!WriteOk||(RejectExit&&S(M(D,"flight"),"scene_context")==TEXT("industrial_exchange")))return false;
            ++Writes;return Store->Persist(D);
        },[](int,int){return 99;});
        G->Session.ReadOnly=Store->ReadOnly;G->StellarEnabled=true;
        G->Session.RapidQuantumCandidate=G->Session.InterstellarCandidate=true;
        G->Flight.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},
            [](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();},
            [this](const FWayfarerFlightSnapshot& A,const FWayfarerFlightSnapshot& B){++Sweeps;return !BlockHull&&!A.Position.ContainsNaN()&&!B.Position.ContainsNaN();});
    }
    Map D()const{return G->Session.Data();}Map E()const{return M(D(),"economy");}
    Map Transfer()const{return M(M(D(),"flight"),"interstellar_transfer");}
    bool Seed(const Map& X){if(!Store->Persist(X))return false;Open();return G->Session.IsValid();}
    void Remote(){G->External=true;G->Resume();}
    void Tick(int Count,bool Ready=true){for(int I=0;I<Count;++I)G->TickNavigation(.02f,Ready);}
    bool Until(TFunction<bool()> End,int Max=20000){for(int I=0;I<Max&&!End();++I){G->TickNavigation(.02f,true);if(G->Flight.SaveFailed)break;}return End();}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF487_FIXED"))!=TEXT("MAIN487")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF487_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF487_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF487_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("JUMP487 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN487"},{"passed",Passed},{"checks",Checks},
        {"scope","Real Gameplay Travel/Stop/TickNavigation, synthetic SaveStore and finite/callback sweep. No scene meshes, GPU, admission core or published client."},
        {"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};
    FRun F(Root/TEXT("save_journey"));
    const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF487_SEED"))));
    auto Assets=[&](){return Equal(Get(F.D(),"credits"),Get(Seed,"credits"))&&Equal(Get(F.E(),"hold"),Get(M(Seed,"economy"),"hold"));};
    if(Mode==TEXT("native")){
        if(!Check(TEXT("existing independent cargo campaign loads unchanged at restored relay"),F.Seed(Seed)&&Assets()))return Finish();
        // Shared local/stellar entry points changed: one representative existing
        // route suffices; manufacturing/storage/core were not modified.
        {FRun Local(Root/TEXT("save_home"));Local.Seed(Seed);Local.Remote();
         if(!Check(TEXT("same-system C navigation still reaches outer hub with one visit and same cargo"),Local.G->ChooseDestination(TEXT("outer_hub"))&&Local.G->Travel()&&Local.Until([&](){return Local.G->Session.Dock()==TEXT("outer_hub");})&&
            I(M(Local.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle")+1&&Equal(Get(Local.E(),"hold"),Get(M(Seed,"economy"),"hold")))){Save(TEXT("home-failed.json"),Local.D());return Finish();}}
        F.Remote();if(!Check(TEXT("cross-system route choice leaves price and cargo unchanged and hides false distance"),F.G->ChooseDestination(TEXT("industrial_exchange"))&&Assets()&&F.G->NavigationDistance().IsEmpty()))return Finish();
        const auto Before=Json(F.D());F.WriteOk=false;
        Check(TEXT("departure C rejected by writer retains dock and exact state"),!F.G->Travel()&&Json(F.D())==Before&&F.G->Session.Dock()==TEXT("silent_relay"));F.WriteOk=true;
        if(!Check(TEXT("departure C retry follows real local pilot"),F.G->Travel()&&F.G->Session.Dock().IsEmpty()))return Finish();
        F.G->Stop();F.Tick(5);Check(TEXT("X can stop local departure before the crossing"),!F.G->Flight.Cruise&&!F.G->Flight.State.InterstellarTransfer);
        F.G->Travel();const auto Local=F.G->Flight.State.Position;F.Tick(10,false);
        Check(TEXT("unstowed boarding mechanism holds departure pose"),F.G->Flight.State.Position==Local&&!F.G->Flight.State.InterstellarTransfer);
        if(!Check(TEXT("same C command reaches real admission gate and begins one crossing"),F.Until([&](){return F.G->Flight.State.InterstellarTransfer.IsValid();},500)&&F.Sweeps>0&&Assets())){Save(TEXT("entry-failed.json"),F.D());return Finish();}
        Save(TEXT("entry.json"),F.D());
        {FRun Cancel(Root/TEXT("save_cancel"));Cancel.Seed(F.D());Cancel.Remote();Cancel.G->Travel();Cancel.Tick(50);Cancel.G->Stop();
         Check(TEXT("alignment X cancels durably and C returns to original berth without market tick"),!Cancel.G->Flight.State.InterstellarTransfer&&Cancel.G->Travel()&&Cancel.Until([&](){return Cancel.G->Session.Dock()==TEXT("silent_relay");})&&
            I(M(Cancel.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle"));}
        F.Tick(20);Check(TEXT("panel opens through navigation checkpoint"),F.G->OpenPanel(TEXT("journal")));
        const auto PanelState=Json(F.D());F.Tick(100);Check(TEXT("open panel consumes no flight time or writes"),Json(F.D())==PanelState&&!F.G->TransitPresentation().Animate);F.G->ClosePanel();
        F.Tick(30);F.G->Pause();const auto PauseState=Json(F.D());F.Tick(50);
        Check(TEXT("pause checkpoints and freezes authoritative crossing"),Json(F.D())==PauseState&&B(F.Transfer(),"paused"));F.G->Resume();
        Check(TEXT("same-session resume is silent and retains phase"),!B(F.Transfer(),"paused")&&F.G->TransitPresentation().Cue==WFTransitPresentation::ECue::None);
        if(!Check(TEXT("crossing uses existing presentation phase after preparation"),F.Until([&](){return N(F.Transfer(),"elapsed")>=7.;},500)&&F.G->TransitPresentation().Phase==TEXT("cruise")))return Finish();
        const auto Cross=Json(F.D());const auto Pos=F.G->NavigationPosition();F.G->Stop();F.G->Flight.Tick(.02f,true,FVector3f(1,0,1),true,1);
        Check(TEXT("X and accidental local pilot cannot cancel or move an active crossing"),Json(F.D())==Cross&&F.G->NavigationPosition()==Pos&&F.G->Flight.State.InterstellarTransfer.IsValid());
        F.G->Pause();if(!Check(TEXT("exit checkpoints the same campaign without arrival"),F.G->PrepareExit()&&F.G->LocalSceneContext()==TEXT("silent_relay")&&Assets()))return Finish();
        Save(TEXT("outbound-paused.json"),F.D());return Finish();
    }
    if(Mode==TEXT("outbound_reopen")){
        const auto Saved=Parse(Read(Out/TEXT("outbound-paused.json")));
        if(!Check(TEXT("fresh process restores the exact paused flight and cargo"),Json(F.D())==Json(Saved)&&F.G->Session.IsValid()))return Finish();
        F.Remote();F.Tick(100);Check(TEXT("entering loaded game does not advance or replay a crossing cue"),Json(F.D())==Json(Saved)&&!F.G->TransitPresentation().Animate&&F.G->TransitPresentation().Cue==WFTransitPresentation::ECue::None);
        if(!Check(TEXT("explicit C continues crossing to exit phase"),F.G->Travel()&&F.Until([&](){return N(F.Transfer(),"elapsed")>=26.;})&&F.G->TransitPresentation().Phase==TEXT("exit")))return Finish();
        F.RejectExit=true;F.Until([&](){return F.G->Flight.SaveFailed;},200);
        const auto Failed=Json(F.D());F.Tick(80);
        Check(TEXT("failed exit commit freezes source context and cannot expose destination services"),F.G->Flight.SaveFailed&&F.G->LocalSceneContext()==TEXT("silent_relay")&&F.G->Session.Dock().IsEmpty()&&Json(F.D())==Failed&&Assets());
        F.RejectExit=false;if(!Check(TEXT("C retry reaches destination local approach only after durable exit"),F.G->Travel()&&F.Until([&](){return !F.G->Flight.State.InterstellarTransfer;},200)&&F.G->LocalSceneContext()==TEXT("industrial_exchange")&&
           F.G->Session.Dock().IsEmpty()&&I(M(F.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle")))return Finish();
        Save(TEXT("exit-approach.json"),F.D());
        F.G->Stop();F.G->TickNavigation(.02f,true,FVector3f(0,0,1));
        Check(TEXT("local X manual takeover works after exit with finite position"),!F.G->Flight.Cruise&&!F.G->NavigationPosition().ContainsNaN());
        F.G->Travel();F.BlockHull=true;const auto Held=F.G->Flight.State.Position;F.Tick(2);
        Check(TEXT("local sweep refusal stops approach without docking or bypass"),F.G->Flight.State.Position==Held&&F.G->Flight.StopReason==TEXT("collision_local")&&F.G->Session.Dock().IsEmpty());
        F.BlockHull=false;
        if(!Check(TEXT("C resumes existing local approach and docks exactly once"),F.G->Travel()&&F.Until([&](){return F.G->Session.Dock()==TEXT("industrial_exchange");})&&F.Sweeps>0&&Assets()&&
            I(M(F.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle")+1)){Save(TEXT("dock-failed.json"),F.D());return Finish();}
        const auto Docked=Json(F.D());F.Tick(100);Check(TEXT("docked ticks do not repeat visit or money changes"),Json(F.D())==Docked);
        Save(TEXT("foreign-docked.json"),F.D());
        if(!Check(TEXT("same ship starts return through real local departure and corridor"),F.G->ChooseDestination(TEXT("silent_relay"))&&F.G->Travel()&&F.Until([&](){return F.G->Flight.State.InterstellarTransfer.IsValid();},500)&&F.Until([&](){return N(F.Transfer(),"elapsed")>=9.;},600)))return Finish();
        F.G->Pause();F.G->PrepareExit();Save(TEXT("return-paused.json"),F.D());return Finish();
    }
    if(Mode==TEXT("return_reopen")){
        const auto Expected=Parse(Read(Out/TEXT("return-paused.json")));
        if(!Check(TEXT("third process restores exact return checkpoint"),Json(F.D())==Json(Expected)))return Finish();
        F.Remote();F.Tick(50);Check(TEXT("return load also waits for C"),Json(F.D())==Json(Expected));
        if(!Check(TEXT("C resumes return and existing local approach docks at source"),F.G->Travel()&&F.Until([&](){return F.G->Session.Dock()==TEXT("silent_relay");})))return Finish();
        Check(TEXT("whole gameplay roundtrip keeps wallet goods and costs; exactly two port visits"),Assets()&&I(M(F.E(),"market"),"cycle")==I(M(M(Seed,"economy"),"market"),"cycle")+2);
        F.G->PrepareExit();const auto Final=Json(F.D());F.Open();F.Remote();F.Tick(60);
        Check(TEXT("completed route reopens without another flight or market tick"),Json(F.D())==Final&&!F.G->Flight.State.InterstellarTransfer&&F.G->Session.Dock()==TEXT("silent_relay"));
        Save(TEXT("roundtrip-final.json"),F.D());return Finish();
    }
    return 2;
}
