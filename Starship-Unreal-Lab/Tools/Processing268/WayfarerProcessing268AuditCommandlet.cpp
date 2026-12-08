#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerProcessing.h"
#include "WayfarerGameplay.h"
#include "WayfarerSaveStore.h"
#include "WayfarerEconomy.h"
#include "WayfarerBusiness.h"
#include "WayfarerCatalog.h"
#include "WayfarerView.h"
#include "Hash/Blake3.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
namespace {
FString Read(const FString& P){FString S0;FFileHelper::LoadFileToString(S0,*P);return S0;}
struct FRun {
    FString Root;TUniquePtr<FWayfarerSaveStore> Store;FWayfarerCargo Cargo;TUniquePtr<FWayfarerGameplay> G;bool WriteOk=true;int Writes=0,Reopens=0;
    explicit FRun(const FString& P):Root(P){Open();}
    void Open(){Store=FWayfarerSaveStore::Fixture(Root);auto D0=Store->Load();Cargo=FWayfarerCargo();for(int J=0;J<5;J++)Cargo.Homes[J]=FVector3f(0,0,-J*1.5f);
        G=MakeUnique<FWayfarerGameplay>(D0,Cargo,[this](const Map& D){Writes++;return WriteOk&&Store->Persist(D);},[](int Lo,int){return Lo==0?99:18;});G->StellarEnabled=true;
        G->Flight.ConfigureSurfacePorts({WFSurface::AgriculturalProfile(),WFSurface::MiningProfile()},[](FVector3f A,FVector3f B){return !A.ContainsNaN()&&!B.ContainsNaN();});G->Resume();Remote();}
    void Remote(){G->External=true;G->Seated=false;G->ClosePanel();G->Feet=FVector3f(1.3f,.08f,1.4f);}
    Map D(){return G->Session.Data();}Map E(){return M(D(),"economy");}Map Held(const char* Good){return M(M(E(),"hold"),Good);}Map Status(){return WFProcessing::Status(D());}
    bool Seed(const Map& D0){if(!Store->Persist(D0))return false;G.Reset();Open();return G->Session.IsValid();}
    bool Reload(){if(!G->PrepareExit())return false;const auto Before=Json(D());G.Reset();Open();Reopens++;return !Store->ReadOnly&&Before==Json(D());}
    bool Drain(){for(int J=0;J<3000&&Cargo.Busy();J++)G->TickCargo(.1f,true);return !Cargo.Busy();}
    bool Fly(const FString& Port){Remote();if(!G->Travel())return false;G->External=false;for(int J=0;J<30000&&G->Flight.State.Dock.IsEmpty();J++){G->TickNavigation(.02f,true);if(J==400){if(!Reload()||!G->Travel())return false;G->External=false;}if(G->Flight.SaveFailed)return false;}Remote();return G->Session.Dock()==Port;}
};
}
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params){
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PROCESSING268_FIXED"))!=TEXT("MAIN268")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("processing268-marker.json")))return 2;
    bool Passed=true;List Checks;auto Check=[&](const FString& N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("PROCESSING268 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    const FString Root=FPaths::ProjectDir()/TEXT("Automation/Verification/save_processing268_")+FGuid::NewGuid().ToString(EGuidFormats::Digits);FRun F(Root/TEXT("save_chain"));
    auto Finish=[&](){auto Result=Make({{"task","MAIN268"},{"passed",Passed},{"checks",Checks},{"fixtures",Root},{"reopens",F.Reopens},{"finalState",F.D()},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))},{"limits","NullRHI actual gameplay/state and durable synthetic saves; collision callback only tests finite positions, not new physical art or GPU/Slate input."}});FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/processing268-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    Check(TEXT("new and static legacy campaign inspection does not create processing records"),!B(F.G->Session.ProcessingQuote(),"ok")&&!Has(F.E(),"processing")&&!Has(F.D(),"state_schema"));
    if(!Check(TEXT("actual mine contract loads flies delivers and permits own ore procurement"),F.G->ChooseTransportRoute(TEXT("mine_supply"))&&F.G->Act(TEXT("accept"))&&F.G->Act(TEXT("load"))&&F.Drain()&&F.Fly(TEXT("mine_surface"))&&F.G->Act(TEXT("deliver"))&&F.Drain()&&F.G->Trade(F.G->Session.Quote(TEXT("ore"),8,true))&&F.Drain()&&F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))))return Finish();
    const auto Old=Clone(F.D());const auto OldDisk=Read(F.Store->Path());const int OldVersion=I(Old,"state_schema"),BeforeCredits=I(F.D(),"credits"),BeforeCost=I(F.Held("ore"),"cost"),Writes=F.Writes;
    auto Q=F.G->Session.ProcessingQuote();const int Cost=I(M(Q,"event"),"input_cost"),Job=I(M(Q,"event"),"id");
    for(int J=0;J<100;J++){F.G->Session.ProcessingQuote();F.Status();}
    Check(TEXT("quote is read only, prices exactly four own units and never reserves public factory stock"),B(Q,"ok")&&I(M(Q,"event"),"fee")==80&&Cost==BeforeCost/2&&F.Writes==Writes&&Read(F.Store->Path())==OldDisk&&Json(F.D())==Json(Old));
    F.G->Pause();const int AfterPauseWrites=F.Writes;const auto AfterPauseDisk=Read(F.Store->Path());Check(TEXT("pause rejects processing without additional writes"),!F.G->StartProcessing(Q)&&F.Writes==AfterPauseWrites&&Read(F.Store->Path())==AfterPauseDisk&&Json(F.D())==Json(Old));F.G->Resume();F.Remote();
    F.G->Panel=TEXT("map");Check(TEXT("open panel rejects processing without writes"),!F.G->StartProcessing(Q)&&F.Writes==AfterPauseWrites&&Json(F.D())==Json(Old));F.G->ClosePanel();
    F.G->Session.ReadOnly=true;Check(TEXT("protected session rejects processing"),!F.G->StartProcessing(Q)&&F.Writes==AfterPauseWrites&&Json(F.D())==Json(Old));F.G->Session.ReadOnly=false;
    F.WriteOk=false;Check(TEXT("failed submission leaves credits goods job schema disk and machinery unchanged"),!F.G->StartProcessing(Q)&&Json(F.D())==Json(Old)&&Read(F.Store->Path())==OldDisk&&!F.Cargo.Busy());F.WriteOk=true;
    auto Forged=Clone(Q);Set(M(Forged,"event"),"fee",1);Check(TEXT("tampered price cannot confirm"),!F.G->StartProcessing(Forged)&&Json(F.D())==Json(Old));
    const auto PublicBefore=Json(M(F.E(),"stocks"));
    if(!Check(TEXT("explicit confirm promotes to v13 and starts unloading own ore atomically"),F.G->StartProcessing(Q)&&F.Cargo.Busy()&&I(F.D(),"state_schema")==13&&I(F.D(),"credits")==BeforeCredits-80&&I(F.Held("ore"),"units")==4&&I(F.Held("ore"),"cost")==BeforeCost-Cost&&B(F.Status(),"active")&&Json(M(F.E(),"stocks"))==PublicBefore))return Finish();
    const auto Started=Clone(F.D());TArray<FString> Archives;IFileManager::Get().FindFiles(Archives,*(F.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-*"),OldVersion)),true,false);bool Exact=false;for(auto N:Archives)Exact|=Read(FPaths::GetPath(F.Store->Path())/N)==OldDisk;
    Check(TEXT("schema promotion preserves byte exact original older envelope"),Exact);
    Check(TEXT("processing material cost includes input basis plus fee, off ship"),N(WFBusiness::Summary(F.D()),"processingCost")==Cost+80&&WFEconomy::Units(F.E())==4&&WFView::Ledger(*F.G).Contains(TEXT("厂内物料")));
    Check(TEXT("unloading blocks departure and stale submission cannot be repeated"),!F.G->Travel()&&!F.G->StartProcessing(Q));
    Check(TEXT("reopen during unload restores one paid processing job"),F.Reload()&&F.Drain()&&I(F.Status(),"remaining")==2&&!F.G->StartProcessing(Q));
    const auto Idle=Json(F.D());for(int J=0;J<200;J++)F.G->TickNavigation(.1f,true);
    Check(TEXT("idle pause and reload never advance production or allow early collection"),Json(F.D())==Idle&&!F.G->CollectProcessing(Job)&&F.Reload()&&I(F.Status(),"remaining")==2);
    if(!Check(TEXT("one click outbound voyage with in flight reload advances one processing cycle"),F.G->ChooseDestination(TEXT("meadow"))&&F.Fly(TEXT("meadow"))&&I(F.Status(),"remaining")==1&&!F.G->CollectProcessing(Job)))return Finish();
    Check(TEXT("saving same dock does not accelerate processing"),F.G->Session.SaveFlight(FWayfarerSession::FlightData(F.G->Flight.State))&&I(F.Status(),"remaining")==1);
    if(!Check(TEXT("return voyage makes completed parts available only at haven"),F.G->ChooseDestination(TEXT("haven"))&&F.Fly(TEXT("haven"))&&B(F.Status(),"ready")&&B(F.Status(),"canCollect")&&F.Reload()))return Finish();
    const auto Ready=Clone(F.D());
    {FRun R(Root/TEXT("save_reserved"));Check(TEXT("contract capacity fixture loaded"),R.Seed(Ready));Check(TEXT("contract reserves all remaining twenty units"),R.G->SelectOrder(TEXT("bulk"))&&R.G->Act(TEXT("accept"))&&WFEconomy::Reserved(R.D())==20);const auto ReservedBefore=Json(R.D());Check(TEXT("reserved contract cargo prevents collection but keeps finished goods in factory"),!B(R.Status(),"canCollect")&&!R.G->CollectProcessing(Job)&&Json(R.D())==ReservedBefore&&R.Reload()&&B(R.Status(),"ready"));}
    const auto ReadyDisk=Read(F.Store->Path());F.WriteOk=false;Check(TEXT("failed collection retains exact completed job and balance on disk"),!F.G->CollectProcessing(Job)&&Json(F.D())==Json(Ready)&&Read(F.Store->Path())==ReadyDisk&&!F.Cargo.Busy());F.WriteOk=true;
    Check(TEXT("wrong job identity cannot collect"),!F.G->CollectProcessing(Job+1));
    if(!Check(TEXT("collection loads four parts with full input plus fee basis without public stock duplication"),F.G->CollectProcessing(Job)&&F.Cargo.Busy()&&!B(F.Status(),"active")&&I(F.Held("parts"),"units")==4&&I(F.Held("parts"),"cost")==Cost+80&&N(WFBusiness::Summary(F.D()),"processingCost")==0&&Json(M(F.E(),"stocks"))==Json(M(M(Ready,"economy"),"stocks"))))return Finish();
    Check(TEXT("reopen in loading and repeated collection cannot duplicate goods"),F.Reload()&&F.Drain()&&!F.G->CollectProcessing(Job)&&I(F.Held("parts"),"units")==4&&I(F.D(),"credits")==BeforeCredits-80);
    auto Sale1=F.G->Session.Quote(TEXT("parts"),2,false);const int Cost1=I(Sale1,"cost"),Revenue1=I(Sale1,"total");Check(TEXT("partial sale reload preserves remaining production cost"),F.G->Trade(Sale1)&&F.Reload()&&F.Drain()&&I(F.Held("parts"),"cost")==Cost+80-Cost1);
    auto Sale2=F.G->Session.Quote(TEXT("parts"),2,false);Check(TEXT("final sale realizes fee exactly once and contributes goods to real market"),I(Sale2,"cost")+Cost1==Cost+80&&F.G->Trade(Sale2)&&F.Drain()&&F.Reload()&&I(F.Held("parts"),"units")==0&&I(F.Held("parts"),"cost")==0&&I(F.D(),"credits")==BeforeCredits-80+Revenue1+I(Sale2,"total"));
    Check(TEXT("next processing job has a new identity and rejects old quotes"),!F.G->StartProcessing(Q)&&F.G->StartProcessing(F.G->Session.ProcessingQuote())&&I(F.Status(),"id")==Job+1&&F.Reload()&&F.Drain());
    {FRun R(Root/TEXT("save_archive_failure"));Check(TEXT("archive failure fixture seeded"),R.Seed(Old));const auto Bytes=Read(R.Store->Path());FTCHARToUTF8 Utf(*Bytes);const auto Archive=R.Store->Path()+FString::Printf(TEXT(".upgrade-v%d-"),OldVersion)+LexToString(FBlake3::HashBuffer(Utf.Get(),Utf.Length()));IFileManager::Get().MakeDirectory(*Archive,true);Check(TEXT("actual version archive failure refuses processing and retains original bytes"),!R.G->StartProcessing(R.G->Session.ProcessingQuote())&&Json(R.D())==Json(Old)&&Read(R.Store->Path())==Bytes);}
    {FRun R(Root/TEXT("save_other_writer"));Check(TEXT("other writer fixture seeded"),R.Seed(Ready));auto Other=FWayfarerSaveStore::Fixture(R.Root);auto OtherState=Other->Load();Journal(OtherState,TEXT("independent synthetic writer"));const bool Written=Other->Persist(OtherState);const auto Bytes=Read(Other->Path());Check(TEXT("concurrent writer cannot be overwritten by stale collection"),Written&&!R.G->CollectProcessing(Job)&&Json(R.D())==Json(Ready)&&Read(Other->Path())==Bytes);}
    {FRun R(Root/TEXT("save_future"));Check(TEXT("future fixture seeded"),R.Seed(Ready));auto Future=Clone(Ready);Set(Future,"state_schema",14);auto Bytes=FWayfarerSaveStore::Encode(Future);FFileHelper::SaveStringToFile(Bytes,*R.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);auto Guard=FWayfarerSaveStore::Fixture(R.Root);Guard->Load();Check(TEXT("future schema protects main file without falling back to older work order"),Guard->ReadOnly&&!Guard->Persist(Ready)&&Read(Guard->Path())==Bytes);
        Future=Clone(Ready);Set(M(M(Future,"economy"),"processing"),"rules",2);Bytes=FWayfarerSaveStore::Encode(Future);FFileHelper::SaveStringToFile(Bytes,*R.Store->Path(),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);Guard=FWayfarerSaveStore::Fixture(R.Root);Guard->Load();Check(TEXT("future processing rules are read only even with current envelope version"),Guard->ReadOnly&&Read(Guard->Path())==Bytes);}
    for(const char* Field:{"input_cost","fee","ready_cycle","output_units","id"}){auto Bad=Clone(Started);auto Entry=A(M(Bad,"economy"),"ledger").Last()->AsObject();Set(Entry,Field,I(Entry,Field)+1);Check(TEXT("ledger rejects altered processing field ")+Key(Field),!FWayfarerSession::Valid(Bad));}
    {auto Bad=Clone(Started);Set(M(M(M(Bad,"economy"),"processing"),"job"),"ready_cycle",0);Check(TEXT("forged ready time is rejected"),!FWayfarerSession::Valid(Bad));Set(Bad,"state_schema",12);Check(TEXT("processing cannot be relabelled as old schema"),!FWayfarerSaveStore::Decode(FWayfarerSaveStore::Encode(Bad)));}
    Check(TEXT("final persisted campaign and costs pass independent ledger replay"),FWayfarerSession::Valid(F.D())&&FWayfarerSaveStore::Decode(Read(F.Store->Path())).IsValid());
    return Finish();
}
