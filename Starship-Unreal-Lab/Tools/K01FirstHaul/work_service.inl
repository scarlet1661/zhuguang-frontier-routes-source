// Normal ship service board. Quotes remain previews until AcceptFromOrders succeeds.
bool HasPortBoard() const {
    const auto& G=*Runtime->Game;
    return UI.Docked && G.RemoteServices() && !G.Cargo.Busy() && !G.Session.ReadOnly &&
        G.Session.Stage()==TEXT("available") && G.Session.Dock()!=TEXT("industrial_exchange");
}
void ShowLocalOffers(){
    if(!HasPortBoard())return;
    AwayOrders=false;
    Switch298(EBench::Dock);
    DockPage(TEXT("orders"));
}
// Returning cargo is listed before the greenhouse can supply it. Keep the
// row inspectable, with its actual status in the space used by an offer.
FString PortOfferAmount(const Map& Economy,const Map& Offer,bool Away)const{
    if(Away)return S(Offer,"pickupLabel");
    if(S(Offer,"id")==TEXT("meadow_return") && !B(Offer,"acceptable")){
        const auto Site=WFRegion::Customer(Economy);
        const FString Status=S(Site,"chain");
        if(Status==TEXT("supply"))return TEXT("待送泵件");
        if(Status==TEXT("repair"))return TEXT("装泵中");
        if(Status==TEXT("completed"))return TEXT("已送达");
        if(Status==TEXT("return_active"))return TEXT("已预留");
        if(Status==TEXT("return_available")&&I(Site,"foodStock")<I(Offer,"units"))return TEXT("库存不足");
    }
    return FString::Printf(TEXT("%d U     %d"),I(Offer,"units"),I(M(Offer,"invoice"),"net"));
}
// Only put regional copy on a matching offer. The short status under the
// list belongs to the station, never to the next contract selected by default.
bool PortStory(TSharedRef<SVerticalBox> Box,const FString& Selected,bool AtLift=false){
    const auto& G=*Runtime->Game;
    const auto D=G.Session.Data(),E=M(D,"economy");
    const bool AtBoard=Selected.IsEmpty(),Pump=Selected==TEXT("greenhouse"),Harvest=Selected==TEXT("meadow_return");
    FString Caption;
    if(Selected==TEXT("relief")&&!AtLift){
        Caption=TEXT("净水、营养食品和常温医疗包。");
        if(S(G.Session.OrderOffer(Selected),"destination")==TEXT("relay"))
            Caption=TEXT("给远望站中继阵列的值班人员送净水、营养食品和常温医疗包。");
    }
    if((Pump||Harvest||AtBoard)&&Has(E,"frontier")){
        const auto Site=WFRegion::Customer(E);
        const auto Phase=S(Site,"phase"),Chain=S(Site,"chain");
        const bool Here=G.Session.Dock()==TEXT("meadow");
        if(AtBoard&&(!Here||Phase==TEXT("shortage")))return false;
        if(Phase==TEXT("shortage")&&I(Site,"remaining")>0){
            if(!B(Site,"bookedSupply")||(Pump&&S(D,"order_key")==Selected))
                Caption=FString::Printf(TEXT("麦穗农业合作社的三号温室还缺 %d U 泵件。"),I(Site,"remaining"));
            else Caption=TEXT("泵件已有人承运，合作社还在等货。");
        }else if(Phase==TEXT("restoring")){
            if(G.Cargo.Busy()&&G.Cargo.TransferOutbound()&&Pump&&AtLift){
                Box->AddSlot().AutoHeight().Padding(0,11,0,8)[Dynamic([this](){
                    const auto& Car=Runtime->Game->Cargo;
                    if(!Car.PendingUnits())return FString(TEXT("泵件已入库，温室正在装泵。"));
                    if(Car.Waiting||!OnTruck(Car))return FString(TEXT("合作社已签收，泵件待入库。"));
                    return FString(TEXT("合作社已签收，搬运车正把泵件送进库房。"));
                },20)];
                return true;
            }
            if(!AtBoard||I(Site,"playerUnits")>0)Caption=TEXT("三号温室正在装泵。到了下一座港口，就能查到首批收成的消息。");
        }else if(Phase==TEXT("recovered")&&Chain==TEXT("return_available")){
            if(const auto* Job=WFCatalog::FindContract(TEXT("meadow_return"))){
                const int Have=I(Site,"foodStock"),Need=Job->Units();
                if(Have<Need)Caption=FString::Printf(TEXT("温室已复产。回运需 %d U 食品，库存 %d U，等下次补货。"),Need,Have);
                else Caption=FString::Printf(TEXT("三号温室已复产。合作社有 %d U 首批收成要送回启明港。"),Need);
            }
        }else if(Harvest&&Chain==TEXT("return_active"))Caption=TEXT("合作社已从食品库存中留出这批货。");
        else if(Harvest&&Chain==TEXT("completed")&&(!AtLift||!G.Cargo.PendingUnits()))Caption=TEXT("首批收成已送达启明港。");
    }
    if(Caption.IsEmpty())return false;
    auto Copy=Label(Caption,20);Copy->SetAutoWrapText(true);
    Box->AddSlot().AutoHeight().Padding(0,11,0,8)[Copy];
    return true;
}
static int OnTruck(const FWayfarerCargo& C){
    if(!C.Busy()||!C.HasCarrier()||!C.CarrierVisible)return 0;
    if(C.TransferOutbound() && C.UnloadPhase()!=FWayfarerCargo::EUnloadPhase::LoadedTrip)return 0;
    return C.Carrier.Units;
}
static FString TruckStatus(const FWayfarerCargo& C){
    if(C.Waiting)return TEXT("搬运通道受阻");
    if(C.FinalReturn())return TEXT("搬运车归位中");
    if(!C.Busy())return TEXT("已归位");
    using Trip=FWayfarerCargo::EUnloadPhase;
    switch(C.UnloadPhase()){
        case Trip::Fetch:return TEXT("空车取货");
        case Trip::Grip:return TEXT("正在固定货物");
        case Trip::LoadedTrip:
            if(FMath::Abs(C.ReceiveYaw)>87.f && C.RoverPosition.X>21.f)return TEXT("放入库位");
            return C.RoverPosition.X<5.f?TEXT("运出货舱"):C.RoverPosition.X<6.6f&&C.LiftHeight> -1.62f?TEXT("货梯下降中"):TEXT("转运到仓库");
        case Trip::Return:return TEXT("空车返回");
        default:break;
    }
    if(!C.HasCarrier())return TEXT("返回取货");
    if(!C.CarrierVisible)return C.LoadingHere() ? TEXT("在库房取货") : TEXT("等待装车");
    if(C.RoverPosition.X>6.5f)return TEXT("从仓库接货");
    if(C.RoverPosition.X>5.f && C.LiftHeight<-.04f)return TEXT("货梯上升中");
    return TEXT("载货入舱");
}
static FString TransferLine(const FWayfarerCargo& C){
    if(C.Waiting)return TEXT("请让出货梯和搬运通道");
    const int Truck=OnTruck(C),Left=FMath::Max(0,C.PendingUnits()-Truck);
    if(C.TransferOutbound()){
        if(!C.PendingUnits())return FString::Printf(TEXT("已入库 %d U"),C.ReceivedThisBatch());
        return FString::Printf(TEXT("待取 %d U    车上 %d U    入库 %d U"),Left,Truck,C.ReceivedThisBatch());
    }
    if(!C.Busy())return FString();
    if(!C.PendingUnits())return TEXT("已装妥");
    return FString::Printf(TEXT("待取 %d U    车上 %d U"),Left,Truck);
}
