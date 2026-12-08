// Compiled only in the disposable native test host. No production UI changes.
public:
bool DoubleClickSafe356(const FString& Id){
    RefreshStructure();auto Button=AuditButtons.FindRef(Id).Pin();if(!Button)return false;
    const auto Geometry=FGeometry::MakeRoot(FVector2D(200,60),FSlateLayoutTransform());
    const FPointerEvent Event(0,FVector2D(20,20),FVector2D(20,20),TSet<FKey>{EKeys::LeftMouseButton},EKeys::LeftMouseButton,0,FModifierKeysState());
    // Negative control: UE's unguarded SButton treats the second click as a
    // fresh press and requests capture, even when this is a replacement widget.
    auto Control=SNew(SButton);
    auto OldReply=Control->OnMouseButtonDoubleClick(Geometry,Event);
    const bool Reproduced=Control->IsPressed()&&OldReply.GetMouseCaptor().IsValid();
    Control->OnMouseButtonUp(Geometry,Event);
    const auto Before=Json(Runtime->Game->Session.Data());
    auto Reply=Button->OnMouseButtonDoubleClick(Geometry,Event);
    const bool Blocked=Reply.IsEventHandled()&&!Button->IsPressed()&&!Reply.GetMouseCaptor().IsValid();
    Button->OnMouseButtonUp(Geometry,Event);
    // A subsequent ordinary press must still arm the control. These are direct
    // Slate events with a NullApplication, never OS mouse input.
    auto Single=Button->OnMouseButtonDown(Geometry,Event);
    const bool SingleAllowed=Button->IsPressed()&&Single.GetMouseCaptor().IsValid();
    Button->OnMouseButtonUp(Geometry,Event);
    return Reproduced&&Blocked&&SingleAllowed&&!Button->IsPressed()&&Before==Json(Runtime->Game->Session.Data());
}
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
        {"navigationDestination",G.Flight.Destination},{"refusal",Refusal},{"dockSection",DockSection}});
}
Map Delivery360CPU(){
    auto& G=*Runtime->Game;List Checks,States;bool Passed=true;float FlightSeconds=0,UnloadSeconds=0;
    auto Test=[&](const TCHAR* Name,bool Pass){
        Checks.Add(V(Make({{"name",FString(Name)},{"pass",Pass}})).Data);Passed &= Pass;
        UE_LOG(LogTemp,Display,TEXT("DELIVERY360 %s %s"),Name,Pass?TEXT("PASS"):TEXT("FAIL"));return Pass;
    };
    auto Snap=[&](const TCHAR* Name){
        auto Value=Snapshot355();Set(Value,"name",FString(Name));
        Set(Value,"credits",I(G.Session.Data(),"credits"));Set(Value,"stage",G.Session.Stage());
        Set(Value,"cycle",I(M(M(G.Session.Data(),"economy"),"market"),"cycle"));
        Set(Value,"received",G.Cargo.ReceivedThisBatch());Set(Value,"finalReturn",G.Cargo.FinalReturn());
        Set(Value,"shipBoardingReady",Runtime->Ship->BoardingReady());Set(Value,"shipStowed",Runtime->Ship->Stowed());
        Set(Value,"unloadSeconds",UnloadSeconds);States.Add(V(Value).Data);return Value;
    };
    auto Contracts=[&](){int Count=0;for(auto Entry:A(M(G.Session.Data(),"economy"),"ledger")){
        auto Row=Entry->AsObject();if(S(Row,"kind")==TEXT("contract")&&S(Row,"id")==TEXT("BR-004"))++Count;
    }return Count;};
    auto Saved=[&](){FString Bytes;return FFileHelper::LoadFileToString(Bytes,*Runtime->Save->Path())&&
        Json(FWayfarerSaveStore::Decode(Bytes))==Json(G.Session.Data());};
    auto Result=[&](){return Make({{"passed",Passed},{"checks",Checks},{"states",States},
        {"flightSimulatedSeconds",FlightSeconds},{"unloadSimulatedSeconds",UnloadSeconds},
        {"finalState",Clone(G.Session.Data())},{"savePath",Runtime->Save->Path()},
        {"cpuOnly",true},{"gpuVerified",false},{"personalSaveAccessed",false}});};
    if(!Test(TEXT("continue exact persisted BR-004 departure"),G.Session.ContractId()==TEXT("BR-004")&&
        G.Session.Stage()==TEXT("rendezvous")&&S(G.Session.Data(),"order_key")==TEXT("relief")&&
        G.Session.Dock()==TEXT("relay")&&I(G.Session.Data(),"credits")==4943&&!G.Cargo.Busy()))return Result();
    WorkbenchInput(EKeys::F1);Snap(TEXT("resumed-departure"));
    // Resume navigation through the existing command if the saved local departure has no transient cruise flag.
    if(!G.Flight.Cruise)WorkbenchInput(EKeys::C);
    for(int Frame=0;Frame<30000&&G.Session.Dock()!=TEXT("haven")&&!G.Flight.SaveFailed;++Frame){
        Runtime->Simulate(.05f,FVector3f::ZeroVector,0);FlightSeconds+=.05f;
    }
    Snap(TEXT("arrived"));
    if(!Test(TEXT("actual runtime and mechanisms arrive at haven once"),G.Session.Dock()==TEXT("haven")&&
        I(G.Session.Data(),"credits")==4943&&I(M(M(G.Session.Data(),"economy"),"market"),"cycle")==11&&Saved()))return Result();
    const auto Before=Json(G.Session.Data());FString DiskBefore;
    FFileHelper::LoadFileToString(DiskBefore,*Runtime->Save->Path());
    {
        TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Runtime->Save->Path()+TEXT(".lock")),false,false));
        if(!Test(TEXT("locked independent store rejects real delivery write"),Lock&&Click355(TEXT("helm:deliver"))&&
            G.SaveStatusCode==TEXT("failed")&&ShowDeliveryRetry()))return Result();
    }
    FString DiskAfter;FFileHelper::LoadFileToString(DiskAfter,*Runtime->Save->Path());
    Snap(TEXT("delivery-save-failed"));
    if(!Test(TEXT("failed delivery preserves money goods paid ledger and disk"),Json(G.Session.Data())==Before&&
        DiskBefore==DiskAfter&&!G.Cargo.Busy()&&Contracts()==0))return Result();
    if(!Test(TEXT("retry saves settlement once then enqueues physical unload"),Click355(TEXT("helm:deliver"))&&
        G.Session.Stage()==TEXT("settled")&&I(G.Session.Data(),"credits")==6073&&Contracts()==1&&
        G.Cargo.Busy()&&G.Cargo.TransferOutbound()&&G.Cargo.PendingUnits()==12&&Saved()))return Result();
    Snap(TEXT("unload-start"));const auto Settled=Json(G.Session.Data());
    if(!Test(TEXT("double-click replacement does not trigger blocked departure"),DoubleClickSafe356(TEXT("travel"))&&Refusal.IsEmpty()))return Result();
    WorkbenchInput(EKeys::Enter,true);
    if(!Test(TEXT("repeated submit cannot settle twice"),!Click355(TEXT("helm:deliver"))&&
        Json(G.Session.Data())==Settled&&Contracts()==1))return Result();
    WorkbenchInput(EKeys::C);Snap(TEXT("unload-departure-blocked"));
    if(!Test(TEXT("departure blocked while goods remain"),G.Session.Dock()==TEXT("haven")&&
        Refusal==TEXT("还要卸 12 U。")&&Json(G.Session.Data())==Settled))return Result();
    bool SawGripped=false,SawReturned=false,SawFirstReceived=false;int Phase=-1;
    for(int Frame=0;Frame<4000&&G.Cargo.Busy();++Frame){
        Runtime->Simulate(.05f,FVector3f::ZeroVector,0);UnloadSeconds+=.05f;
        const int Now=int(G.Cargo.UnloadPhase());
        if(Now!=Phase){Phase=Now;Snap(*FString::Printf(TEXT("unload-phase-%d"),Now));}
        if(!SawGripped&&G.Cargo.BayUnitsOnBoard(0)==0&&G.Cargo.PendingUnits()==12){
            SawGripped=true;Snap(TEXT("left-bay-before-warehouse"));
            if(!Test(TEXT("first load left bay but is not received yet"),G.Cargo.BayUnitsOnBoard(1)==4&&G.Cargo.ReceivedThisBatch()==0))return Result();
        }
        if(!SawFirstReceived&&G.Cargo.ReceivedThisBatch()==8){
            SawFirstReceived=true;Snap(TEXT("first-eight-received-four-pending"));
            if(!Test(TEXT("first warehouse receipt removes only eight pending units"),G.Cargo.PendingUnits()==4&&G.Cargo.Busy()))return Result();
        }
        if(G.Cargo.FinalReturn()&&!SawReturned){
            SawReturned=true;WorkbenchInput(EKeys::C);Snap(TEXT("warehouse-received-returning"));
            if(!Test(TEXT("received cargo still waits for rover return before departure"),G.Cargo.PendingUnits()==0&&
                G.Cargo.ReceivedThisBatch()==12&&G.Session.Dock()==TEXT("haven")&&!DockReady()&&
                Refusal==TEXT("搬运车归位后可启航。")))return Result();
        }
    }
    Snap(TEXT("unload-complete"));
    const auto CompleteIcon=Theme->GameplayIcon(TEXT("status.completed"));
    if(!Test(TEXT("completed bay uses existing image instead of missing font glyph"),CompleteIcon&&CompleteIcon->GetResourceObject()))return Result();
    if(!Test(TEXT("real boarding mechanisms permit full unload and final return"),SawGripped&&SawReturned&&SawFirstReceived&&
        !G.Cargo.Busy()&&G.Cargo.PendingUnits()==0&&G.Cargo.ReceivedThisBatch()==12&&
        G.Cargo.BayUnitsOnBoard(0)==0&&G.Cargo.BayUnitsOnBoard(1)==0&&Runtime->Ship->BoardingReady()&&DockReady()&&Contracts()==1&&Saved()))return Result();
    if(!Test(TEXT("F2 initially selects yard for this damaged ship"),WorkbenchInput(EKeys::F2)&&DockSection==TEXT("yard")))return Result();
    Snap(TEXT("f2-default-yard"));
    if(!Test(TEXT("F2 ledger reports settled BR-004"),Click355(TEXT("ledger"))))return Result();
    Snap(TEXT("ledger"));Click355(TEXT("ledger:profit"));Snap(TEXT("ledger-history"));
    const auto Final=Json(G.Session.Data());
    auto Reload=FWayfarerSaveStore::Fixture(FPaths::GetPath(Runtime->Save->Path()));
    auto Restored=Reload->Load();FWayfarerCargo FreshCargo;
    FWayfarerGameplay Fresh(Clone(Restored),FreshCargo,[&](const Map& Value){return Reload->Persist(Value);});
    Fresh.Resume();
    Test(TEXT("fresh store and session restore settlement without payment replay"),Json(Restored)==Final&&
        Fresh.Session.Stage()==TEXT("settled")&&Fresh.Session.Dock()==TEXT("haven")&&
        I(Fresh.Session.Data(),"credits")==6073&&!Fresh.Session.Allowed(TEXT("deliver"))&&!FreshCargo.Busy()&&FreshCargo.BayUnitsOnBoard(0)==0&&FreshCargo.BayUnitsOnBoard(1)==0);
    return Result();
}
private:
