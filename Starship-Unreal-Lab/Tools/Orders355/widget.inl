// Compiled only in the disposable native test host. No production UI changes.
public:
bool Click355(const FString& Id){
    RefreshStructure();
    auto Button=AuditButtons.FindRef(Id).Pin();
    if(!Button||!Button->IsEnabled())return false;
    Button->SimulateClick();return true;
}
Map Snapshot355(){
    RefreshStructure();List Texts,Buttons;
    TFunction<void(TSharedRef<SWidget>)> Visit=[&](TSharedRef<SWidget> W){
        if(!W->GetVisibility().IsVisible())return;
        if(W->GetTypeAsString()==TEXT("STextBlock"))Texts.Add(V(StaticCastSharedRef<STextBlock>(W)->GetText().ToString()).Data);
        auto Children=W->GetChildren();
        for(int N=0;N<Children->Num();++N)Visit(Children->GetChildAt(N));
    };
    Visit(Root.ToSharedRef());
    for(const auto& Item:AuditButtons){if(auto Button=Item.Value.Pin())Buttons.Add(V(Make({{"id",Item.Key},{"enabled",Button->IsEnabled()}})).Data);}
    auto& G=*Runtime->Game;List Bays;
    for(int Index=0;Index<5;++Index)Bays.Add(V(G.Cargo.BayUnitsOnBoard(Index)).Data);
    return Make({{"selected",OrderPreview},{"away",AwayOrders},{"texts",Texts},{"buttons",Buttons},
        {"pendingUnits",G.Cargo.PendingUnits()},{"bayUnits",Bays},{"busy",G.Cargo.Busy()},
        {"instrument0",WFView::Instrument(G,0)},{"instrument2",WFView::Instrument(G,2)},
        {"navigationDestination",G.Flight.Destination},{"refusal",Refusal}});
}
Map Orders355(const FString& SelectedOrder){
    auto& G=*Runtime->Game;List Checks,States,Offers;bool Passed=true;
    const auto Original=Json(G.Session.Data());
    auto Test=[&](const TCHAR* Name,bool Pass){
        Checks.Add(V(Make({{"name",FString(Name)},{"pass",Pass}})).Data);Passed &= Pass;
        UE_LOG(LogTemp,Display,TEXT("ORDERS355 %s %s"),Name,Pass?TEXT("PASS"):TEXT("FAIL"));return Pass;
    };
    auto Snap=[&](const TCHAR* Name){auto Value=Snapshot355();Set(Value,"name",FString(Name));States.Add(V(Value).Data);return Value;};
    auto Has=[&](Map View,const TCHAR* Wanted){for(auto Value:A(View,"texts"))if(Value->AsString()==Wanted)return true;return false;};
    auto Result=[&](){return Make({{"passed",Passed},{"checks",Checks},{"states",States},{"offers",Offers},
        {"finalState",Clone(G.Session.Data())},{"savePath",Runtime->Save->Path()},
        {"cpuOnly",true},{"gpuVerified",false},{"personalSaveAccessed",false}});};
    const auto D=G.Session.Data();
    if(!Test(TEXT("exact Meadow353 cycle-eight empty-hold fixture"),G.Session.Stage()==TEXT("available")&&
        G.Session.Dock()==TEXT("meadow")&&I(D,"credits")==3961&&I(M(M(D,"economy"),"market"),"cycle")==8&&
        I(WFBusiness::Summary(D),"inventoryCost")==0&&!G.Cargo.Busy()))return Result();
    if(!Test(TEXT("actual F2 ledger-to-orders path"),WorkbenchInput(EKeys::F2)&&Click355(TEXT("ledger"))))return Result();
    Snap(TEXT("ledger"));
    if(!Test(TEXT("profit opens current history"),Click355(TEXT("ledger:profit"))))return Result();
    const auto Hist=Snap(TEXT("ledger-history"));
    if(!Test(TEXT("ledger costs and both sales are explicit"),Has(Hist,TEXT("成本 808 CR"))&&
        Has(Hist,TEXT("损益 -148 CR"))&&Has(Hist,TEXT("损益 -254 CR"))))return Result();
    if(!Test(TEXT("local orders initially select cooperative return"),Click355(TEXT("orders"))&&OrderPreview==TEXT("meadow_return")&&!AwayOrders))return Result();
    Snap(TEXT("orders-default"));
    // Sample the real button tree in display order, then request each live offer.
    for(const TCHAR* Id:{TEXT("meadow_return"),TEXT("relief"),TEXT("bulk"),TEXT("medical"),TEXT("cold_bulk")}){
        if(!Test(Id,Click355(FString(TEXT("order:"))+Id)))return Result();
        auto Offer=G.Session.OrderOffer(Id);
        Set(Offer,"displayGrade",WFSecurity::Grade(M(Offer,"security")));
        Set(Offer,"displayReason",WFSecurity::Reason(M(Offer,"security")));
        Offers.Add(V(Offer).Data);Snap(Id);
    }
    if(!Test(TEXT("browsing keeps campaign and balance unchanged"),Json(G.Session.Data())==Original))return Result();
    if(!Test(TEXT("returning to order page keeps a valid prior selection"),Click355(TEXT("order:relief"))&&
        Click355(TEXT("ledger"))&&Click355(TEXT("orders"))&&OrderPreview==TEXT("relief")))return Result();
    const int Units=SelectedOrder==TEXT("meadow_return")?8:12;
    if(!Test(TEXT("accept selected order using its live button"),Click355(TEXT("order:")+SelectedOrder)&&
        Click355(TEXT("act:accept"))&&G.Session.Stage()==TEXT("loading")&&S(G.Session.Data(),"order_key")==SelectedOrder&&
        G.Session.DeliveryPort()==TEXT("haven")&&I(G.Session.OrderOffer(SelectedOrder),"units")==Units&&I(G.Session.Data(),"credits")==3961))return Result();
    auto Accepted=Snap(TEXT("accepted"));
    if(!Test(TEXT("accepted page has one load action and cannot accept twice"),Has(Accepted,TEXT("本趟委托"))&&
        Has(Accepted,TEXT("已接单"))&&Has(Accepted,TEXT("一键装货"))&&!Click355(TEXT("act:accept"))))return Result();
    const auto AcceptedData=Json(G.Session.Data());FString Saved;
    if(!Test(TEXT("accepted order persisted without changing seed"),FFileHelper::LoadFileToString(Saved,*Runtime->Save->Path())&&
        Json(FWayfarerSaveStore::Decode(Saved))==AcceptedData))return Result();
    WorkbenchInput(EKeys::Enter,true);
    if(!Test(TEXT("held accept cannot also load"),Json(G.Session.Data())==AcceptedData&&!G.Cargo.Busy()))return Result();
    if(!Test(TEXT("one-click load enters existing workbench transfer"),Click355(TEXT("act:load"))&&G.Cargo.Busy()&&Bench==EBench::Work))return Result();
    Snap(TEXT("loading"));
    const auto LoadedData=Json(G.Session.Data());
    WorkbenchInput(EKeys::Enter,true);
    if(!Test(TEXT("loading C only explains the blocked departure"),WorkbenchInput(EKeys::C)&&
        G.Flight.State.Dock==TEXT("meadow")&&!G.Flight.Cruise&&Bench==EBench::Work&&
        Refusal==FString::Printf(TEXT("还要装 %d U。"),Units)&&Json(G.Session.Data())==LoadedData))return Result();
    Snap(TEXT("loading-blocked"));
    if(!Test(TEXT("load cannot enqueue twice"),!Click355(TEXT("act:load"))&&Json(G.Session.Data())==LoadedData))return Result();
    for(int N=0;N<3000&&G.Cargo.Busy();++N)G.TickCargo(.1f,true);
    RefreshStructure();Snap(TEXT("loaded"));
    int Onboard=0;for(int Index=0;Index<5;++Index)Onboard+=G.Cargo.BayUnitsOnBoard(Index);
    if(!Test(TEXT("units loaded once with unchanged balance"),!G.Cargo.Busy()&&Onboard==Units&&
        I(G.Session.Data(),"loaded")==G.Session.BatchCount()&&I(G.Session.Data(),"credits")==3961&&!G.Session.Allowed(TEXT("load"))))return Result();
    if(!Test(TEXT("loaded order persisted"),FFileHelper::LoadFileToString(Saved,*Runtime->Save->Path())&&
        Json(FWayfarerSaveStore::Decode(Saved))==Json(G.Session.Data())))return Result();
    if(!Test(TEXT("C departs once and opens helm"),WorkbenchInput(EKeys::C)&&Bench==EBench::Helm&&
        G.Flight.State.Dock.IsEmpty()&&G.Flight.Cruise&&!G.Flight.SaveFailed))return Result();
    Snap(TEXT("departed"));const auto Departed=Json(G.Session.Data());
    WorkbenchInput(EKeys::C,true);WorkbenchInput(EKeys::Enter,true);
    Test(TEXT("held departure does not submit again"),Json(G.Session.Data())==Departed&&G.Flight.Cruise);
    Test(TEXT("departure persisted"),FFileHelper::LoadFileToString(Saved,*Runtime->Save->Path())&&
        Json(FWayfarerSaveStore::Decode(Saved))==Departed);
    return Result();
}
private:
