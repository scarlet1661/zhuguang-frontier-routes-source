#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerManufacturing.h"
#include "WayfarerManufacturingPanel.h"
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
    bool WriteOk=true;int Writes=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){
        G.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto Initial=Store->Load();
        G=MakeUnique<FWayfarerGameplay>(Initial,Cargo,[this](const Map& D){if(!WriteOk)return false;++Writes;return Store->Persist(D);},[](int,int){return 99;});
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
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF488_FIXED"))!=TEXT("MAIN488")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF488_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF488_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF488_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("JUMP488 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN488"},{"passed",Passed},{"checks",Checks},{"scope","Actual manufacturing panel/session/storage and Gameplay navigation in synthetic fixtures. No Slate, physical scene or GPU."},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};
    if(Mode==TEXT("core")){
        Save(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));return Finish();
    }
    FRun F(Root/TEXT("save_manufacture"));FWayfarerManufacturingPanel Panel;Panel.SelectRecipe(TEXT("jump_core_v1"));
    if(Mode==TEXT("native")){
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF488_SEED"))));
        if(!Check(TEXT("existing independent campaign loads unchanged without forced migration"),F.Seed(Seed)&&Json(F.D())==Json(Seed)))return Finish();
        F.Remote();const auto Before=Json(F.D());
        Check(TEXT("restored relay cannot admit a ship without an installed core"),!F.G->ChooseDestination(TEXT("industrial_exchange"))&&Json(F.D())==Before&&!WFManufacturing::OwnedJump(F.E()));
        if(!Check(TEXT("existing local navigation reaches manufacturing port without core"),F.Fly(TEXT("haven"))))return Finish();
        Save(TEXT("haven-before-buy.json"),F.D());
        const int Buy=8-I(M(M(F.E(),"hold"),"parts"),"units");
        if(!Check(TEXT("buy remaining seven parts and complete actual cargo queue"),Buy==7&&F.G->Trade(F.G->Session.Quote(TEXT("parts"),Buy,true))&&F.Drain()))return Finish();
        Save(TEXT("before-manufacture.json"),F.D());
        const int Cash=I(F.D(),"credits"),PartsCost=I(M(M(F.E(),"hold"),"parts"),"cost");
        const auto OldDisk=Read(F.Store->Path()),OldState=Json(F.D());
        Check(TEXT("new recipe quote uses eight owned parts six hundred fee and two arrivals"),Panel.Preview(*F.G)&&I(Panel.Read(*F.G),"inputUnits")==8&&I(Panel.Read(*F.G),"fee")==600&&I(Panel.Read(*F.G),"arrivals")==2);
        F.WriteOk=false;
        Check(TEXT("failed confirmation leaves money material file and quote intact"),!Panel.Confirm(*F.G)&&Json(F.D())==OldState&&Read(F.Store->Path())==OldDisk&&B(Panel.Read(*F.G),"quoted")&&!S(Panel.Read(*F.G),"feedback").IsEmpty());
        F.WriteOk=true;
        if(!Check(TEXT("retry consumes material and fee once; repeat confirm cannot submit another job"),Panel.Confirm(*F.G)&&!Panel.Confirm(*F.G)&&I(F.D(),"credits")==Cash-600&&WFEconomy::Units(F.E())==0&&Count(F.E(),TEXT("module_start"))==1&&F.Drain()))return Finish();
        const auto Job=WFManufacturing::Status(F.D());
        Check(TEXT("manufacturing holds combined cost and blocks early installation"),I(Job,"cost")==PartsCost+600&&I(Job,"remaining")==2&&!Panel.Install(*F.G,I(Job,"id"))&&I(WFBusiness::Summary(F.D()),"manufacturingCost")==PartsCost+600);
        Check(TEXT("new recipe uses schema24 and envelope33"),I(F.D(),"state_schema")==24&&I(Parse(Read(F.Store->Path())),"version")==33);
        TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+TEXT(".upgrade-v*-*")),true,false);bool Archived=false;
        for(const auto& Name:Archives)Archived|=Read(FPaths::GetPath(F.Store->Path())/Name)==OldDisk;
        Check(TEXT("first migration preserves exact previous synthetic save"),Archived);
        Save(TEXT("working.json"),F.D());
        // Existing recipe is checked through the same transaction API. These local
        // visits use the already validated pilot, not manufactured market ticks.
        FRun Cold(Root/TEXT("save_cold"));if(!Check(TEXT("cold branch loads same acquired materials"),Cold.Seed(Parse(Read(Out/TEXT("before-manufacture.json"))))))return Finish();Cold.Remote();
        const auto Q=Cold.G->Session.ManufacturingQuote();
        if(!Check(TEXT("unchanged cold recipe still quotes four parts and 150 fee"),B(Q,"ok")&&I(Q,"price")==150&&I(M(Q,"event"),"input_units")==4&&Cold.G->StartManufacturing(Q)&&Cold.Drain()))return Finish();
        if(!Check(TEXT("cold job completes with ordinary port visits and remaining material sale"),Cold.Fly(TEXT("relay"))&&Cold.Fly(TEXT("haven"))&&Cold.G->Trade(Cold.G->Session.Quote(TEXT("parts"),4,false))&&Cold.Drain()))return Finish();
        const int ColdCap=WFEconomy::Capacity(Cold.E());const auto CJ=WFManufacturing::Status(Cold.D());
        Check(TEXT("existing cold installation remains cold and reduces cargo only once"),Cold.G->InstallManufacturedModule(I(CJ,"id"))&&WFShipProfile::OwnedCold(Cold.E())&&!WFManufacturing::OwnedJump(Cold.E())&&WFShipProfile::Current(Cold.E())==TEXT("cold_chain")&&WFEconomy::Capacity(Cold.E())==ColdCap-4);
        Save(TEXT("cold-regression.json"),Cold.D());return Finish();
    }
    if(Mode==TEXT("reopen")){
        if(!Check(TEXT("new process restores exact work in progress without consuming again"),F.G->Session.IsValid()&&Json(F.D())==Json(Parse(Read(Out/TEXT("working.json"))))))return Finish();F.Remote();
        if(!Check(TEXT("one actual arrival leaves one leg and cannot install away from factory"),F.Fly(TEXT("relay"))&&I(WFManufacturing::Status(F.D()),"remaining")==1&&!B(Panel.Read(*F.G),"canAct")))return Finish();
        if(!Check(TEXT("second arrival makes the same job ready at haven"),F.Fly(TEXT("haven"))&&B(WFManufacturing::Status(F.D()),"canInstall")))return Finish();
        const int Cap=WFEconomy::Capacity(F.E()),Cash=I(F.D(),"credits"),Cost=I(WFManufacturing::Status(F.D()),"cost"),Job=I(WFManufacturing::Status(F.D()),"id");
        const auto Profile=WFShipProfile::Current(F.E());const bool OwnedCold=WFShipProfile::OwnedCold(F.E());
        const int Investment=I(M(WFBusiness::Summary(F.D()),"ongoing"),"investment");const auto Ready=Json(F.D()),Disk=Read(F.Store->Path());F.WriteOk=false;
        Check(TEXT("failed install retains completed component cash capacity and file"),!Panel.Install(*F.G,Job)&&Json(F.D())==Ready&&Read(F.Store->Path())==Disk&&!WFManufacturing::OwnedJump(F.E()));F.WriteOk=true;
        if(!Check(TEXT("install retry applies one permanent core without another cash charge"),Panel.Install(*F.G,Job)&&!Panel.Install(*F.G,Job)&&WFManufacturing::OwnedJump(F.E())&&Count(F.E(),TEXT("module_fit"))==1&&I(F.D(),"credits")==Cash))return Finish();
        Check(TEXT("core space stacks independently and does not grant cold configuration"),WFEconomy::Capacity(F.E())==Cap-4&&WFShipProfile::Current(F.E())==Profile&&WFShipProfile::OwnedCold(F.E())==OwnedCold);
        Check(TEXT("ledger moves factory cost to ship investment exactly once"),I(WFBusiness::Summary(F.D()),"manufacturingCost")==0&&I(M(WFBusiness::Summary(F.D()),"ongoing"),"investment")==Investment+Cost);
        const auto Fit=Json(F.D());F.Open();F.Remote();
        Check(TEXT("installed core reopens without duplicate fit or changed assets"),Json(F.D())==Fit&&WFManufacturing::OwnedJump(F.E())&&!B(F.G->Session.ManufacturingQuote(TEXT("jump_core_v1")),"ok"));Save(TEXT("installed-core.json"),F.D());
        // Ownership reader projection only: no fabricated hull acquisition or
        // claim of a complete vessel-switch integration test.
        auto Other=Clone(F.E());auto Fleet=Clone(WFFleet::Book(Other));Set(Fleet,"active","other-test-ship");Set(Other,"fleet",Fleet);
        Check(TEXT("ownership reader does not lend the installed core to another ship"),!WFManufacturing::OwnedJump(Other));
        auto Bad=Clone(F.D());Set(Bad,"state_schema",23);
        Check(TEXT("jump recipe cannot be replayed under an older schema"),!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Bad)));
        {FRun Newer(Root/TEXT("save_future"));Newer.Seed(F.D());auto Future=Clone(F.D());for(auto V:A(M(Future,"economy"),"ledger"))if(S(V->AsObject(),"kind")==TEXT("module_fit"))Set(V->AsObject(),"recipe","unknown_future_core");
         const auto Text=FWayfarerSaveStore::Encode(Future);FFileHelper::SaveStringToFile(Text,*Newer.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);Newer.Open();
         Check(TEXT("unknown installed recipe protects file instead of falling back to old ownership"),Newer.Store->ReadOnly&&Read(Newer.Store->Path())==Text);}
        if(!Check(TEXT("installed core admits the actual corridor from restored relay"),F.Fly(TEXT("silent_relay"))&&F.G->ChooseDestination(TEXT("industrial_exchange"))&&F.G->Travel()&&F.Until([&](){return F.G->Flight.State.InterstellarTransfer.IsValid();},600)))return Finish();
        const int EntryCash=I(F.D(),"credits");F.G->Pause();F.G->PrepareExit();const auto Cross=Json(F.D());F.Open();F.Remote();
        Check(TEXT("installed ownership validates a resumed crossing without replaying start"),F.G->Session.IsValid()&&Json(F.D())==Cross&&WFManufacturing::OwnedJump(F.E()));
        if(!Check(TEXT("C continues admitted crossing through existing destination approach"),F.G->Travel()&&F.Until([&](){return F.G->Session.Dock()==TEXT("industrial_exchange");})))return Finish();
        Check(TEXT("crossing has no per-use fee and core is retained after arrival"),I(F.D(),"credits")==EntryCash&&WFManufacturing::OwnedJump(F.E())&&Count(F.E(),TEXT("module_fit"))==1);Save(TEXT("foreign-docked.json"),F.D());return Finish();
    }
    return 2;
}
