#include "WayfarerNavigationMap.h"
#include "WayfarerGameplay.h"
#include "WayfarerCatalog.h"
#include "WayfarerEconomy.h"
#include "WayfarerStellar.h"
#include "WayfarerRoutePreview.h"
#include "WayfarerView.h"
using namespace WFData;

void FWayfarerNavigationMap::Synchronize(const FWayfarerGameplay& G)
{
    const FString Next=G.Flight.State.Dock+TEXT("|")+G.Flight.Destination+TEXT("|")+
        G.Session.ContractId()+TEXT("|")+G.Session.Stage();
    if(Context!=Next){Context=Next;Selected=G.Flight.Destination;Feedback.Empty();}
}
void FWayfarerNavigationMap::Cancel(const FWayfarerGameplay& G)
{
    Synchronize(G);Selected=G.Flight.Destination;Feedback.Empty();
}
bool FWayfarerNavigationMap::Select(const FWayfarerGameplay& G,const FString& Place)
{
    Synchronize(G);
    if(!WFStellar::Find(Place)||!WFCatalog::FindPlace(Place))return false;
    Selected=Place;Feedback.Empty();return true;
}
List FWayfarerNavigationMap::Tasks(const FWayfarerGameplay& G)
{
    List Result;const auto D=G.Session.Data();
    for(const auto& C:WFCatalog::Contracts()){
        const auto Offer=G.Session.OrderOffer(C.Id);
        FString Stage,Target,Action;
        if(B(Offer,"settled")){Stage=TEXT("settled");Action=TEXT("none");}
        else if(B(Offer,"active")){
            const bool Loaded=I(D,"loaded")>0;
            Stage=Loaded?TEXT("loaded"):TEXT("accepted");
            Target=G.Session.DeliveryPort();Action=Loaded?TEXT("preview"):TEXT("orders");
        }else if(!G.Session.FreeFlight())continue;
        else{
            const FString Origin=C.FixedOrigin.IsEmpty()?G.Flight.State.Dock:C.FixedOrigin;
            if(Origin.IsEmpty())continue;
            const bool Local=Origin==G.Flight.State.Dock;
            Stage=Local?TEXT("local"):TEXT("remote");
            Target=Origin;Action=Local?TEXT("orders"):TEXT("preview");
        }
        Result.Add(V(Make({{"id",C.Id},{"name",C.Name},{"targetId",Target},
            {"stage",Stage},{"nextAction",Action},{"offer",Offer}})).Data);
    }
    return Result;
}
Map FWayfarerNavigationMap::SelectTask(const FWayfarerGameplay& G,const FString& Id)
{
    Synchronize(G);
    for(const auto& Value:Tasks(G)){
        const auto Task=Value->AsObject();if(S(Task,"id")!=Id)continue;
        if(S(Task,"nextAction")==TEXT("preview"))Select(G,S(Task,"targetId"));
        // Opening order details is a UI instruction, never SelectOrder/accept/load.
        return Task;
    }
    return Make({{"id",Id},{"nextAction","none"}});
}
Map FWayfarerNavigationMap::Read(const FWayfarerGameplay& G)
{
    Synchronize(G);List Nodes;
    for(const auto& Location:WFStellar::Locations()){
        const auto* Place=WFCatalog::FindPlace(Location.Id);if(!Place)continue;
        List Position={V(Location.Frame.Origin.X).Data,V(Location.Frame.Origin.Y).Data,V(Location.Frame.Origin.Z).Data};
        Nodes.Add(V(Make({{"id",Location.Id},{"name",Place->Name},{"systemId",Location.System},
            {"positionSystemMetres",Position}})).Data);
    }
    const auto Preview=WFRoutePreview::ForSession(G.Session,Selected);
    const bool Committed=Selected==G.Flight.Destination;
    FString Reason;
    if(G.Session.ReadOnly)Reason=TEXT("存档受保护，当前不能修改航线。");
    else if(G.Cargo.Busy())Reason=TEXT("搬运车归位后可选择航线。");
    else if(!G.RemoteServices())Reason=TEXT("停靠后选择航线。");
    else if(!G.Session.FreeFlight())Reason=TEXT("请先完成当前委托。");
    else if(!B(Preview,"valid"))Reason=S(Preview,"reason");
    const bool CanConfirm=!Committed&&Reason.IsEmpty()&&B(Preview,"valid");
    const bool CanDepart=Committed&&!G.Blocked()&&!G.Session.ReadOnly&&!G.Cargo.Busy()&&G.Aboard()&&
        (G.External||G.Seated)&&G.Flight.CanTravel&&!G.Flight.Cruise&&!G.Flight.Docking;
    FString Departure=WFView::DepartureHint(G);
    if(G.Cargo.Waiting)Departure=TEXT("请离开货梯和搬运通道。");
    else if(G.Cargo.FinalReturn())Departure=TEXT("搬运车归位后可启航。");
    else if(G.Cargo.Busy())Departure=FString::Printf(TEXT("还要%s %d U。"),G.Cargo.TransferOutbound()?TEXT("卸"):TEXT("装"),G.Cargo.PendingUnits());
    if(!Committed&&Departure.IsEmpty())Departure=TEXT("请先确认目的地。");
    return Make({{"dockedId",G.Flight.State.Dock},{"committedDestinationId",G.Flight.Destination},
        {"previewDestinationId",Selected},{"nodes",Nodes},{"preview",Preview},
        {"canConfirm",CanConfirm},{"confirmReason",Reason},{"feedback",Feedback},
        {"canDepart",CanDepart},{"departureReason",Departure},{"taskLinks",Tasks(G)}});
}
bool FWayfarerNavigationMap::Confirm(FWayfarerGameplay& G)
{
    if(!B(Read(G),"canConfirm"))return false;
    if(!G.ChooseDestination(Selected)){Feedback=G.Message;return false;}
    Synchronize(G);return true;
}
