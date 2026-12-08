#include "WayfarerProcessing268AuditCommandlet.h"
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
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_FIXED"))!=TEXT("MAIN490")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_OUT")),Root=FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_FIXTURE")),Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_PHASE"));
    bool Passed=true;List Checks;
    auto Save=[&](const TCHAR* Name,const Map& D){return FFileHelper::SaveStringToFile(Json(D),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);};
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("TRADE490 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN490"},{"passed",Passed},{"checks",Checks},{"scope","Actual trade panel, cargo model, navigation, SaveStore and ledger in a synthetic two-system roundtrip. No world scene or GPU."},{"personalSaveAccessed",false},{"gpuVerified",false},{"installed",false}}));return Passed?0:7;};
    if(Mode==TEXT("core")){
        Save(TEXT("core.json"),Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},
            {"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},{"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}}));return Finish();
    }
    FRun F(Root/TEXT("save_trade"));FWayfarerTradePanel Panel;
    auto Snapshot=[&](const TCHAR* Name){Save(Name,F.D());};
    if(Mode==TEXT("native")){
        const auto Seed=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_SEED"))));
        if(!Check(TEXT("installed-core independent campaign loads byte-equivalent without foreign stock"),F.Seed(Seed)&&Json(F.D())==Json(Seed)&&!Has(F.E(),"industrial_market")))return Finish();F.Remote();
        if(!Check(TEXT("buy eight food through existing market and finish loading"),F.Fly(TEXT("meadow"))&&F.G->Trade(F.G->Session.Quote(TEXT("food"),8,true))&&F.Drain()))return Finish();
        Snapshot(TEXT("food-loaded.json"));
        Check(TEXT("foreign stock and quote are unavailable before actual first visit"),!WFEconomy::CanTrade(F.E(),TEXT("industrial_exchange"),TEXT("parts"),true)&&WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("parts"))==0);
        if(!Check(TEXT("same loaded ship follows real navigation to industrial approach"),F.Fly(TEXT("silent_relay"))&&F.G->ChooseDestination(TEXT("industrial_exchange"))&&F.G->Travel()&&F.Until([&](){return F.G->LocalSceneContext()==TEXT("industrial_exchange");})))return Finish();
        F.RejectDock=true;
        if(!Check(TEXT("first docking refusal leaves factory stock unopened and all cargo aboard"),F.Until([&](){return F.G->Flight.SaveFailed;})&&F.G->Session.Dock().IsEmpty()&&!Has(F.E(),"industrial_market")&&I(M(M(F.E(),"hold"),"food"),"units")==8))return Finish();
        Snapshot(TEXT("first-dock-refused.json"));F.RejectDock=false;
        if(!Check(TEXT("C retry durably opens exactly one foreign market at berth"),F.G->Travel()&&F.Until([&](){return F.G->Session.Dock()==TEXT("industrial_exchange");})&&Count(F.E(),TEXT("industrial_market_open"))==1&&I(F.D(),"state_schema")==25&&I(Parse(Read(F.Store->Path())),"version")==34))return Finish();
        Check(TEXT("market has declared initial food and parts stock with only intended directions"),WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("food"))==8&&WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("parts"))==48&&
            !WFEconomy::CanTrade(F.E(),TEXT("industrial_exchange"),TEXT("food"),true)&&!WFEconomy::CanTrade(F.E(),TEXT("industrial_exchange"),TEXT("parts"),false)&&!WFEconomy::Stations(F.E()).Contains(TEXT("industrial_exchange")));
        const auto Docked=Json(F.D());F.Open();F.Remote();
        Check(TEXT("reopening at berth does not refresh stock or add another market row"),Json(F.D())==Docked&&F.G->Session.IsValid());Snapshot(TEXT("foreign-before-trade.json"));
        Panel.Preview(*F.G,TEXT("food"),8,false);const auto Sell=Clone(Panel.Quote);Save(TEXT("food-quote.json"),Sell);
        Check(TEXT("first food batch reflects independent stock-price calculation"),B(Sell,"ok")&&I(Sell,"total")==1373&&I(Sell,"cost")==I(M(M(F.E(),"hold"),"food"),"cost"));
        const auto Before=Json(F.D()),Disk=Read(F.Store->Path());F.WriteOk=false;
        Check(TEXT("failed foreign sale keeps wallet goods stock ledger and disk; existing re-preview policy remains"),!Panel.Confirm(*F.G)&&Json(F.D())==Before&&Read(F.Store->Path())==Disk&&!Panel.CanConfirm(*F.G)&&Panel.Feedback.Contains(TEXT("保存失败")));F.WriteOk=true;
        Panel.Preview(*F.G,TEXT("food"),8,false);
        Check(TEXT("explicit retry preview preserves the unchanged batch price"),Json(Panel.Quote)==Json(Sell)&&Panel.CanConfirm(*F.G));
        if(!Check(TEXT("retry sells once then unloads eight food through existing cargo model"),Panel.Confirm(*F.G)&&!Panel.Confirm(*F.G)&&F.Cargo.Busy()&&F.Drain()&&WFEconomy::Units(F.E())==0))return Finish();
        Panel.Clear();Panel.Preview(*F.G,TEXT("parts"),8,true);const auto Buy=Clone(Panel.Quote);Save(TEXT("parts-quote.json"),Buy);
        Check(TEXT("eight manufactured parts use independent ascending unit-price calculation"),B(Buy,"ok")&&I(Buy,"total")==546);
        if(!Check(TEXT("purchase loads eight owned parts once and reduces only foreign stock"),Panel.Confirm(*F.G)&&!Panel.Confirm(*F.G)&&F.Drain()&&I(M(M(F.E(),"hold"),"parts"),"units")==8&&WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("parts"))==40))return Finish();
        Snapshot(TEXT("foreign-parts-loaded.json"));
        if(!Check(TEXT("same campaign starts return with durable mid-crossing pause"),F.G->ChooseDestination(TEXT("silent_relay"))&&F.G->Travel()&&F.Until([&](){return F.G->Flight.State.InterstellarTransfer.IsValid();})))return Finish();
        F.G->Pause();F.G->PrepareExit();Snapshot(TEXT("return-paused.json"));return Finish();
    }
    if(Mode==TEXT("reopen")){
        const auto Paused=Parse(Read(Out/TEXT("return-paused.json"))),Start=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_SEED"))));
        if(!Check(TEXT("fresh process restores exact return cargo cost money and market"),F.G->Session.IsValid()&&Json(F.D())==Json(Paused)))return Finish();F.Remote();
        if(!Check(TEXT("explicit C returns loaded ship to source system then existing relay market"),F.G->Travel()&&F.Until([&](){return F.G->Session.Dock()==TEXT("silent_relay");})&&F.Fly(TEXT("relay"))))return Finish();
        Check(TEXT("foreign production advances only on real arrivals and caps stock"),WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("parts"))==48&&WFEconomy::Stock(F.E(),TEXT("industrial_exchange"),TEXT("food"))==8);
        Panel.Preview(*F.G,TEXT("parts"),8,false);const auto Quote=Clone(Panel.Quote);Save(TEXT("return-parts-quote.json"),Quote);
        if(!Check(TEXT("return uses original market quote and inherited material cost"),B(Quote,"ok")&&I(Quote,"cost")==546&&Panel.Confirm(*F.G)&&!Panel.Confirm(*F.G)&&F.Drain()))return Finish();
        const int64 CashDelta=I(F.D(),"credits")-I(Start,"credits");int64 TotalDelta=0,Profit=0;int Buys=0,Sells=0;
        const auto InitialRows=A(M(Start,"economy"),"ledger"),Rows=A(F.E(),"ledger");
        for(int I0=InitialRows.Num();I0<Rows.Num();++I0){auto R=Rows[I0]->AsObject();TotalDelta+=I(R,"delta");if(S(R,"kind")==TEXT("buy"))++Buys;if(S(R,"kind")==TEXT("sell")){++Sells;Profit+=I(R,"profit");}}
        Check(TEXT("complete two-way trade has two buys two sales zero stock aboard and exact realized profit"),Buys==2&&Sells==2&&WFEconomy::Units(F.E())==0&&CashDelta==TotalDelta&&CashDelta==Profit&&Profit>0&&Count(F.E(),TEXT("module_fit"))==1);
        Save(TEXT("money.json"),Make({{"openingCredits",I(Start,"credits")},{"closingCredits",I(F.D(),"credits")},{"cashDelta",double(CashDelta)},{"realizedTradeProfit",double(Profit)},
            {"foodBuy",I(Parse(Read(Out/TEXT("food-quote.json"))),"cost")},{"foodSell",1373},{"partsBuy",546},{"partsSell",I(Quote,"total")}}));
        const auto Final=Json(F.D());F.G->PrepareExit();F.Open();F.Remote();
        Check(TEXT("settled roundtrip reopens without extra sale payout or stock refresh"),Json(F.D())==Final&&F.G->Session.IsValid());
        {FRun Old(Root/TEXT("save_legacy_foreign"));const auto OldPath=FPaths::GetPath(FPlatformMisc::GetEnvironmentVariable(TEXT("WF490_SEED")))/TEXT("foreign-docked.json");const auto D=Parse(Read(OldPath));
         Check(TEXT("old isolated foreign checkpoint loads unchanged and has no retrospectively granted market"),Old.Seed(D)&&Json(Old.D())==Json(D)&&!Has(Old.E(),"industrial_market"));}
        {FRun Future(Root/TEXT("save_future"));Future.Seed(F.D());auto D=Clone(F.D());Set(M(M(D,"economy"),"industrial_market"),"rules",2);const auto Text=FWayfarerSaveStore::Encode(D);
         FFileHelper::SaveStringToFile(Text,*Future.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);Future.Open();Check(TEXT("future foreign price rules protect the file instead of silently rolling back"),Future.Store->ReadOnly&&Read(Future.Store->Path())==Text);}
        Snapshot(TEXT("roundtrip-final.json"));return Finish();
    }
    return 2;
}
