#include "WayfarerProcessing268AuditCommandlet.h"
#include "WayfarerNavigationMap.h"
#include "WayfarerGameplay.h"
#include "WayfarerCatalog.h"
#include "WayfarerStellar.h"
#include "Misc/FileHelper.h"
using namespace WFData;
UWayfarerProcessing268AuditCommandlet::UWayfarerProcessing268AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerProcessing268AuditCommandlet::Main(const FString&)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF575_FIXED"))!=TEXT("MAIN575")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF575_OUT"));bool Passed=true;List Checks;Map Frames=Make();
    auto Check=[&](const TCHAR* Name,bool OK){Passed&=OK;Checks.Add(V(Make({{"name",FString(Name)},{"passed",OK}})).Data);UE_LOG(LogTemp,Display,TEXT("MAP575 %s %s"),Name,OK?TEXT("PASS"):TEXT("FAIL"));return OK;};
    auto Finish=[&](){auto R=Make({{"passed",Passed},{"checks",Checks},{"frames",Frames},{"syntheticState",true},
        {"gpuVerified",false},{"installed",false},{"personalSaveAccessed",false}});
        FFileHelper::SaveStringToFile(Json(R),*(Out/TEXT("result.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);return Passed?0:7;};
    auto Saved=FWayfarerSession::Initial();int Attempts=0,Commits=0;bool WriteOk=true;
    FWayfarerCargo Cargo;FWayfarerGameplay G(Saved,Cargo,[&](const Map& D){Attempts++;if(!WriteOk)return false;Saved=Clone(D);Commits++;return true;});
    G.Paused=false;FWayfarerNavigationMap P;
    if(!Check(TEXT("existing initial synthetic state is valid"),G.Session.IsValid()&&G.Session.FreeFlight()))return Finish();
    const auto Before=Json(G.Session.Data());auto View=P.Read(G);Set(Frames,"initial",View);
    bool Coordinates=A(View,"nodes").Num()==9;
    for(auto V0:A(View,"nodes")){auto N0=V0->AsObject();auto Loc=WFStellar::Find(S(N0,"id"));auto Pos=A(N0,"positionSystemMetres");
        Coordinates&=Loc&&Pos.Num()==3&&Pos[0]->AsNumber()==Loc->Frame.Origin.X&&Pos[1]->AsNumber()==Loc->Frame.Origin.Y&&Pos[2]->AsNumber()==Loc->Frame.Origin.Z&&S(N0,"systemId")==Loc->System;}
    Check(TEXT("nine places use owning stellar coordinates and system IDs"),Coordinates);
    Check(TEXT("map click does not persist or depart"),P.Select(G,TEXT("meadow"))&&B(P.Read(G),"canConfirm")&&!B(P.Read(G),"canDepart")&&Json(G.Session.Data())==Before&&Attempts==0&&!G.Flight.Cruise);
    P.Cancel(G);Check(TEXT("cancel restores committed destination without write"),S(P.Read(G),"previewDestinationId")==TEXT("relay")&&!P.Confirm(G)&&Attempts==0);
    P.Select(G,TEXT("meadow"));WriteOk=false;const bool Failed=!P.Confirm(G);View=P.Read(G);Set(Frames,"write-failed",View);
    Check(TEXT("refused write keeps old route and selectable preview for retry"),Failed&&S(View,"previewDestinationId")==TEXT("meadow")&&S(View,"committedDestinationId")==TEXT("relay")&&B(View,"canConfirm")&&!S(View,"feedback").IsEmpty()&&Json(G.Session.Data())==Before&&Json(Saved)==Before&&Attempts==1&&Commits==0);
    WriteOk=true;Check(TEXT("retry commits exactly once; repeated confirm never departs"),P.Confirm(G)&&!P.Confirm(G)&&Commits==1&&Attempts==2&&G.Flight.Destination==TEXT("meadow")&&!G.Flight.Cruise&&G.Flight.State.Dock==TEXT("haven"));
    FWayfarerCargo ReopenedCargo;FWayfarerGameplay Reopened(Saved,ReopenedCargo,[](const Map&){return true;});Reopened.Paused=false;
    FWayfarerNavigationMap Fresh;View=Fresh.Read(Reopened);Set(Frames,"reopened",View);
    Check(TEXT("new controller restores only persisted route, no pending preview or repeat commit"),S(View,"previewDestinationId")==TEXT("meadow")&&S(View,"feedback").IsEmpty()&&!Fresh.Confirm(Reopened));
    P.Select(G,TEXT("relay"));G.Session.ReadOnly=true;View=P.Read(G);Set(Frames,"read-only",View);
    Check(TEXT("read-only selection remains a preview and cannot write"),!B(View,"canConfirm")&&!P.Confirm(G)&&Attempts==2);G.Session.ReadOnly=false;
    P.Select(G,TEXT("industrial_exchange"));View=P.Read(G);Set(Frames,"missing-jump",View);
    Check(TEXT("unavailable interstellar corridor cannot be confirmed"),!B(View,"canConfirm")&&!P.Confirm(G)&&Attempts==2);
    const auto BeforeTask=Json(G.Session.Data());const auto Remote=P.SelectTask(G,TEXT("mine_ore"));
    Check(TEXT("remote contract previews pickup port, without selecting or accepting order"),S(Remote,"nextAction")==TEXT("preview")&&S(Remote,"targetId")==TEXT("mine_surface")&&S(P.Read(G),"previewDestinationId")==TEXT("mine_surface")&&Json(G.Session.Data())==BeforeTask&&Attempts==2);
    const auto Local=P.SelectTask(G,TEXT("relief"));
    Check(TEXT("local contract returns detail instruction without transaction"),S(Local,"nextAction")==TEXT("orders")&&Json(G.Session.Data())==BeforeTask&&Attempts==2);
    G.Paused=true;P.Select(G,TEXT("relay"));Check(TEXT("pause cannot commit or depart"),!P.Confirm(G)&&!B(P.Read(G),"canDepart")&&Attempts==2);G.Paused=false;
    G.Flight.State.Dock.Empty();P.Select(G,TEXT("relay"));View=P.Read(G);Set(Frames,"in-flight-browse",View);
    Check(TEXT("in-flight browsing cannot introduce diversion"),!B(View,"canConfirm")&&!P.Confirm(G)&&Attempts==2);
    G.Flight.State=FWayfarerSession::FlightFrom(G.Session.Data());P.Cancel(G);
    if(!Check(TEXT("existing contract acceptance and loading still run"),G.Act(TEXT("accept"))&&G.Act(TEXT("load"))&&Cargo.Busy()))return Finish();
    const int LoadedWrites=Attempts;P.Select(G,TEXT("relay"));View=P.Read(G);Set(Frames,"loading",View);
    Check(TEXT("cargo jobs block selection and departure without bypass"),!B(View,"canConfirm")&&!B(View,"canDepart")&&!P.Confirm(G)&&Attempts==LoadedWrites);
    Cargo.Finish(G.Session.Data());const auto Loaded=P.SelectTask(G,TEXT("relief"));
    Check(TEXT("loaded task points to contract delivery, not arbitrary selected port"),S(Loaded,"nextAction")==TEXT("preview")&&S(Loaded,"targetId")==G.Session.DeliveryPort()&&S(P.Read(G),"previewDestinationId")==G.Session.DeliveryPort()&&!P.Confirm(G)&&Attempts==LoadedWrites);
    Set(Frames,"loaded-contract",P.Read(G));
    return Finish();
}
