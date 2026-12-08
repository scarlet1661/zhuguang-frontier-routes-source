#include "WayfarerPresentation265AuditCommandlet.h"
#include "WayfarerInterface226.h"
#include "WayfarerInterface231.h"
#include "WayfarerGameplay.h"
#include "WayfarerColdChain.h"
#include "WayfarerPackageAudit.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Modules/ModuleManager.h"
using namespace WFData;
namespace {
Map Complete(const WFUI226::FDevice& D){
    List Rows,Actions;for(const auto& R:D.Rows)Rows.Add(V(Make({{"key",R.Key},{"value",R.Value}})).Data);
    for(const auto& A:D.Actions)Actions.Add(V(Make({{"id",A.Id},{"name",A.Name},{"tag",A.Tag},{"reason",A.Reason},{"key",A.Key},{"enabled",A.Enabled}})).Data);
    return Make({{"id",D.Id},{"title",D.Title},{"status",D.Status},{"cause",D.Cause},{"next",D.Next},{"steps",D.Steps},{"rows",Rows},{"actions",Actions},{"fault",D.Fault},{"warning",D.Warning},{"crewLabel",D.CrewLabel},{"stepIndex",D.StepIndex},{"progress",D.Progress},{"duration",D.Duration},{"progressPaused",D.ProgressPaused}});
}
struct FFixture {
    FWayfarerCargo Cargo;TUniquePtr<FWayfarerGameplay> G;int Writes=0;bool CanSave=true;
    FFixture(){G=MakeUnique<FWayfarerGameplay>(WFPackageAudit::SyntheticSeed(),Cargo,[this](const Map&){Writes++;return CanSave;},[](int Lo,int){return Lo==0?99:18;});G->Resume();}
    bool Fault(){auto& S0=G->Session;bool OK=S0.HireEngineer().Ok&&S0.ConfigureEngineer(true,true,120).Ok&&S0.SelectOrder(TEXT("medical")).Ok&&S0.Act(TEXT("accept")).Ok&&S0.Act(TEXT("load")).Ok;
        auto F=FWayfarerSession::FlightFrom(S0.Data());F.Dock.Empty();F.SceneContext=TEXT("haven");OK&=S0.SaveFlight(FWayfarerSession::FlightData(F));G->Flight.State=F;S0.AdvanceVoyage(20);G->External=G->Seated=false;G->Feet=FWayfarerGameplay::Stations().FindChecked(TEXT("engineering"));G->TickNavigation(0,true);return OK&&WFCold::Broken(S0.Data());}
};
}
UWayfarerPresentation265AuditCommandlet::UWayfarerPresentation265AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerPresentation265AuditCommandlet::Main(const FString& Params){
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_PRESENTATION265_FIXED"))!=TEXT("MAIN265")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi"))||!FPaths::FileExists(FPaths::ProjectDir()/TEXT("presentation265-marker.json")))return 2;
    bool Passed=true,Equal=true,ReadOnly=true;int Frames=0,Screens=0;List Checks,Mismatches,Benchmarks;
    auto Check=[&](FString N,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",N},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("PRESENTATION265 %s %s"),*N,OK?TEXT("PASS"):TEXT("FAIL"));};
    const TArray<FString> Ids={TEXT("cargo"),TEXT("life"),TEXT("equipment"),TEXT("engineering"),TEXT("pump")};
    auto Probe=[&](FFixture& F,const FString& Label){
        auto& G=*F.G;const auto Before=Json(G.Session.Data());const auto Seq=G.Session.RepairEvents.Sequence();const int Writes=F.Writes;auto Batch=WFUI226::Devices(G);Frames++;
        Equal&=Batch.Num()==Ids.Num();
        for(int I=0;I<Batch.Num()&&I<Ids.Num();I++){Screens++;const auto Old=Complete(WFUI226::Device(G,Ids[I])),New=Complete(Batch[I]);
            if(Json(Old)!=Json(New)){Equal=false;Mismatches.Add(V(Make({{"state",Label},{"screen",Ids[I]},{"old",Old},{"new",New}})).Data);}}
        ReadOnly&=Before==Json(G.Session.Data())&&Seq==G.Session.RepairEvents.Sequence()&&Writes==F.Writes;
    };
    FFixture Real;Probe(Real,TEXT("new campaign"));Check(TEXT("actual hired medical contract reaches pump fault"),Real.Fault());Probe(Real,TEXT("unobserved attendance"));
    Real.G->TickEngineer(1,{TEXT("engineering"),true,false});Real.G->RepairTelemetry={true,{TEXT("engineering"),true,false}};Probe(Real,TEXT("real diagnosis progress"));
    Real.G->Panel=TEXT("engineering");Probe(Real,TEXT("terminal pauses working"));Real.G->Panel.Empty();Real.CanSave=false;
    Check(TEXT("actual write rejection produces failed-save state"),!Real.G->TickEngineer(1,{TEXT("engineering"),true,false})&&Real.G->EngineerSaveFailed);Probe(Real,TEXT("failed diagnosis"));
    Real.CanSave=true;Check(TEXT("retry remains unavailable away from crew management"),!Real.G->EngineerCommand(TEXT("retry"))&&Real.G->EngineerSaveFailed);
    Real.G->Feet=FWayfarerGameplay::Stations().FindChecked(TEXT("crew"));
    Check(TEXT("existing crew panel opens at its station"),Real.G->OpenPanel(TEXT("crew")));
    Check(TEXT("existing retry command succeeds through crew management"),Real.G->EngineerCommand(TEXT("retry")));Probe(Real,TEXT("retry while panel open"));
    Real.G->Resume();Probe(Real,TEXT("retry after panel closes"));
    for(int I=0;I<120&&WFCold::Broken(Real.G->Session.Data());I++){
        auto P=WFRepair::Resolve(Real.G->Session.Data());Real.G->RepairTelemetry={true,{P.TargetStationId,true,false}};Real.G->TickEngineer(.25,{P.TargetStationId,true,false});Probe(Real,FString::Printf(TEXT("repair frame %d"),I));
    }
    Check(TEXT("batch presentation does not prevent full real repair"),!WFCold::Broken(Real.G->Session.Data()));
    // Differential edge-state combinations: these deliberately include unknown
    // telemetry and protection flags, not a claim that every combination is reachable.
    FFixture Edge;Check(TEXT("edge-state base is a real committed fault"),Edge.Fault());const auto Seed=Clone(Edge.G->Session.Data());
    for(int State=0;State<12;State++)for(int Gate=0;Gate<8;Gate++)for(int Crew=0;Crew<3;Crew++){
        auto& G=*Edge.G;auto D=G.Session.Data();D->Values=Clone(Seed)->Values;auto V0=M(D,"voyage"),C=M(D,"engineer"),Job=M(C,"job");
        Set(V0,"event",State==10?"fan":"pump");Set(V0,"step",State%4);Set(V0,"resolved",State==11);Set(V0,"temperature",State==7?12.:4.);Set(V0,"quality",State==7?78.5:100.);Set(V0,"response",State==8?"bypass":State==9?"defer":"");Set(V0,"backup_on",State==6);Set(V0,"backup_left",State==6?36.:0.);
        Set(D,"spare",State%2==0);Set(D,"spare_issued",State%3==0);Set(D,"credits",State==5?60:1600);Set(D,"stage",State==0?"fault":"available");Set(D,"fault_step",State%4);
        Set(C,"assist",Crew!=0);Set(Job,"held",Crew==1);Set(Job,"phase",State%3==0?"permission":State%3==1?"working":"blocked");Set(Job,"action",WFRepair::Resolve(D).CanonicalActionId);Set(Job,"progress",State*.13);
        G.Paused=Gate==1;G.ReportOpen=Gate==2;G.Panel=Gate==3?TEXT("pump"):FString();G.Session.ReadOnly=Gate==4;G.EngineerSaveFailed=Gate==5;G.ExitSaveFailed=Gate==6;G.Flight.SaveFailed=Gate==7;G.RepairTelemetry={Crew!=0,{TEXT("pump"),Crew==2,Crew==1}};
        Probe(Edge,FString::Printf(TEXT("edge %d/%d/%d"),State,Gate,Crew));
    }
    Check(TEXT("all five screens match every field and action in the existing single-screen path"),Equal);
    Check(TEXT("read-only projection preserves campaign writer and event sequence"),ReadOnly);
    FFixture Fault;Check(TEXT("benchmark fault uses real gameplay"),Fault.Fault());FFixture Idle;
    uint64 Consumed=0;
    for(int Case=0;Case<2;Case++){
        auto& G=Case?*Fault.G:*Idle.G;List Rounds;TArray<double> OldTimes,NewTimes;
        auto Sample=[&](bool Batch,int N){const double Start=FPlatformTime::Seconds();for(int I=0;I<N;I++){
            if(Batch){for(const auto& D:WFUI226::Devices(G))Consumed+=D.Title.Len()+D.Actions.Num();}
            else for(const auto& Id:Ids){const auto D=WFUI226::Device(G,Id);Consumed+=D.Title.Len()+D.Actions.Num();}}
            return (FPlatformTime::Seconds()-Start)*1000000/N;};
        Sample(false,10);Sample(true,10);
        for(int Round=0;Round<7;Round++){double Old,New;if(Round%2){New=Sample(true,80);Old=Sample(false,80);}else{Old=Sample(false,80);New=Sample(true,80);}OldTimes.Add(Old);NewTimes.Add(New);Rounds.Add(V(Make({{"singleScreenLoopUs",Old},{"batchUs",New}})).Data);}
        OldTimes.Sort();NewTimes.Sort();Benchmarks.Add(V(Make({{"state",Case?"fault":"idle"},{"singleScreenLoopMedianUs",OldTimes[3]},{"batchMedianUs",NewTimes[3]},{"ratio",NewTimes[3]/OldTimes[3]},{"rounds",Rounds}})).Data);
        Check(Case?TEXT("fault projection CPU cost reduced"):TEXT("idle projection CPU cost reduced"),NewTimes[3]<OldTimes[3]);
    }
    auto Result=Make({{"task","MAIN265"},{"passed",Passed},{"cpuOnly",true},{"checks",Checks},{"differentialFrames",Frames},{"screenComparisons",Screens},{"mismatches",Mismatches},{"benchmarks",Benchmarks},{"consumed",double(Consumed)},{"gpuVerified",false},{"installed",false},{"moduleFile",FModuleManager::Get().GetModuleFilename(TEXT("WayfarerRuntime"))},{"limits","NullRHI device-data CPU timings only, not total frame time or GPU/client input acceptance. The single-screen API retains its original computation path."}});
    FFileHelper::SaveStringToFile(Json(Result),*(FPaths::ProjectDir()/TEXT("Automation/Evidence/presentation265-native.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;
}
