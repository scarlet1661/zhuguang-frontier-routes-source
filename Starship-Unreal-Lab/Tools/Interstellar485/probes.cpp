#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerInterstellar.h"
#include "WayfarerQuantumNavigation.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include <limits>
using namespace WFData;
using namespace WFInterstellar;

UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet()
{ IsClient=false; IsServer=false; IsEditor=true; LogToConsole=true; }

int32 UWayfarerProcessing268AuditCommandlet::Main(const FString& Params)
{
    if (FPlatformMisc::GetEnvironmentVariable(TEXT("WF485_FIXED")) != TEXT("MAIN485")
        || !FParse::Param(FCommandLine::Get(), TEXT("nullrhi"))
        || !FPaths::FileExists(FPaths::ProjectDir()/TEXT("processing268-marker.json"))) return 2;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF485_OUT"));
    const FString Mode=FPlatformMisc::GetEnvironmentVariable(TEXT("WF485_PHASE"));
    bool Passed=true; List Checks, Samples;
    auto Check=[&](const TCHAR* Name, bool Ok) { Passed &= Ok; Checks.Add(V(Make({{"name",FString(Name)},{"passed",Ok}})).Data);
        UE_LOG(LogTemp,Display,TEXT("JUMP485 %s %s"),Name,Ok?TEXT("PASS"):TEXT("FAIL")); return Ok; };
    auto Save=[&](const TCHAR* Name,const Map& Data) { return FFileHelper::SaveStringToFile(Json(Data),*(Out/Name),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM); };
    auto Load=[&](const TCHAR* Name) { FString Text; FFileHelper::LoadFileToString(Text,*(Out/Name)); return Parse(Text); };
    auto Sample=[&](const FPlan& P,const FState& S) { auto D=Record(P,S); Set(D,"phase",static_cast<int32>(Phase(P,S))); Set(D,"current_system",CurrentSystem(P,S)); Samples.Add(V(D).Data); };
    auto Finish=[&]() { Save(*(Mode+TEXT("-result.json")),Make({{"task","MAIN485"},{"passed",Passed},{"checks",Checks},{"samples",Samples},
        {"osInput",false},{"nativeWindows",0},{"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false},
        {"scope","Native corridor model and separate JSON checkpoint process recovery only. No gameplay admission, campaign migration, fee, market, scene or GPU acceptance."}})); return Passed?0:7; };

    FPlan Outbound=Plan(TEXT("home")),Inbound=Plan(TEXT("neighbor_industrial")); FState State;
    if(Mode==TEXT("routing")) {
        bool Preserved=true,CrossRejected=true;int Count=0;
        for(const auto& A:WFStellar::Locations())for(const auto& B:WFStellar::Locations())if(A.Id!=B.Id) {
            const auto Entry=WFQuantumNavigation::DepartureGate(A.Id);
            auto Original=WFQuantumNavigation::Plan(A.Id,B.Id,Entry),Guarded=LocalQuantumPlan(A.Id,B.Id,Entry);
            Preserved &= Original.Valid&&Guarded.Valid&&Equal(V(WFTransit::Record(Original,{})).Data,V(WFTransit::Record(Guarded,{})).Data);
            ++Count;
        }
        for(const auto& A:WFStellar::Locations()) {
            CrossRejected &= !LocalQuantumPlan(A.Id,TEXT("industrial_exchange"),WFQuantumNavigation::DepartureGate(A.Id)).Valid
                &&!LocalQuantumPlan(TEXT("industrial_exchange"),A.Id,FVector3d(0,0,-100)).Valid;
        }
        Check(TEXT("all 56 existing local quantum plans preserve exact record and timing"),Preserved&&Count==56);
        Check(TEXT("industrial system is excluded from ordinary quantum in both directions"),CrossRejected);
        Check(TEXT("only the restored-relay and industrial-port endpoints form the corridor"),
            CorridorPlan(TEXT("silent_relay"),TEXT("industrial_exchange")).Valid
            &&CorridorPlan(TEXT("industrial_exchange"),TEXT("silent_relay")).Valid
            &&!CorridorPlan(TEXT("haven"),TEXT("industrial_exchange")).Valid
            &&!CorridorPlan(TEXT("industrial_exchange"),TEXT("haven")).Valid);
        Check(TEXT("unknown/self destinations have no implicit route"),SystemForPort(TEXT("unknown")).IsEmpty()
            &&!LocalQuantumPlan(TEXT("unknown"),TEXT("haven"),FVector3d(0,0,-100)).Valid
            &&!CorridorPlan(TEXT("silent_relay"),TEXT("silent_relay")).Valid
            &&!CorridorPlan(TEXT("silent_relay"),TEXT("unknown")).Valid);
        return Finish();
    }
    Check(TEXT("one bidirectional corridor keeps the existing restored-relay endpoint"),Outbound.Valid&&Inbound.Valid
        &&Outbound.Origin.Port==TEXT("silent_relay")&&Outbound.Destination.Port==TEXT("industrial_exchange")
        &&Inbound.Origin.System==Outbound.Destination.System&&Inbound.Destination.System==Outbound.Origin.System
        &&Outbound.Origin.Gate==WFStellar::Find(TEXT("silent_relay"))->QuantumGate);
    Check(TEXT("unknown system cannot silently use home route"),!Plan(TEXT("unknown")).Valid);
    Check(TEXT("both endpoints keep separate local frames and a 50km station clearance"),
        Outbound.Origin.Frame.ToLocal(Outbound.Origin.Gate).Equals(FVector3d(0,0,-50000),.001)
        &&Outbound.Destination.Frame.ToLocal(Outbound.Destination.Gate).Equals(FVector3d(0,0,-50000),.001));

    if(Mode==TEXT("reopen")) {
        FPlan P; FState S;
        if(!Check(TEXT("fresh process restores outbound checkpoint in crossing"),Restore(Load(TEXT("outbound-mid.json")),P,S)
            &&Phase(P,S)==EPhase::Crossing&&S.Elapsed==13&&CurrentSystem(P,S)==TEXT("home")))return Finish();
        auto End=Advance(P,S,100);
        Check(TEXT("outbound remainder is 15 seconds with one arrival edge"),End.Valid&&End.Consumed==15&&End.JustArrived
            &&CurrentSystem(P,End.State)==TEXT("neighbor_industrial")&&!Advance(P,End.State,100).JustArrived);
        Check(TEXT("recovered outbound matches uninterrupted endpoint"),Equal(V(Record(P,End.State)).Data,V(Load(TEXT("outbound-arrived.json"))).Data));
        if(!Check(TEXT("fresh process restores paused return without starting it"),Restore(Load(TEXT("return-mid.json")),P,S)
            &&P.Origin.System==TEXT("neighbor_industrial")&&S.Paused&&S.Elapsed==10
            &&Advance(P,S,100).Consumed==0))return Finish();
        S.Paused=false;auto Home=Advance(P,S,100);
        Check(TEXT("return consumes 18 seconds and finishes in original frame once"),Home.Valid&&Home.Consumed==18&&Home.JustArrived
            &&CurrentSystem(P,Home.State)==TEXT("home")&&P.Destination.Gate==Outbound.Origin.Gate
            &&!Advance(P,Home.State,1).JustArrived);
        Sample(P,Home.State);
        Check(TEXT("fresh process cancelled checkpoint never resumes traversal"),Restore(Load(TEXT("cancelled.json")),P,S)
            &&Phase(P,S)==EPhase::Cancelled&&Advance(P,S,100).Consumed==0&&CurrentSystem(P,S)==TEXT("home"));
        return Finish();
    }

    Sample(Outbound,State);
    State=Advance(Outbound,State,5.9).State;
    Check(TEXT("alignment can be aborted without changing system or repeating action"),CanCancel(Outbound,State)&&Cancel(Outbound,State)
        &&!Cancel(Outbound,State)&&CurrentSystem(Outbound,State)==TEXT("home")&&Advance(Outbound,State,100).Consumed==0);
    Check(TEXT("cancelled checkpoint written"),Save(TEXT("cancelled.json"),Record(Outbound,State)));
    State=FState(); State.Paused=true;
    Check(TEXT("paused alignment does not consume time or accept cancellation"),Advance(Outbound,State,10).Consumed==0&&!Cancel(Outbound,State));
    State.Paused=false;State=Advance(Outbound,State,6).State;Sample(Outbound,State);
    const auto Before=Json(Record(Outbound,State));
    Check(TEXT("at crossing boundary cancel is refused and state remains identical"),Phase(Outbound,State)==EPhase::Crossing
        &&!Cancel(Outbound,State)&&Before==Json(Record(Outbound,State)));
    State=Advance(Outbound,State,7).State;Sample(Outbound,State);
    Check(TEXT("outbound checkpoint written without changing current system"),State.Elapsed==13&&CurrentSystem(Outbound,State)==TEXT("home")
        &&Save(TEXT("outbound-mid.json"),Record(Outbound,State)));
    State.Paused=true;auto Paused=Advance(Outbound,State,500);
    Check(TEXT("pause during crossing freezes progress and arrival event"),Paused.Valid&&Paused.Consumed==0&&!Paused.JustArrived&&Paused.State.Elapsed==13);
    State.Paused=false;State=Advance(Outbound,State,11).State;Sample(Outbound,State);
    Check(TEXT("arrival effects do not unlock destination system before exit confirmation"),Phase(Outbound,State)==EPhase::Exiting&&CurrentSystem(Outbound,State)==TEXT("home"));
    State.Paused=true;Check(TEXT("exit confirmation also freezes when paused"),Advance(Outbound,State,100).Consumed==0);State.Paused=false;
    auto End=Advance(Outbound,State,100);State=End.State;Sample(Outbound,State);
    Check(TEXT("large delta consumes only remaining four seconds and emits arrival once"),End.Valid&&End.JustArrived&&End.Consumed==4
        &&CurrentSystem(Outbound,State)==TEXT("neighbor_industrial")&&!Advance(Outbound,State,100).JustArrived);
    Check(TEXT("uninterrupted outbound endpoint written"),Save(TEXT("outbound-arrived.json"),Record(Outbound,State)));
    FState Chunked;int Arrivals=0;for(int J=0;J<3000;J++){auto Step=Advance(Outbound,Chunked,.02);Arrivals+=Step.JustArrived?1:0;Chunked=Step.State;}
    Check(TEXT("small frame steps and one large step reach the same endpoint"),Arrivals==1&&Equal(V(Record(Outbound,Chunked)).Data,V(Record(Outbound,State)).Data));
    State=Advance(Inbound,FState(),10).State;State.Paused=true;
    Check(TEXT("return checkpoint written in second system with pause retained"),Save(TEXT("return-mid.json"),Record(Inbound,State)));

    const auto Good=Record(Outbound,FState());
    for(int Case=0;Case<8;Case++) {
        auto Bad=Clone(Good);
        switch(Case){case 0:Set(Bad,"rules",2);break;case 1:Set(Bad,"elapsed",-1);break;case 2:Set(Bad,"elapsed",29);break;
        case 3:Set(Bad,"origin_system","unknown");break;case 4:Set(Bad,"destination_system","home");break;
        case 5:Set(Bad,"paused","false");break;case 6:Set(Bad,"elapsed",6);Set(Bad,"cancelled",true);break;case 7:Set(Bad,"extra",1);break;}
        FPlan P=Inbound;FState S;S.Elapsed=12;
        const auto Saved=Json(Record(P,S));
        const FString Name=FString::Printf(TEXT("malformed/future checkpoint %d rejected without replacing live state"),Case);
        Check(*Name,!Restore(Bad,P,S)&&Json(Record(P,S))==Saved);
    }
    const auto InvalidDelta=Advance(Outbound,FState(),std::numeric_limits<double>::quiet_NaN());
    Check(TEXT("negative/non-finite tick cannot corrupt checkpoint"),!Advance(Outbound,FState(),-1).Valid&&!InvalidDelta.Valid&&InvalidDelta.State.Elapsed==0);
    return Finish();
}
