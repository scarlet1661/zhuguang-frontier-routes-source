#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerSession.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerCatalog.h"
#include "WayfarerContractProgression.h"
#include "WayfarerContractAudit.h"
#include "WayfarerBusiness.h"
#include "WayfarerReliabilityAudit.h"
#include "WayfarerTransportAudit.h"
#include "WayfarerFarmTradeAudit.h"
#include "WayfarerMineTradeAudit.h"
#include "WayfarerRepairAudit.h"
#include "WayfarerEngineerAudit.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
using namespace WFData;
namespace {
FString Read(const FString& Path){FString T;FFileHelper::LoadFileToString(T,*Path);return T;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;TUniquePtr<FWayfarerSession> S0;bool WriteOk=true;int Writes=0;
    FRun(const FString& P):Root(P){Open();}
    void Open(){S0.Reset();Store=FWayfarerSaveStore::Fixture(Root);auto D=Store->Load();
        S0=MakeUnique<FWayfarerSession>(D,[this](const Map& X){if(!WriteOk)return false;const bool OK=Store->Persist(X);if(OK)++Writes;return OK;},[](int,int High){return High-1;});S0->ReadOnly=Store->ReadOnly;}
    Map D()const{return S0->Data();}Map E()const{return M(D(),"economy");}
    int Progress()const{return WFContractProgression::SupplyCompleted(E());}
    bool Seed(const Map& D){if(!Store->Persist(D))return false;Open();return S0->IsValid();}
    // This audit tests transaction boundaries, not flight motion. Both endpoint
    // checkpoints are explicit fixture inputs through the native session API.
    bool Move(const FString& Port){auto F=FWayfarerSession::FlightFrom(D());F.Dock.Empty();if(!S0->SaveFlight(FWayfarerSession::FlightData(F)))return false;
        F.Dock=F.SceneContext=Port;F.Position=FWayfarerFlight::Port(Port);return S0->SaveFlight(FWayfarerSession::FlightData(F));}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF505_FIXED"))!=TEXT("MAIN505")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF505_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF505_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF505_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const FString& Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("SUPPLY505 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(Mode+TEXT("-result.json"),Make({{"passed",Passed},{"checks",Checks},{"scope","Native session and durable SaveStore transactions. Flight endpoints are synthetic; no GPU or ordinary-client acceptance."},{"personalSaveAccessed",false}}));return Passed?0:7;};
    if(Mode==TEXT("presentation")){
        const auto Proof=FPlatformMisc::GetEnvironmentVariable(TEXT("WF505_PROOF"));List Frames;
        for(const FString Name:{TEXT("first-arrived"),TEXT("first-settled"),TEXT("final-offer-state"),TEXT("final-arrived"),TEXT("final-refused"),TEXT("final-settled"),TEXT("completed-at-origin")}){
            auto State=Parse(Read(Proof/(Name+TEXT(".json"))));FWayfarerSession Session(State,[](const Map&){return false;});
            if(!Check(*(Name+TEXT(" immutable snapshot accepted by current reader")),Session.IsValid()))return Finish();
            const FString Order=Name.StartsWith(TEXT("first-"))?TEXT("belt_supply_1"):TEXT("belt_supply_3");
            auto Offer0=Session.OrderOffer(Order);const auto* C=WFCatalog::FindContract(Order);
            auto Frame=Make({{"state",Name},{"source",Proof/(Name+TEXT(".json"))},{"stage",Session.Stage()},{"dock",Session.Dock()},
                {"offer",Offer0},{"origin",C->FixedOrigin},{"originName",WFEconomy::PortName(C->FixedOrigin)},
                {"destinationName",WFEconomy::PortName(S(Offer0,"destination"))},{"canAccept",Session.Allowed(TEXT("accept"))},
                {"canLoad",Session.Allowed(TEXT("load"))},{"canDeliver",Session.Allowed(TEXT("deliver"))},
                {"canNext",Session.Allowed(TEXT("next"))},{"completedDeliveries",WFContractProgression::Completed(M(State,"economy"))},
                {"business",WFBusiness::Summary(State)}});
            Frames.Add(V(Frame).Data);
        }
        Save(TEXT("snapshots-for-claude.json"),Make({{"scope","Native read-only outputs; no UI rendering or simulated payment."},{"frames",Frames}}));
        Check(TEXT("every agreement batch counts once toward the existing delivery gate"),I(Frames[1]->AsObject(),"completedDeliveries")==1&&I(Frames[5]->AsObject(),"completedDeliveries")==4);
        return Finish();
    }
    if(Mode==TEXT("core")){
        auto Reports=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
        Save(TEXT("core-regression.json"),Reports);
        for(const auto& Item:Reports->Values)Check(*Item.Key,B(Item.Value->AsObject(),"passed"));
        return Finish();
    }
    FRun F(Root/TEXT("save_supply"));
    auto Snap=[&](const FString& Name){Save(Name,F.D());};
    auto Offer=[&](int N){return F.S0->OrderOffer(FString::Printf(TEXT("belt_supply_%d"),N));};
    if(Mode==TEXT("start")){
        const auto Legacy=WFContractAudit::Run();Save(TEXT("existing-contract-regression.json"),Legacy);
        if(!Check(TEXT("existing signed terms, legacy saves and fee rules remain valid"),B(Legacy,"passed")))return Finish();
        auto D=FWayfarerSession::Initial();Set(D,"state_schema",15);Set(D,"destination","belt_mine");
        WFEconomy::EnableSurfaceNavigation(M(D,"economy"),TEXT("outer_hub"));WFEconomy::EnableOuterMarket(M(D,"economy"),TEXT("outer_hub"));
        FWayfarerFlightSnapshot At;At.Dock=At.SceneContext=TEXT("outer_hub");At.Position=FWayfarerFlight::Port(At.Dock);Set(D,"flight",FWayfarerSession::FlightData(At));
        if(!Check(TEXT("independent zero-credit campaign at North station is valid"),F.Seed(D)&&F.Progress()==0))return Finish();
        Save(TEXT("initial-offers.json"),Make({{"first",Offer(1)},{"second",Offer(2)},{"third",Offer(3)}}));
        Check(TEXT("only first batch is visible and selectable; no advance reward"),B(M(Offer(1),"supply"),"visible")&&B(Offer(1),"acceptable")&&!B(M(Offer(2),"supply"),"visible")&&!F.S0->SelectOrder(TEXT("belt_supply_3")).Ok&&I(M(Offer(1),"invoice"),"net")==1685);
        if(!Check(TEXT("first batch selects without starting or paying"),F.S0->SelectOrder(TEXT("belt_supply_1")).Ok&&F.Progress()==0&&I(F.D(),"credits")==0))return Finish();
        const auto Before=Json(F.D());const auto Disk=Read(F.Store->Path());F.WriteOk=false;
        Check(TEXT("refused acceptance leaves live and disk state unchanged"),!F.S0->Act(TEXT("accept")).Ok&&Json(F.D())==Before&&Read(F.Store->Path())==Disk);
        F.Open();F.WriteOk=true;
        if(!Check(TEXT("reopen then original action accepts once with immutable terms"),Json(F.D())==Before&&F.S0->Act(TEXT("accept")).Ok&&!F.S0->Act(TEXT("accept")).Ok&&F.Progress()==0))return Finish();
        auto Tamper=Clone(F.D());Set(M(M(Tamper,"contract_terms"),"supply"),"completion_bonus",450);
        Check(TEXT("reward cannot be edited into an early batch"),!FWayfarerSession::Valid(Tamper));
        if(!Check(TEXT("eight units load and reach transaction arrival fixture"),F.S0->Act(TEXT("load")).Ok&&F.Move(TEXT("belt_mine"))&&F.S0->Allowed(TEXT("deliver"))))return Finish();
        Snap(TEXT("first-arrived.json"));
        if(!Check(TEXT("first delivery pays exactly 1685 and advances once"),F.S0->Act(TEXT("deliver")).Ok&&F.Progress()==1&&I(F.D(),"credits")==1685&&!F.S0->Act(TEXT("deliver")).Ok))return Finish();
        Snap(TEXT("first-settled.json"));return Finish();
    }
    if(Mode==TEXT("continue")){
        if(!Check(TEXT("second native process resumes committed first batch"),F.S0->IsValid()&&F.Progress()==1&&I(F.D(),"credits")==1685&&F.S0->Stage()==TEXT("settled")))return Finish();
        // An unrelated ordinary return order is deliberately inserted between batches.
        if(!Check(TEXT("ordinary mineral return remains available between supply batches"),F.S0->Act(TEXT("next")).Ok&&F.S0->SelectOrder(TEXT("belt_ore")).Ok&&F.S0->Act(TEXT("accept")).Ok&&F.S0->Act(TEXT("load")).Ok&&F.Move(TEXT("outer_hub"))&&F.S0->Act(TEXT("deliver")).Ok&&F.Progress()==1))return Finish();
        Snap(TEXT("ordinary-return-settled.json"));
        if(!Check(TEXT("second batch is next, third remains unavailable"),F.S0->Act(TEXT("next")).Ok&&B(Offer(2),"acceptable")&&B(M(Offer(2),"supply"),"visible")&&!F.S0->SelectOrder(TEXT("belt_supply_3")).Ok))return Finish();
        if(!Check(TEXT("second batch loads and arrives using unchanged order operations"),F.S0->SelectOrder(TEXT("belt_supply_2")).Ok&&F.S0->Act(TEXT("accept")).Ok&&F.S0->Act(TEXT("load")).Ok&&F.Move(TEXT("belt_mine"))))return Finish();
        const int BeforeCredits=I(F.D(),"credits");const auto Before=Json(F.D());F.WriteOk=false;
        Check(TEXT("refused second delivery changes neither money nor batch progress"),!F.S0->Act(TEXT("deliver")).Ok&&Json(F.D())==Before&&F.Progress()==1);
        F.Open();F.WriteOk=true;
        if(!Check(TEXT("retry after reopening settles second batch once"),Json(F.D())==Before&&F.S0->Act(TEXT("deliver")).Ok&&I(F.D(),"credits")==BeforeCredits+1685&&F.Progress()==2&&!F.S0->Act(TEXT("deliver")).Ok))return Finish();
        if(!Check(TEXT("free return does not advance agreement"),F.S0->Act(TEXT("next")).Ok&&F.S0->ChooseDestination(TEXT("outer_hub")).Ok&&F.Move(TEXT("outer_hub"))&&F.Progress()==2))return Finish();
        Save(TEXT("final-offer.json"),Offer(3));Snap(TEXT("final-offer-state.json"));
        if(!Check(TEXT("final quote discloses 450 reward included in 2135 net"),I(M(Offer(3),"invoice"),"completion_bonus")==450&&I(M(Offer(3),"invoice"),"net")==2135&&F.S0->SelectOrder(TEXT("belt_supply_3")).Ok&&F.S0->Act(TEXT("accept")).Ok&&F.S0->Act(TEXT("load")).Ok&&F.Move(TEXT("belt_mine"))))return Finish();
        Snap(TEXT("final-arrived.json"));const auto FinalBefore=Json(F.D());F.WriteOk=false;
        Check(TEXT("final refusal leaves both freight and completion reward unpaid"),!F.S0->Act(TEXT("deliver")).Ok&&F.Progress()==2&&Json(F.D())==FinalBefore);
        Snap(TEXT("final-refused.json"));return Finish();
    }
    if(Mode==TEXT("finish")){
        if(!Check(TEXT("third native process resumes refusal before final payout"),F.S0->IsValid()&&F.Progress()==2&&F.S0->Allowed(TEXT("deliver"))))return Finish();
        const auto Before=I(F.D(),"credits");const int Rows=A(F.E(),"ledger").Num();
        if(!Check(TEXT("final freight and reward commit atomically in one ledger row"),F.S0->Act(TEXT("deliver")).Ok&&I(F.D(),"credits")==Before+2135&&F.Progress()==3&&A(F.E(),"ledger").Num()==Rows+1&&!F.S0->Act(TEXT("deliver")).Ok))return Finish();
        const auto Business=WFBusiness::Summary(F.D());Save(TEXT("final-ledger.json"),Business);Snap(TEXT("final-settled.json"));
        Check(TEXT("bill exposes one reward without another expense or payment row"),I(M(Business,"latest"),"completion_bonus")==450&&I(M(F.D(),"receipt"),"net")==2135);
        auto Done=Json(F.D());F.Open();
        Check(TEXT("reopening completed contract never pays again"),Json(F.D())==Done&&F.Progress()==3&&!F.S0->Act(TEXT("deliver")).Ok);
        auto Corrupt=Clone(F.D());auto Ledger=A(M(Corrupt,"economy"),"ledger");
        for(auto V0:Ledger)if(S(V0->AsObject(),"order")==TEXT("belt_supply_2")){Set(V0->AsObject(),"order","belt_supply_3");break;}
        Check(TEXT("ledger replay rejects skipping the second batch"),!FWayfarerSession::Valid(Corrupt));
        Corrupt=Clone(F.D());for(auto V0:A(M(Corrupt,"economy"),"ledger"))if(S(V0->AsObject(),"order")==TEXT("belt_supply_3"))Set(V0->AsObject(),"delta",2585);
        Check(TEXT("ledger replay rejects a duplicate completion reward"),!FWayfarerSession::Valid(Corrupt));
        if(!Check(TEXT("completed agreement remains closed after free return"),F.S0->Act(TEXT("next")).Ok&&F.S0->ChooseDestination(TEXT("outer_hub")).Ok&&F.Move(TEXT("outer_hub"))&&!B(Offer(3),"acceptable")&&B(M(Offer(3),"supply"),"rewardPaid")&&!F.S0->SelectOrder(TEXT("belt_supply_1")).Ok))return Finish();
        Snap(TEXT("completed-at-origin.json"));Save(TEXT("completed-offer.json"),Offer(3));
        F.S0->ReadOnly=true;const auto ReadOnlyBefore=Json(F.D());
        Check(TEXT("read-only campaign cannot start any contract or erase completion"),!F.S0->SelectOrder(TEXT("belt_supply")).Ok&&!F.S0->Act(TEXT("accept")).Ok&&Json(F.D())==ReadOnlyBefore);
        F.S0->ReadOnly=false;
        if(!Check(TEXT("ordinary belt supply remains independent after agreement closes"),F.S0->SelectOrder(TEXT("belt_supply")).Ok&&F.S0->Act(TEXT("accept")).Ok&&F.S0->Act(TEXT("load")).Ok&&F.Move(TEXT("belt_mine"))&&F.S0->Act(TEXT("deliver")).Ok&&F.Progress()==3))return Finish();
        Save(TEXT("final-independent-order.json"),F.D());return Finish();
    }
    return 2;
}
