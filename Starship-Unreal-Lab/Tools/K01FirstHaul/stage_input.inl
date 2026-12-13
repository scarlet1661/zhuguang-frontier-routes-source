// Harness compiled into the isolated observation twin, never into the playable release.
FString FirstHaulAck;
double HaulNext=0;
TArray<FKey> HaulRelease;
struct FObservedButton { TSharedPtr<SButton> Control; FString Label; FVector2D Midpoint; bool Enabled; };
void ObserveHaul(float FrameDelta) {
    namespace O=FirstHaulObserver;
    if(!O::Active() || !Runtime.IsValid() || !Runtime->Game || !Runtime->Player || !Root)return;
    const double Now=FPlatformTime::Seconds();
    O::Frame(Now,FrameDelta);
    auto& G=*Runtime->Game;
    if(O::ShowFrames){
        const auto& C=G.Cargo;
        const uint32 Flags=(C.Busy()?1U:0U)|(C.CarrierVisible?2U:0U)|(C.Loaded?4U:0U);
        const O::ManifestTick Mark{uint32(O::FrameSeq),C.Homes.Num()>0?int32(C.ReceivedThisBatch(0)):0,
                                   float(C.RoverPosition.X),Flags,Now};
        ENQUEUE_RENDER_COMMAND(StampWorkPanel)([Mark](FRHICommandListImmediate&){FirstHaulObserver::CurrentLabels=Mark;});
    }
    auto* Pawn=Runtime->Player.Get();
    auto* PC=Cast<APlayerController>(Pawn->GetController());
    if(!PC)return;
    auto KeyEvent=[&](FKey K,EInputEvent Event){
        if(auto* VC=Runtime->GetWorld()->GetGameViewport())PC->InputKey(FInputKeyEventArgs(VC->Viewport,
            IPlatformInputDeviceMapper::Get().GetDefaultInputDevice(),K,Event,FPlatformTime::Cycles64()));
    };
    for(const auto& K:HaulRelease)KeyEvent(K,IE_Released);
    HaulRelease.Reset();
    const Map In=O::Input();
    // Only this observer's command channel. Keep sparse command replies until
    // the reader has copied them. The engine, audio and frametime rings run on.
    if(!In && O::I32(80)<uint32(O::PressSeen))return;
    const auto Op=S(In,"op"),Arg=S(In,"value");
    if(!In && Now<HaulNext)return;
    const auto& F=G.Flight;const auto& Cargo=G.Cargo;
    O::AttachAudio();
    const bool Perf=O::I32(76)!=0;
    HaulNext=Now+(Perf?.25:.09);
    TArray<FObservedButton> Buttons;
    const auto Origin=FVector2D(Root->GetCachedGeometry().GetAbsolutePosition());
    const auto Size=FVector2D(Root->GetCachedGeometry().GetAbsoluteSize());
    WFData::List Words;
    if(!Perf || Op==TEXT("click") || Op==TEXT("state")){
        TFunction<void(TSharedRef<SWidget>,int32,bool)> Scan=[&](TSharedRef<SWidget> Item,int32 ButtonIndex,bool Enabled){
            if(!Item->GetVisibility().IsVisible() || Item->GetRenderOpacity()<=.01f)return;
            auto& Geo=Item->GetCachedGeometry();
            const FVector2D Dims=Geo.GetAbsoluteSize(), Corner=FVector2D(Geo.GetAbsolutePosition())-Origin;
            Enabled=Enabled&&Item->IsEnabled();
            const auto Type=Item->GetType();
            if(Type==FName(TEXT("SButton"))){
                auto Mid=Corner+Dims*.5f;
                if(Dims.X<2.||Dims.Y<2.||Mid.X<0||Mid.Y<0||Mid.X>=Size.X||Mid.Y>=Size.Y)return;
                ButtonIndex=Buttons.Add(FObservedButton{StaticCastSharedRef<SButton>(Item),FString(),Mid,Enabled});
            }else if(Type==FName(TEXT("STextBlock"))&&Dims.X>0&&Dims.Y>0){
                FString Label=StaticCastSharedRef<STextBlock>(Item)->GetText().ToString().TrimStartAndEnd();
                if(ButtonIndex>=0)Buttons[ButtonIndex].Label+=Label;
                else if(Op==TEXT("state") && Words.Num()<360 && !Label.IsEmpty() && Corner.Y+Dims.Y>0 && Corner.Y<Size.Y)
                    Words.Add(MakeShared<FJsonValueString>(Label.Left(280)));
            }
            FChildren* Kids=Item->GetChildren();
            if(Kids)for(int J=0;J<Kids->Num();++J)Scan(Kids->GetChildAt(J),ButtonIndex,Enabled);
        };
        Scan(Root.ToSharedRef(),-1,true);
    }
    WFData::List Menu;
    for(int J=0;J<Buttons.Num();++J){
        const auto& Info=Buttons[J];
        Menu.Add(MakeShared<FJsonValueObject>(Make({{"i",J},{"on",Info.Enabled},{"text",Info.Label},{"x",int(Info.Midpoint.X)},{"y",int(Info.Midpoint.Y)}})));
    }
    if(In){
        FirstHaulAck=TEXT("unavailable");
        if(Op==TEXT("state"))FirstHaulAck=Op;
        else if(Op==TEXT("exit")){
            FPlatformMisc::RequestExit(false);FirstHaulAck=Op;
        }else if(Op==TEXT("click")&&!WFEntry::IsCovering()){
            int Index=I(In,"index");
            if(Buttons.IsValidIndex(Index)){
                auto& Info=Buttons[Index];
                if(Info.Enabled&&Info.Label==Arg){
                    const FKeyEvent Accept(EKeys::Enter,FModifierKeysState(),0,false,0,0);
                    auto Target=Info.Control;auto HaulGeometry=Target->GetCachedGeometry();
                    const bool Down=Target->OnKeyDown(HaulGeometry,Accept).IsEventHandled();
                    const bool Up=Target->OnKeyUp(HaulGeometry,Accept).IsEventHandled();
                    if(Down&&Up)FirstHaulAck=Op;
                }
            }
        }else if(Op==TEXT("look")&&!G.Paused&&!G.ReportOpen){
            Pawn->ApplyLookDelta(FMath::Clamp(N(In,"x"),-50.,50.),FMath::Clamp(N(In,"y"),-50.,50.),true);
            FirstHaulAck=Op;
        }else if(Op==TEXT("key")||Op==TEXT("down")||Op==TEXT("up")){
            const FKey K{FName(*Arg)};
            const FKey Allow[]={EKeys::W,EKeys::S,EKeys::A,EKeys::D,EKeys::Up,EKeys::Down,EKeys::Left,EKeys::Right,
                EKeys::C,EKeys::R,EKeys::E,EKeys::X,EKeys::M,EKeys::J,EKeys::V,EKeys::Home,EKeys::Escape,
                EKeys::Tab,EKeys::Enter,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::SpaceBar};
            for(const auto& Allowed:Allow)if(Allowed==K){
                if(Op==TEXT("up"))KeyEvent(K,IE_Released);
                else if(!OnPreviewKeyDown(GetCachedGeometry(),FKeyEvent(K,FModifierKeysState(),0,false,0,0)).IsEventHandled()){
                    KeyEvent(K,IE_Pressed);
                    if(Op==TEXT("key"))HaulRelease.Add(K);
                }
                FirstHaulAck=Op;break;
            }
        }
        O::Publish(68,O::PressSeen);
    }
    auto Vector3=[](auto X){return WFData::Array({double(X.X),double(X.Y),double(X.Z)});};
    const auto Look=PC->GetControlRotation();
    const auto St=G.Session.Data();
    const auto LegNow=G.TransitPresentation();
    WFData::List Units,Next,Stock,Supports;
    for(int32 Slot=0;Slot<Cargo.Homes.Num();++Slot){
        Units.Add(MakeShared<FJsonValueNumber>(Cargo.BayUnitsOnBoard(Slot)));
        Next.Add(MakeShared<FJsonValueNumber>(Cargo.PendingOutboundAt(Slot)));
        Stock.Add(MakeShared<FJsonValueNumber>(Cargo.ReceivedThisBatch(Slot)));
        if(Cargo.BayUnitsOnBoard(Slot)>0 && Cargo.Visible.IsValidIndex(Slot)){
            for(const auto& Item:Cargo.Visible[Slot].Cases){
                const auto& P=Item.Position;
                Supports.Add(MakeShared<FJsonValueArray>(WFData::Array({double(Slot),double(Item.Units),double(P.Z),double(P.X),double(P.Y)})));
            }
        }
    }
    Map Packet=Make({
        {"time",Now},{"id",O::PressSeen},{"ack",FirstHaulAck},{"frame",O::FrameSeq},{"words",Words},{"menu",Menu},
        {"monitor",ImageReady},{"feedAt",LastBayImage},{"receivingFeed",ReceivingFeed},{"cover",WFEntry::IsCovering()},{"title",TitleSurface.IsValid()},{"paused",G.Paused},{"started",G.Started},
        {"screen",G.Panel},{"service",G.StationService},{"sit",G.Seated},{"outside",G.External},
        {"rackAngle",Cargo.ReceiveYaw},{"tool",Vector3(Cargo.ToolTarget)},{"fork",Cargo.Retract},
        {"payload",Vector3(Cargo.CarrierPosition)},{"at",Vector3(Pawn->GetActorLocation())},{"yaw",Look.Yaw},{"pitch",Look.Pitch},{"aim",Runtime->InteractionTarget()},
        {"message",G.Message},{"stage",G.Session.Stage()},{"job",G.Session.ContractId()},{"dock",G.Session.Dock()},
        {"flightPort",F.State.Dock},{"to",F.Destination},{"move",F.Cruise},{"docking",F.Docking},{"leg",F.Leg},
        {"xyz",Vector3(F.State.Position)},{"speed",double(F.Speed)},{"heading",UI.Heading},{"roll",double(F.State.Roll)},{"nav",F.Notice},{"navFail",F.SaveFailed},
        {"save",G.SaveStatusCode},{"pending",Cargo.PendingUnits()},{"returning",Cargo.FinalReturn()},
        {"busy",Cargo.Busy()},{"sending",Cargo.TransferOutbound()},{"phase",int(Cargo.UnloadPhase())},
        {"waiting",Cargo.Waiting},{"transfers",Cargo.RemainingTransfers()},{"slot",Units},{"cases",Supports},{"moving",Next},{"stock",Stock},
        {"mode",UI.ModeId},{"modeName",UI.Mode},{"range",UI.Distance},{"status",F.Status()},
        {"qPhase",LegNow.Phase},{"qClock",LegNow.PhaseSeconds},{"qDuration",LegNow.PhaseDurationSeconds},
        {"qEdge",int32(LegNow.Sequence)},{"qEvent",int32(LegNow.Cue)},{"qMotion",LegNow.Animate},
        {"held",LegNow.Suspended},{"listener",LegNow.View},
        {"thrust",double(F.MainDriveOrder)},{"board",Cargo.BoardingOpen},{"freight",Cargo.CarrierVisible},
        {"opener",double(Cargo.EntryOpening)},{"gear",double(Cargo.GateHeight)},{"retract",double(Cargo.Retract)},
        {"cartVisible",Cargo.RoverVisible},{"carrying",Cargo.Loaded},{"truckUnits",Cargo.Carrier.Units},
        {"cart",Vector3(Cargo.RoverPosition)},{"lift",double(Cargo.LiftHeight)},{"credits",I(St,"credits")},
        {"serial",I(St,"serial")},{"cargo",Cargo.Status()},{"travel",double(Cargo.Travel)}
    });
    WFData::List Fired;
    for(int b=0;b<13;b++)Fired.Add(MakeShared<FJsonValueNumber>(O::Events[b]));
    Packet->SetArrayField(TEXT("sound"),Fired);
    if(Op==TEXT("state"))Packet->SetObjectField(TEXT("data"),St);
    if(Op==TEXT("state")&&Arg==TEXT("market")){
        // Only clones. No write access to live contract, inventory, market or flight.
        const auto Scratch=WFData::Clone(St);
        const auto E=M(Scratch,"economy");
        const auto At=S(M(E,"market"),"last_port");
        const bool Tick=WFEconomy::AdvanceMarket(E,At);
        auto Proof=Make({{"sameDock",Tick},{"afterSame",WFRegion::Customer(E)},{"blocked",WFRegion::ReturnReason(Scratch)}});
        for(int j=0;j<7;j++){
            const FString Where=S(M(E,"market"),"last_port")==TEXT("haven")?TEXT("meadow"):TEXT("haven");
            WFEconomy::AdvanceMarket(E,Where);
            Proof->SetObjectField(FString::FromInt(j+1),WFRegion::Customer(E));
        }
        WFData::Set(M(Scratch,"flight"),"dock",FString(TEXT("meadow")));
        WFData::Set(M(M(E,"stocks"),"meadow"),"food",7);
        Proof->SetStringField(TEXT("oneShort"),WFRegion::ReturnReason(Scratch));
        Proof->SetObjectField(TEXT("missing"),WFRegion::Customer(E));
        Packet->SetObjectField(TEXT("fixedMarket"),Proof);
    }
    if(Runtime->Stations && (!Perf || Op==TEXT("state"))){
        const auto& Scene=Runtime->Stations->FlightSpace();
        FVector Viewpoint; FRotator Facing;PC->GetPlayerViewPoint(Viewpoint,Facing);
        auto Eye=Make({{"f",Vector3(Facing.Vector())},{"eye",Vector3(Viewpoint)},{"valid",Scene.Valid},
                       {"local",Scene.LocalContext},{"lanes",Scene.LaneLights.Num()},
                       {"metres",Vector3(Scene.ShipSystemMetres)},{"speed",Scene.MotionSpeedMps}});
        for(auto& B:Scene.Bodies)Eye->SetArrayField(B.Id,Vector3(B.CenterFromShipCm));
        if(!Scene.References.IsEmpty())Eye->SetArrayField(TEXT("firstBuoy"),Vector3(Scene.References[0].FromShipCm));
        const auto GateId=Scene.LocalContext.IsEmpty()?F.State.Dock:Scene.LocalContext;
        Eye->SetNumberField(TEXT("frontGate"),Runtime->Stations->FrontGate(GateId));
        Eye->SetNumberField(TEXT("backGate"),Runtime->Stations->BackGate(GateId));
        if(!GateId.IsEmpty())if(auto* Berth=Runtime->Stations->Resolve(TEXT("world/")+GateId+TEXT("/FreightHangar")))
            Eye->SetArrayField(TEXT("inBay"),Vector3(Berth->GetComponentTransform().InverseTransformPosition(FVector::ZeroVector)));
        if(auto* Area=Runtime->Stations->NearStationsCandidate())Eye->SetObjectField(TEXT("district"),Area->Audit());
        Eye->SetStringField(TEXT("basis"),Scene.FrameId);
        bool inertial=false;
        GConfig->GetBool(TEXT("WayfarerFlightExperience"),TEXT("InertialStars"),inertial,GGameIni);
        Eye->SetBoolField(TEXT("inertialStars"),inertial);
        if(Scene.Valid)if(const auto* S0=WFStellar::Find(Scene.FrameId)){
            const auto Pose=G.NavigationRotation();
            Eye->SetArrayField(TEXT("attitude"),Vector3(Pose.GetAxisX()));
            const auto Sol=WFWorldLayers::Sun(WFWorldReference::StarCenter(S0->System),Scene.ShipSystemMetres,S0->Frame,Pose);
            if(Sol.Valid)Eye->SetArrayField(TEXT("incident"),Vector3(Sol.LightForwardShip));
        }
#ifdef WF_WINDOW_SCATTER
        WFData::List EW;
        if(Runtime->FlightVisuals)for(auto L:Runtime->FlightVisuals->OrbitReturns)if(L)EW.Add(WFData::V(L->IsVisible()?L->Intensity:0.f).Data);
        Eye->SetArrayField(TEXT("windowBlue"),EW);
#endif
        WFData::List Suns;
        for(TActorIterator<ADirectionalLight> It(PC->GetWorld());It;++It){
            auto* L=It->FindComponentByClass<UDirectionalLightComponent>();
            if(!IsValid(L))continue;
            Suns.Add(WFData::V(Make({{"name",It->GetName()},{"axis",Vector3(L->GetForwardVector())},
                {"intensity",double(L->Intensity)},{"shadow",bool(L->CastShadows)},{"cascade",double(L->DynamicShadowDistanceMovableLight)},
                {"dynamic",L->Mobility==EComponentMobility::Movable},{"seen",L->IsVisible()},{"sky",bool(L->bAtmosphereSunLight)}})).Data);
        }
        Eye->SetArrayField(TEXT("suns"),Suns);
        Packet->SetObjectField(TEXT("scene"),Eye);
        if(Op==TEXT("state") && Arg==TEXT("hangar")){
            TSharedPtr<FJsonObject> Bindings;
            if(FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Runtime->Stations->BindingData),Bindings))
                Packet->SetArrayField(TEXT("hangars"),Bindings->GetArrayField(TEXT("hangars")));
            Packet->SetBoolField(TEXT("actorTick"),Runtime->Stations->IsActorTickEnabled());
            if(auto Room=Runtime->Stations->Resolve(TEXT("world/")+F.State.Dock+TEXT("/FreightHangar"))){
                WFData::List Items;
                TArray<USceneComponent*> Parts;Room->GetChildrenComponents(true,Parts);
                const auto RoomTx=Room->GetComponentTransform();
                Packet->SetArrayField(TEXT("room"),Vector3(RoomTx.GetLocation()));
                for(auto Child:Parts)if(auto Prim=Cast<UPrimitiveComponent>(Child)){
                    const auto Bounds=Prim->CalcBounds(Child->GetComponentTransform().GetRelativeTransform(RoomTx));
                    auto M0=Prim->GetNumMaterials()>0?Prim->GetMaterial(0):nullptr;
                    FString Id;
                    if(auto Owner=Prim->GetOwner())for(auto MarkerId:Owner->Tags)if(MarkerId.ToString().Contains(TEXT("wpart_")))Id=MarkerId.ToString();
                    Items.Add(MakeShared<FJsonValueObject>(Make({{"id",Id},{"parent",GetNameSafe(Child->GetAttachParent())},
                        {"mid",Vector3(Bounds.Origin)},{"half",Vector3(Bounds.BoxExtent)},{"show",Prim->IsVisible()},
                        {"mat",GetNameSafe(M0)},{"contact",Prim->GetCollisionEnabled()!=ECollisionEnabled::NoCollision}})));
                }
                Packet->SetArrayField(TEXT("parts"),Items);
                WFData::List Beyond;
                auto BaseNode=Room->GetAttachParent();
                TArray<USceneComponent*> Nearby;
                if(BaseNode)BaseNode->GetChildrenComponents(true,Nearby);
                for(auto Child:Nearby){
                    if(Child==Room||Child->IsAttachedTo(Room))continue;
                    auto Prim=Cast<UPrimitiveComponent>(Child);
                    if(!Prim||!Prim->IsVisible())continue;
                    const auto Bounds=Prim->CalcBounds(Child->GetComponentTransform().GetRelativeTransform(RoomTx));
                    if(Bounds.Origin.Size()>32000. || Bounds.BoxExtent.GetMax()<150.)continue;
                    if(Beyond.Num()>240)break;
                    FString Id;
                    if(auto Owner=Prim->GetOwner())for(auto MarkerId:Owner->Tags)if(MarkerId.ToString().Contains(TEXT("wpart_")))Id=MarkerId.ToString();
                    Beyond.Add(MakeShared<FJsonValueObject>(Make({{"id",Id},{"parent",GetNameSafe(Child->GetAttachParent())},
                        {"mid",Vector3(Bounds.Origin)},{"half",Vector3(Bounds.BoxExtent)},{"show",Prim->IsVisible()},
                        {"contact",Prim->GetCollisionEnabled()!=ECollisionEnabled::NoCollision}})));
                }
                Packet->SetArrayField(TEXT("nearby"),Beyond);
            }
        }
    }
    O::State(Packet);
}
