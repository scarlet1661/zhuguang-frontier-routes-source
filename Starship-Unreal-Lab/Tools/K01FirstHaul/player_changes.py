"""Compile isolated changes over the hash-checked effective source, never mutate launch or audit sources."""
def section(s,left,right,value):
    a=s.index(left)
    b=s.index(right,a+len(left))
    return s[:a]+value+'\n'+s[b:]
def service(read,write,unit,patch):
    hud='WayfarerClientHUD.cpp'
    write(hud,patch(read(hud),'#include "WayfarerHoldPlan298.h"','#include "WayfarerRegion.h"\n#include "WayfarerHoldPlan298.h"'))
    filename='WayfarerWorkbench298.inl'
    s=read(filename)
    s=patch(s,'FString DepartureCause()const{',unit('work_service.inl')+'\nFString DepartureCause()const{')
    s=patch(s,'if(C.Busy())return FString::Printf(TEXT("还要%s %d U。"),C.TransferOutbound()?TEXT("卸"):TEXT("装"),C.PendingUnits());','''if(C.Busy()){
        if(C.Waiting)return TEXT("搬运车受阻，请先让出通道。");
        if(C.TransferOutbound())return OnTruck(C)>0 ? TEXT("还有货在车上，等入库归位后启航。") : TEXT("卸货中，搬运车归位后可启航。");
        return TEXT("装货中，搬运车归位后可启航。");
    }''')
    s=patch(s,'if(Ready&&!WasReady)Motion->Start(Cue::Ready);','if(Ready&&!WasReady){Motion->Start(Cue::Ready);Refusal.Empty();}')
    s=patch(s,'if(!Offers.ContainsByPredicate([&](const Map& O){return S(O,"id")==Preview;}))Preview=S(Offers[0],"id");','''const auto Matches=[&](const FString& Id){return Offers.ContainsByPredicate([&](const Map& O){return S(O,"id")==Id;});};
        if(!Matches(Preview)){
            const FString Current=S(D,"order_key");
            Preview=!AwayOrders && Matches(Current)?Current:S(Offers[0],"id");
        }''')
    s=patch(s,'Row298(Detail,TEXT("货量"),FString::Printf(TEXT("%d U"),I(Q,"units")));','''Row298(Detail,TEXT("货量"),FString::Printf(TEXT("%d U"),I(Q,"units")));
    if(!AwayOrders && !B(Q,"settled") && !I(Q,"shortfall") && (B(Q,"active") || B(Q,"acceptable")))
        Row298(Detail,B(Q,"active")?TEXT("预留后余舱"):TEXT("接单后余舱"),FString::Printf(TEXT("%d U"),I(Q,"freeAfter")));''')
    s=patch(s,'AwayOrders?S(Offer,"pickupLabel"):FString::Printf(TEXT("%d U     %d"),I(Offer,"units"),I(M(Offer,"invoice"),"net"))','PortOfferAmount(E,Offer,AwayOrders)')
    # The number face has no Chinese glyphs. A row can switch from status
    # to price after an actual market cycle, even without changing its id.
    s=patch(s,'const bool Selected=Id==Preview;', '''const bool Selected=Id==Preview;
            const FString Amount=PortOfferAmount(E,Offer,AwayOrders);
            const bool NumericAmount=!AwayOrders&&!Amount.IsEmpty()&&FChar::IsDigit(Amount[0]);''')
    s=patch(s,'PortOfferAmount(E,Offer,AwayOrders),WFBenchColor::Text,!AwayOrders)', 'Amount,WFBenchColor::Text,NumericAmount)')
    s=patch(s,'Ready?TEXT("启航   C"):TEXT("待启航   C")','Ready?(OffersAvailable&&UI.Units==0?TEXT("空船启航   C"):TEXT("启航   C")):TEXT("待启航   C")')
    s=patch(s,'if(AwayOrders)return;', '''const bool Context=PortStory(Detail,Preview);
    if(Browsing && !AwayOrders && Preview!=TEXT("meadow_return") && Preview!=TEXT("greenhouse"))
        PortStory(Mid,FString());
    if(AwayOrders){
        const auto* Pickup=WFCatalog::FindContract(Preview);
        if(Pickup&&!Pickup->FixedOrigin.IsEmpty()&&G.Seated&&G.Session.FreeFlight()){
            const FString LabelHere=TEXT("查看航线 · ")+WFEconomy::PortName(Pickup->FixedOrigin);
            BenchAction(TEXT("order:route"),LabelHere,[this,Id=FString(Preview)](){
                if(!Runtime->Game->Seated||!Runtime->Game->Session.FreeFlight())return;
                OpenNavigation580();
                NavigationTaskClick580(Id);
            },!G.Cargo.Busy()&&!G.Session.ReadOnly,true);
        }
        return;
    }''')
    s=patch(s,'if(AwayOrders&&Preview==TEXT("greenhouse"))return;', 'if(AwayOrders&&Preview==TEXT("greenhouse")){PortStory(Detail,Preview);return;}')
    s=patch(s,'if(!B(Q,"acceptable")&&!(Need&&B(Q,"selectable")))Line(Detail,S(Q,"acceptReason"),16);','''if(!B(Q,"acceptable")&&!(Need&&B(Q,"selectable"))){
        const auto Reason=S(Q,"acceptReason");
        const bool Explained=Context && Preview==TEXT("meadow_return") &&
            (Reason.StartsWith(TEXT("温室恢复后开放"))||Reason.StartsWith(TEXT("麦穗站食品库存不足")));
        if(!Explained)Line(Detail,Reason,17);
    }''')
    s=patch(s,'RaisedDock?100:40','RaisedDock?100:UI.Docked&&G.Seated?234:40')
    s=patch(s,'if(UI.Docked&&CanDeliverFromHelm()){','''const bool OffersAvailable=HasPortBoard();
    if(OffersAvailable){
        Plate->AddSlot().AutoWidth().Padding(8,0)[BenchButton(TEXT("helm:offers"),TEXT("本港委托"),[this](){ShowLocalOffers();},true,false,true)];
    }else if(UI.Docked && G.Session.Allowed(TEXT("next")) && G.RemoteServices() && !G.Cargo.Busy()){
        Plate->AddSlot().AutoWidth().Padding(8,0)[BenchButton(TEXT("helm:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();},true,false,true)];
    }
    if(UI.Docked&&CanDeliverFromHelm()){''')
    s=patch(s,'true,false,Ready,UI.Docked&&!Ready','true,false,Ready&&!OffersAvailable,UI.Docked&&!Ready')
    s=patch(s,'Line(Mid,TEXT("货舱"),30);','''Line(Mid,TEXT("货舱"),30);
    if(HasPortBoard())BenchAction(TEXT("work:offers"),TEXT("本港委托"),[this](){ShowLocalOffers();},true,true);''')
    s=section(s,'if(Cargo.UnloadPhase()!=FWayfarerCargo::EUnloadPhase::Idle||Cargo.ReceivedThisBatch()>0){','for(FString Action:{TEXT("load")', '''Right->AddSlot().AutoHeight().Padding(0,7)[Dynamic([this](){return TruckStatus(Runtime->Game->Cargo);},23)];
        if(Cargo.Busy()||Cargo.ReceivedThisBatch()>0)
            Right->AddSlot().AutoHeight().Padding(0,6)[Dynamic([this](){return TransferLine(Runtime->Game->Cargo);},21)];
        const auto OrderState=G.Session.Data();
        const auto LastReceipt=M(OrderState,"receipt");
        if(G.Session.Stage()==TEXT("settled")&&S(LastReceipt,"id")==G.Session.ContractId()){
        Row298(Right,TEXT("运费已入账"),FString::Printf(TEXT("%+d CR"),I(LastReceipt,"net")),WFBenchColor::Good,true);
        Row298(Right,TEXT("余额"),CR298(I(OrderState,"credits")));
        PortStory(Right,S(OrderState,"order_key"),true);
    }else if(G.Session.Stage()==TEXT("rendezvous")&&!Cargo.TransferOutbound()){
        const auto Bound=G.Session.OrderOffer(S(OrderState,"order_key"));
        Row298(Right,S(Bound,"name"),FString::Printf(TEXT("%d U"),I(Bound,"units")));
        Row298(Right,TEXT("收货地"),WFEconomy::PortName(S(Bound,"destination")));
    }
    if(Cargo.Busy()&&G.Seated){
        Right->AddSlot().AutoHeight().Padding(0,15,0,5)[BenchButton(TEXT("work:helm"),TEXT("回驾驶位   F1"),[this](){Switch298(EBench::Helm);})];
    }''')
    # In work, keep the safety interlock adjacent to the control it affects.
    # A key press changes the line's tone, it never covers the hold diagram.
    s=patch(s,'// A blocked control can explain the refusal, but never calls Travel.', '''if(Cargo.Busy()){
            auto Interlock=Dynamic([this](){
                const auto& Handling=Runtime->Game->Cargo;
                return Handling.Busy()?DepartureCause():FString();
            },20);
            Interlock->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
                return FSlateColor(!Refusal.IsEmpty() && FPlatformTime::Seconds()<RefusalUntil?FLinearColor(1,.55,.125):FLinearColor(.75,.839,.859));
            }));
            BenchActions->AddSlot().AutoHeight().Padding(4,12,0,9)[Interlock];
        }''')
    s=patch(s,'return !Refusal.IsEmpty()&&FPlatformTime::Seconds()<RefusalUntil?', '''if(Bench==EBench::Work&&!RepairSection&&UI.Docked&&Runtime.IsValid()&&Runtime->Game&&Runtime->Game->Cargo.Busy()&&!DockRefusal)return EVisibility::Collapsed;
        return !Refusal.IsEmpty()&&FPlatformTime::Seconds()<RefusalUntil?''')
    s=patch(s,'auto Why=Dynamic([this](){return Refusal;},20);','auto Why=Dynamic([this](){return Refusal;},20);Why->SetAutoWrapText(false);')
    s=patch(s,'Tabs->AddSlot().AutoWidth().VAlign(VAlign_Center)[Badge];','Tabs->AddSlot().AutoWidth().Padding(12,0,0,0).VAlign(VAlign_Center)[Badge];')
    s=patch(s,'DetailColumn->AddSlot().AutoHeight()[BenchActions.ToSharedRef()];','''if(CanRetryDockOrder() && G.SaveStatusCode==TEXT("failed"))
        DetailColumn->AddSlot().AutoHeight().Padding(0,5)[Label(TEXT("保存失败，本次操作未生效。"),20)];
    DetailColumn->AddSlot().AutoHeight()[BenchActions.ToSharedRef()];''')
    s=patch(s,'+S(Offer,"name"),\n','''+S(Offer,"name")+
            (Id==TEXT("meadow_return")&&I(WFRegion::Customer(M(D,"economy")),"playerUnits")>0?TEXT("  ·  后续"):TEXT("")),\n''')
    write(filename,s)
    file='WayfarerHoldPlan298.h'
    s=patch(read(file),'Text(8,1,TEXT("HOLD PLAN"),14,Dim);Line(2,40,22,20,Rule);Line(22,20,613,20,Rule);',
        'Text(22,0,TEXT("货位分布"),18,Ink);Line(2,40,22,20,Rule);Line(110,20,613,20,Rule);')
    s=patch(s,'Text(683,210,Cargo.Busy()?TEXT("归位点"):TEXT("已归位"),16,Cargo.Busy()?Dim:Ink);',
        '''Text(658,182,Cargo.Busy()?TEXT("归位点"):TEXT("已归位"),19,Cargo.Busy()?Dim:Ink);
        Line(765,237,765,271,Dim,3);
        Line(756,270,765,270,Dim,3);''')
    s=patch(s,'Line(X0-8,255,X0+8,255,C,9);Line(X0-7,263,X0-4,263,C,3);Line(X0+4,263,X0+7,263,C,3);',
        '''Line(X0-10,251,X0+10,251,C,12);Line(X0-9,261,X0-4,261,C,5);Line(X0+4,261,X0+9,261,C,5);''')
    s=patch(s,'Y0=244-14*(1-Alpha)','Y0=233-14*(1-Alpha)')
    s=patch(s,'Line(X0-6,Y0,X0+6,Y0,Crate,7);','Line(X0-10,Y0,X0+10,Y0,Crate,16);')
    write(file,s)
    file='WayfarerInterface225.cpp'
    s=read(file)
    s=patch(s,'if(G.ExitSaveFailed)R.AlertId=', '''if(R.NextId==TEXT("wait_cargo")){
        if(G.Cargo.Waiting)R.Next=TEXT("离开货梯和搬运通道，车会继续走");
        else if(G.Cargo.FinalReturn())R.Next=TEXT("等搬运车归位");
        else if(G.Cargo.TransferOutbound())R.Next=FString::Printf(TEXT("已入库 %d U · 还剩 %d U"),G.Cargo.ReceivedThisBatch(),G.Cargo.PendingUnits());
        else R.Next=FString::Printf(TEXT("已就位 %d U · 还剩 %d U"),R.Units,G.Cargo.PendingUnits());
    }
    if(G.ExitSaveFailed)R.AlertId=''')
    write(file,s)
    file='WayfarerInterfaceCopy225.inl'
    write(file,patch(read(file),'TEXT("已抵达 · 自动对位")','TEXT("进入泊位 · 自动对位")'))
    # Localization and history are separate. The receipt cue is the only credit notification.
    file='WayfarerGameplay.cpp'
    write(file,patch(read(file),'CargoCompletionMessage=Result.Message;','CargoCompletionMessage=Action==TEXT("deliver")?TEXT("交付完成 · 搬运车已归位"):Result.Message;'))
def foley(read,write,unit,patch):
    target='WayfarerGameRuntime.cpp'
    s=read(target)
    anchor='AWayfarerGameRuntime::AWayfarerGameRuntime()'
    s=patch(s,anchor,unit('hull_foley.inl')+'\n'+anchor)
    s=patch(s,'Simulate(Delta,Manual,Input.Y,Input.X,RollKey);','Simulate(Delta,Manual,Input.Y,Input.X,RollKey);WFInteriorSound::Tick(*this,Delta);')
    s=patch(s,'{WFLane::Close(*this);ClearKitLocker();','{WFInteriorSound::ReleaseListener(*this);WFLane::Close(*this);ClearKitLocker();')
    write(target,s)
def heading(read,write,unit,patch):
    # Version the existing path identity. Older saved maneuvers must still validate
    # against the exact attitude function which originally wrote those maneuvers.
    file='WayfarerFlightPath.cpp'
    s=read(file)
    s=patch(s,'P.Legacy.RapidQuantum?"rapid-quantum-1":"quintic-1"', 'P.RecordRules==3?"rapid-inbound-1":P.Legacy.RapidQuantum?"rapid-quantum-1":"quintic-1"')
    s=patch(s,'!Equal(Get(D,"rules"),V(2).Data))return false;', '!Equal(Get(D,"rules"),V(2).Data)&&!Equal(Get(D,"rules"),V(3).Data))return false;')
    s=patch(s,'P.RecordRules=I(D,"rules");','''P.RecordRules=I(D,"rules");
    if(P.RecordRules==3 && !(Legacy.RapidQuantum && !Legacy.ManualEntry &&
        In(Legacy.Route.Origin,{"haven","relay","meadow"})&&In(Legacy.Route.Destination,{"haven","relay","meadow"})))return false;''')
    write(file,s)
    file='WayfarerSessionStellar.cpp'
    s=read(file)
    s=patch(s,'!WFSmoothFlight::Enable(Plan,Step,20.))return false;', '''!WFSmoothFlight::Enable(Plan,Step,20.))return false;
    if(Plan.RapidQuantum && Plan.Smooth && !Manual &&
       In(Origin,{"haven","relay","meadow"}) && In(Plan.Route.Destination,{"haven","relay","meadow"}) &&
       S(M(M(State,"voyage"),"interception"),"phase")!=TEXT("armed"))
        Plan.Smooth->RecordRules=3;''')
    s=patch(s,'FVector3f(Plan.Exit);Flight.Yaw=Flight.Pitch=0;', '''FVector3f(Plan.Exit);
    // Local approach inherits the real nose-in attitude instead of an instant
    // reset to the departure heading. The original docking capture aligns stern first.
    Flight.Yaw=Plan.Smooth && Plan.Smooth->RecordRules==3 ? UE_PI : 0.f;Flight.Pitch=0;''')
    write(file,s)
    file='WayfarerSmoothFlight.cpp'
    s=read(file)
    s=patch(s,'if(T>=Arrival)Blend(R.Forward,R.Up,-B0.Back,B0.Up,(T-Arrival)/P.ApproachSeconds,R.Forward,R.Up);', '''if(T>=Arrival){
        const bool Inbound=P.Smooth->RecordRules==3;
        const auto Look=Inbound?B0.Back:-B0.Back;
        // Approach follows the port vector. Roll upright while still clear of traffic.
        Blend(R.Forward,R.Up,Look,B0.Up,FMath::Clamp((T-Arrival)/(P.ApproachSeconds*(Inbound?.66:1.)),0.,1.),R.Forward,R.Up);
    }''')
    write(file,s)
def portwork(read,write,unit,patch):
    file='WayfarerHangarSigns.cpp'
    s=read(file)
    s=patch(s,'namespace {',unit('berth_skin.inl').replace('// IntegrateFarm',unit('station_skin.inl')+'\n'+unit('relay_skin.inl')).replace('// IntegrateFreightDeck',unit('freight_apron.inl')).replace('// IntegrateRange',unit('range_fins.inl')).replace('// IntegrateLead',unit('lead_in.inl'))+'\nnamespace {')
    s=patch(s,'return true;\n}\n\nWFData::Map', 'return WFBerth::outfit(*this,HangarFont,Actors);\n}\n\nWFData::Map')
    write(file,s)
def rail_hardware(read,write,unit,patch):
    file='WayfarerLighting.cpp'
    write(file,patch(read(file),'return Profile.HangarCeilingScale;', 'return .56f*Profile.HangarCeilingScale;'))
    file='WayfarerWorld.h'
    s=patch(read(file),'bool Loading=false;','''bool Loading=false;
    bool PilotDrivesStation=false;
    FString NoseInTarget;
    UPROPERTY() TObjectPtr<UWidgetComponent> FarmNotice;
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> FarmGlass;
    void ReportFarm(const FString& Phase);
    TSet<FName> InnerGateNodes;
    float FrontGate(const FString& Id)const{return Apertures.FindRef(Id);}
    float BackGate(const FString& Id)const{return InnerOpen.FindRef(Id);}
    TMap<FString,float> InnerOpen;''')
    write(file,s)
    file='WayfarerGameRuntime.cpp'
    s=patch(read(file),'Stations->DockedPort=Game->Flight.State.Dock;Stations->Advance(',
        '''Stations->DockedPort=Game->Flight.State.Dock;
        const auto& HelmMotion=Game->Flight;
        Stations->NoseInTarget=(HelmMotion.Cruise||HelmMotion.Docking)&&HelmMotion.State.Dock.IsEmpty()?HelmMotion.Destination:FString();
        Stations->Advance(''')
    # Some maps dispatch Station::BeginPlay after the pilot took over animation.
    # Avoid a second independent advance with a stale warehouse occupancy flag.
    write(file,patch(s,'Stations->SetActorTickEnabled(false);','Stations->PilotDrivesStation=true;Stations->SetActorTickEnabled(false);'))
    file='WayfarerWorld.cpp'
    s=section(read(file),'float& Aperture=Apertures[PortId];','auto Root=Resolve(H->GetStringField(TEXT("root")));', '''float& Aperture=Apertures[PortId];
        const bool AtRest=FVector::Distance(FlightPosition,Port(PortId))<1250;
        // During an automated inbound leg only the gate the ship actually
        // approaches unlocks. Manual flight keeps the original through passage.
        // Resolve its side in hangar space, independent of orbital/world axes.
        auto* LocalRoom=Resolve(H->GetStringField(TEXT("root")));
        const bool Outboard=LocalRoom && LocalRoom->GetComponentTransform().InverseTransformPosition(FVector::ZeroVector).X>=-800.;
        const bool Opposite=Outboard && NoseInTarget==PortId;
        float& Back=InnerOpen.FindOrAdd(PortId);
        const float Rate=AtRest?.55f:.8f;
        Aperture=FMath::FInterpConstantTo(Aperture,Desired,Delta,Rate);
        Back=FMath::FInterpConstantTo(Back,Opposite?0.f:Desired,Delta,Rate);
        int32 I=0;
        for(auto Id:H->GetArrayField(TEXT("leaves"))){
            auto Name=Id->AsString();
            if(auto Node=Resolve(Name)){
                const float P=InnerGateNodes.Contains(Node->GetFName())?Back:Aperture;
                const float T=P*P*(3-2*P);
                Node->SetRelativeLocation(Rest[Name]+FVector(0,(I++%2==0?-1:1)*1420*T,0));
            }
        }
        ''')
    s=patch(s,'Super::Tick(Delta);FVector Feet;', 'Super::Tick(Delta);if(PilotDrivesStation)return;FVector Feet;')
    write(file,s)
    file='WayfarerHangarSigns.cpp'
    s=read(file)
    # Keep the audited authored anchors and use the provided offset field.
    for ident in ('00567','01293','02019','00622','01348','02074'):
        anchor=next(v for v in s.splitlines() if ('text_wpart_'+ident) in v)
        direct=1 if '{4720,' in anchor else -1
        new=patch(anchor,'540,108}',f'488,107,{{{-direct*23},{direct*1155},-67}}}}')
        s=patch(s,anchor,new)
    write(file,s)
def glass(read,write,unit,patch):
    file='WayfarerInstrument225.h'
    s=read(file)
    s=patch(s,'Box(0,0,1024,512,Bg);',unit('route_rail.inl')+'\nBox(0,0,1024,512,Bg);')
    s=patch(s,'Key+=V.ContractDestination;', 'Key+=V.ContractDestination+FString::Printf(TEXT("|%.0f"),V.Eta);')
    s=patch(s,'Text(20,30,S.Destination,42,Main,640);','if(Flightdeck){RouteRail();}else{Text(20,30,S.Destination,42,Main,640);')
    s=patch(s,'Line(20,58,1004,58,Rule);','Line(20,58,1004,58,Rule);}')
    # Retain the full-size guidance and landing instruments for the down-look.
    # Move that section under the top strip so it never peeks halfway over it.
    s=patch(s,'auto Geo=[&](double X,double Y,double W,double H){','double Lower=0;auto Geo=[&](double X,double Y,double W,double H){Y+=Lower;')
    s=patch(s,'TArray<FVector2f> P={FVector2f(X*Scale.X,Y*Scale.Y)', 'Y+=Lower;YY+=Lower;TArray<FVector2f> P={FVector2f(X*Scale.X,Y*Scale.Y)')
    s=patch(s,'auto Extent=Measure->Measure(Value,Info);','auto Extent=Measure->Measure(Value,Info);Y+=Lower;')
    s=patch(s,'if(Flightdeck){RouteRail();}else{Text(20,30,S.Destination','if(Flightdeck){RouteRail();Lower=89.;}else{Text(20,30,S.Destination')
    s=patch(s,'!LocalBerth(S) && S.Alert.IsEmpty()', '!LocalBerth(S) && (S.Alert.IsEmpty() || S.AlertId==TEXT("ramp")&&S.ModeId==TEXT("depart"))')
    write(file,s)
    file='WayfarerKestrelDisplayFace.inl'
    s=read(file)
    s=patch(s,'Text(30,28,TEXT("主飞行")','if(!S.Docked){RouteRail();}else{ Text(30,28,TEXT("主飞行")')
    s=patch(s,'constexpr double X0=467','}constexpr double X0=467')
    s=patch(s,'const FString Values[]={FString::Printf(TEXT("%.1f"),S.Speed),','const double Unit=S.Speed>=1.e6?1.e6:S.Speed>=1.e4?1.e3:1.;const FString Values[]={FString::Printf(TEXT("%.1f"),S.Speed/Unit),')
    s=patch(s,'Text(X+151,255,TEXT("m/s")','Text(X+151,255,Unit>1000.?TEXT("Mm/s"):Unit>1.?TEXT("km/s"):TEXT("m/s")')
    write(file,s)
def view_and_capture(read,write,unit,patch):
    file='WayfarerOrbit.h'
    s=patch(read(file),'bool Valid=false,Frozen=true,Docked=true;', 'bool Valid=false,Frozen=true,Docked=true,Channel=false;')
    s=patch(s,'bool Manual=false,Initialized=false;','bool Manual=false,Initialized=false,CargoView=false;')
    write(file,s)
    file='WayfarerOrbit.cpp'
    s=patch(read(file),'R.Docked=!G.Flight.State.Dock.IsEmpty();', '''R.Docked=!G.Flight.State.Dock.IsEmpty();
    const auto& LocalShip=G.Flight;
    const auto Port=LocalShip.State.SceneContext;
    const bool Inside=Port==TEXT("haven")||Port==TEXT("relay")||Port==TEXT("meadow");
    R.Channel=Inside&&!LocalShip.State.StellarTransfer &&
        FVector::Distance(LocalShip.PresentationPosition(),AWayfarerWorld::Port(Port))<36500.;''')
    s=patch(s,'#include "WayfarerGameplay.h"', '#include "WayfarerGameplay.h"\n#include "WayfarerWorld.h"')
    s=patch(s,'Target=(-Travel*.88+Side*.32+S.Up*.35).GetSafeNormal();','''Target=S.Channel ? (-Travel*.94+Side*.217+S.Up*.24).GetSafeNormal()
                      : (-Travel*.88+Side*.32+S.Up*.35).GetSafeNormal();''')
    s=patch(s,'SpaceDirection=Hidden?Target:Ease(SpaceDirection,Target,Dt);','''if(Hidden)SpaceDirection=Target;
    else if(S.Channel){
        // The shortest 3D arc between opposite azimuths can pass straight through
        // the hangar ceiling. Follow the deck plane; the collision sweep still wins.
        const FRotator Here=SpaceDirection.Rotation(),There=Target.Rotation();
        const double Step=FMath::Min(60.*Dt,180.);
        auto Chase=[&](double A,double B){
            double D=FMath::FindDeltaAngleDegrees(A,B);
            return A+FMath::Clamp(D*(1.-FMath::Exp(-3.*Dt)),-Step,Step);
        };
        SpaceDirection=FRotator(Chase(Here.Pitch,There.Pitch),Chase(Here.Yaw,There.Yaw),0.).Vector();
    }else SpaceDirection=Ease(SpaceDirection,Target,Dt);''')
    s=patch(s,'Target=S.ToSpace(Inspect);','Target=S.ToSpace(CargoView?FVector(-.59,.79,.203).GetSafeNormal():Inspect);')
    write(file,s)
    file='WayfarerCharacter.cpp'
    s=patch(read(file),'bool NearStationBerth(const FWayfarerFlight& F)','''bool LeavingBerth(const FWayfarerFlight& F){
        return F.State.Dock.IsEmpty()&&F.Cruise&&!F.State.StellarTransfer&&F.Leg==TEXT("depart")&&
            (F.OriginPort==TEXT("haven")||F.OriginPort==TEXT("relay")||F.OriginPort==TEXT("meadow"));
    }
    bool NearStationBerth(const FWayfarerFlight& F)''')
    s=patch(s,'if(External!=Value&&FlightCameraCandidate&&!Reveal)FlightOrbit.Rebase();','''if(External!=Value&&FlightCameraCandidate&&!Reveal)FlightOrbit.Rebase();
    if(Value&&!External&&Seated&&FlightCameraCandidate&&!FlightOrbit.Manual&&Runtime&&Runtime->Game){
        auto& G=*Runtime->Game;
        const bool AtLift=G.Cargo.Busy()&&!G.Cargo.UsesCustomRig()&&!G.Flight.State.Dock.IsEmpty();
        if(AtLift || FlightOrbit.CargoView)
            FlightOrbit.Reset(AtLift?FVector(-.59,.79,.203).GetSafeNormal():FVector(.73,-.589,.352).GetSafeNormal());
        FlightOrbit.CargoView=AtLift;
    }''')
    assert s.count('NearStationBerth(Runtime->Game->Flight)')==2
    s=s.replace('NearStationBerth(Runtime->Game->Flight)','(NearStationBerth(Runtime->Game->Flight)||LeavingBerth(Runtime->Game->Flight))')
    s=patch(s,'if(HasVesselSeat())Center=VesselSeatRoot->', '''if(FlightCameraCandidate&&FlightOrbit.CargoView&&!FlightOrbit.Manual&&Runtime&&Runtime->Game&&!Runtime->Game->Flight.State.Dock.IsEmpty())
        Center+=FVector(-115.,196.,-124.);
    if(HasVesselSeat())Center=VesselSeatRoot->''')
    write(file,s)
    file='WayfarerFlight.cpp'
    s=patch(read(file),'const float EaseStep=AngleDelta(State.Yaw,0)*FMath::Min(1.f,Delta*1.6f);','''const float Correction=AngleDelta(State.Yaw,0);
        float EaseStep=Correction*FMath::Min(1.f,Delta*1.6f);
        if(AlignOutside&&(Destination==TEXT("haven")||Destination==TEXT("meadow")||Destination==TEXT("relay"))){
            // A half-turn with finite angular acceleration and braking at the original
            // max rate. No asymptotic multi-second tail waiting to reach .001 radians.
            const float A=1.05f,Angle=FMath::Abs(Correction);
            const float Ramp=FMath::Sqrt(2.f*A*FMath::Max(UE_PI-Angle,0.f))+.5f*A*Delta;
            const float Brake=FMath::Max(.022f,FMath::Sqrt(2.f*A*Angle)-.5f*A*Delta);
            EaseStep=FMath::Sign(Correction)*FMath::Min(Angle,FMath::Min(Ramp,Brake)*Delta);
        }''')
    write(file,s)
def handling_checkpoint(read,write,unit,patch):
    file='WayfarerCargo.h'
    s=patch(read(file),'bool Sync(const WFData::Map& D);','''bool Sync(const WFData::Map& D);
    WFData::Map Handling(const WFData::Map& D)const;
    bool ResumeHandling(const WFData::Map& D,const WFData::Map& Mark);''')
    s=patch(s,'bool CustomRig=false;','''bool CustomRig=false;
    bool OnContractMove=false;
    int32 LegIndex()const;''')
    s=patch(s,'int32 LegIndex()const;', '''int32 LegIndex()const;
    // Retain the swept path that was actually denied. A shorter frame while
    // the operator stands still is not clearance to inch towards their feet.
    bool StoppedByCrew=false;
    FVector3f BlockedCart=FVector3f::ZeroVector,BlockedLoad=FVector3f::ZeroVector;''')
    write(file,s)
    file='WayfarerCargo.cpp'
    s=patch(read(file),'if(!WasBusy&&Busy()){FirstBatchReceipt=Received.Num();StartJob();}',
      '''if(!WasBusy&&Busy()){
        OnContractMove=I(Before,"serial")==I(After,"serial") &&
            ((S(Before,"stage")==TEXT("loading")&&S(After,"stage")==TEXT("rendezvous")&&I(Before,"loaded")==0)||
             (S(Before,"stage")==TEXT("rendezvous")&&S(After,"stage")==TEXT("settled")));
        FirstBatchReceipt=Received.Num();StartJob();
    }''')
    s=patch(s,'Elapsed=ReturnClock=0;Returning=false;', 'StoppedByCrew=false;Elapsed=ReturnClock=0;Returning=false;')
    s=patch(s,'if(Gripping){auto Home=Homes[Job.Slot]', '''if(StoppedByCrew){
        if(Occupied(RoverPosition,BlockedCart,Crew) ||
            (!Approaching && !Returning && (Occupied(CarrierPosition,BlockedLoad,Crew) || Occupied(BlockedLoad,BlockedCart,Crew)))){
            Waiting=true;return;
        }
        StoppedByCrew=false;
    }
    if(Gripping){auto Home=Homes[Job.Slot]''')
    s=patch(s,'if(Occupied(RoverPosition,Next,Crew)){Waiting=true;return;}',
        'if(Occupied(RoverPosition,Next,Crew)){StoppedByCrew=Waiting=true;BlockedCart=Next;return;}')
    s=patch(s,'||Occupied(NextAt,BaseAt,Crew)){Waiting=true;return;}',
        '||Occupied(NextAt,BaseAt,Crew)){StoppedByCrew=Waiting=true;BlockedCart=BaseAt;BlockedLoad=NextAt;return;}')
    write(file,s+'\n'+unit('dock_resume.inl'))
    # A small optional envelope extension. Leave the schema, BLAKE3 and normal
    # validation of the original campaign payload unchanged. No second save file.
    file='WayfarerSaveStore.h'
    s=patch(read(file),'bool ReadOnly=false;','''bool ReadOnly=false;
    WFData::Map DockMotion;''')
    write(file,s)
    file='WayfarerSaveStore.cpp'
    s=patch(read(file),'Loaded=true;ReadOnly=false;', '''DockMotion.Reset();
    auto ReadHandling=[&](const FString& Encoded){
        const auto Header=Parse(Encoded);
        const auto Track=S(Header,"handling");
        if(!Track.IsEmpty() && Track.Len()<1024 && Digest(S(Header,"blake3")+Track)==S(Header,"handling_hash"))
            DockMotion=Parse(Track);
    };
    Loaded=true;ReadOnly=false;''')
    s=patch(s,'if(auto D=Decode(Text)){LoadKind=TEXT("primary");','if(auto D=Decode(Text)){ReadHandling(Text);LoadKind=TEXT("primary");')
    s=patch(s,'if(auto D=Decode(Text)){LoadKind=TEXT("backup");','if(auto D=Decode(Text)){ReadHandling(Text);LoadKind=TEXT("backup");')
    s=patch(s,'FString Text=Encode(State),Expected=Digest(Text);auto Suffix=', '''FString Text=Encode(State);
    if(DockMotion){
        auto Header=Parse(Text);
        const auto Track=Json(DockMotion);
        Set(Header,"handling",Track);
        Set(Header,"handling_hash",Digest(S(Header,"blake3")+Track));
        Text=Json(Header);
    }
    const auto Expected=Digest(Text);
    auto Suffix=''')
    write(file,s)
    file='WayfarerGameRuntime.cpp'
    s=patch(read(file),'const bool Ok=Save->Persist(Payload);','''Save->DockMotion=Game?Game->Cargo.Handling(Payload):WFData::Map();
        const bool Ok=Save->Persist(Payload);''')
    s=patch(s,'Game->VesselSwitch=[this]', '''if(Save->DockMotion&&!Save->ReadOnly){
        if(Game->Cargo.ResumeHandling(Game->Session.Data(),Save->DockMotion)){
            Cargo->Apply();
            if(Game->Cargo.Busy())
                Game->Message=Game->Cargo.TransferOutbound()?TEXT("继续卸货，运费已入账。"):TEXT("继续装货。");
        }else Game->Message=TEXT("已按上次保存的清单恢复货位。");
    }
    Game->VesselSwitch=[this]''')
    write(file,s)
def hold_monitor(read,write,unit,patch):
    file='WayfarerClientHUD.cpp'
    s=patch(read(file),'#include "WayfarerModelPreview.h"', '''#include "WayfarerModelPreview.h"
#include "WayfarerCargoPresentation.h"
#include "Components/SceneCaptureComponent2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "UObject/StrongObjectPtr.h"''')
    # The receipt is already visible on the live cargo page. Keep it in
    # history and in other views, without a second payment notice above it.
    s=patch(s,'if(UI.AlertId==TEXT("cold_overtemp")&&!UI.Alert.IsEmpty()', '''if(!DisplayToast.IsEmpty() && G.Cargo.Busy() && G.Panel.IsEmpty() && !G.Paused &&
            Bench==EBench::Work && !RepairSection && BenchAvailable() && !ExtraServices){
            const bool Received=G.InterfaceNoticeId==TEXT("notice.settled") && G.InterfaceNoticeOriginal==G.Message &&
                G.Cargo.TransferOutbound() && G.Session.Stage()==TEXT("settled") &&
                S(M(G.Session.Data(),"receipt"),"id")==G.Session.ContractId();
            if((Received || DisplayToast==WFUI225::Copy(TEXT("notice.loading"))) &&
                DisplayToast==WFUI226::ShortText(WFUI225::Toast(G)))return {};
        }
        if(UI.AlertId==TEXT("cold_overtemp")&&!UI.Alert.IsEmpty()''')
    s=patch(s,'#include "WayfarerWorkbench298.inl"',unit('hold_monitor.inl')+'\n#include "WayfarerWorkbench298.inl"')
    s=patch(s,'SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();',
        'SCompoundWidget::Tick(Geometry,Time,Delta);AdvanceDeparture();RefreshBayImage(Time);')
    write(file,s)
    file='WayfarerWorkbench298.inl'
    write(file,patch(read(file),'Line(Mid,TEXT("货舱"),30);','Line(Mid,TEXT("货舱"),30);BayView298(Mid);'))
    file='WayfarerGameplay.cpp'
    write(file,patch(read(file),'Message=TEXT("已载入存档：")+Situation;', '''Message=TEXT("已载入存档：")+Situation;
        if(Cargo.Busy()){
            CargoProgressMessage=Message;
            CargoCompletionMessage=Cargo.TransferOutbound()?TEXT("交付完成 · 搬运车已归位"):TEXT("货物已装载并固定。");
        }'''))

def bridge_instruments(read,write,unit,patch):
    # The existing anti-ghosting widget is behind the R34 mesh. Its material
    # never reaches the physical display, which actually draws the Slate image.
    f='WayfarerKestrelHelm.cpp'
    s=patch(read(f),'    const TMap<FString,FString> LCDKeys=', '''    auto* ReadoutSurface=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulGlass/M_BridgeDigits.M_BridgeDigits"));
    if(!ReadoutSurface){
        UE_LOG(LogTemp,Error,TEXT("K01 flight display material unavailable"));
        return false;
    }
    const TMap<FString,FString> LCDKeys=''')
    s=patch(s,'''            auto* Material=C->CreateDynamicMaterialInstance(0);
            if(Material)HelmLCDs.FindOrAdd(*Key).Face=Material;''','''            auto* Material=*Key==TEXT("instrument0") ?
                C->CreateDynamicMaterialInstance(0,ReadoutSurface) : C->CreateDynamicMaterialInstance(0);
            if(!Material)return false;
            HelmLCDs.FindOrAdd(*Key).Face=Material;''')
    write(f,s)
    # The gate is the same one used by the station autopilot. Keep the display
    # projection transient; do not write it into flight state or save data.
    f='WayfarerInterface225.h'
    write(f,patch(read(f),'    double Heading=0;', '    double Heading=0;\n    bool FreightStrip=false;'))
    f='WayfarerInterface225.cpp'
    s=patch(read(f),'    R.Heading=FRotator::ClampAxis(','''    R.FreightStrip=!R.Docked && !F.State.InterstellarTransfer &&
        In(F.OriginPort,{"haven","meadow","relay"}) && In(F.Destination,{"haven","meadow","relay"});
    R.Heading=FRotator::ClampAxis(''')
    write(f,s)
    f='WayfarerInstrument225.h'
    s=patch(read(f),'    FString Mode=S.Mode;', '''    // A single strip has two ranges on a station run. The left span tracks
    // travel to the gate; the right span resolves the last 300 m to the berth.
    // The index mark stays still while the local guidance takes ownership.
    const bool Staged=S.FreightStrip && S.Auto && (Near||Running);
    constexpr double Split=.70;
    constexpr double Gate=300.;
    const auto Progress=[&](double Fraction,bool Closing){
        const double P=FMath::Clamp(Fraction,0.,1.);
        double Fill=P;
        if(Staged)Fill=Closing ? Split+(1.-Split)*P : Split*P;
        Line(25,54,25+971*Fill,54,ResultColor,4);
        if(Staged){
            const double At=25+971*Split;
            Line(At,48,At,57,Sub,2);
        }
    };
    FString Mode=S.Mode;
    if(Staged && Near && S.ModeId==TEXT("cruise"))Mode=TEXT("进港");''')
    s=patch(s,'Line(25,54,25+971*(1.-FMath::Clamp(S.Guide.Distance/400.,0.,1.)),54,ResultColor,4);',
             'Progress(1.-S.Guide.Distance/(Staged?Gate:400.),true);')
    s=patch(s,'Line(27,54,27+970*FMath::Clamp(S.Progress,0.,1.),54,Teal,3);',
             'if(Staged)Progress(S.Progress,false);else Line(27,54,27+970*FMath::Clamp(S.Progress,0.,1.),54,Teal,3);')
    write(f,s)

def plated(version):
    from crossing import iteration
    return iteration(version)>=73 or version in ('foundry66','orbit67','meridian68','survey68','arcade69','crest70','slipway71','truss72')

def enameled(version):
    return plated(version) or version in ('pavilion64','latch65','orbit66')
def receiving_warm(version):
    return enameled(version) or version in ('scope60','weight61','survey62','quayside62')

def gate_stage(version):
    return version in ('silent58','gate59') or receiving_warm(version)
def ink_stage(version):
    return version=='carbon57' or gate_stage(version)

def revised_yard(version):
    return version in ('morrow55','weight56') or ink_stage(version)

def live_stage(version):
    return version=='riser54' or revised_yard(version)

def walk_stage(version):
    return version=='stride53' or live_stage(version)

def rail_stage(version):
    return version=='apron52' or walk_stage(version)

def yard_stage(version):
    return version=='scaffold51' or rail_stage(version)

def dispatch_track(version):
    return version in ('lantern45','beacon46','sling47','witness48','tray49','pulse50') or yard_stage(version)

def staged_route(version):
    return version=='wake44' or dispatch_track(version)

def uses_lcd(version):
    return version in ('bridge42','sample43') or staged_route(version)

def apply(read,write,unit,patch,version):
    if version=='survey68':version='orbit67'
    import district
    handling_checkpoint(read,write,unit,patch)
    view_and_capture(read,write,unit,patch)
    district.softstop(read,write,unit,patch)
    district.install(read,write,unit,patch)
    rail_hardware(read,write,unit,patch)
    glass(read,write,unit,patch)
    if version not in ('deck1','sound1','geo1','axis1'):portwork(read,write,unit,patch)
    service(read,write,unit,patch)
    hold_monitor(read,write,unit,patch)
    if version!='deck1':foley(read,write,unit,patch)
    if version not in ('deck1','sound1','geo1'):heading(read,write,unit,patch)
    import alignment
    alignment.approach(read,write,unit,patch)
    alignment.power(read,write,unit,patch)
    alignment.continuity(read,write,unit,patch)
    alignment.collimation(read,write,unit,patch)
    alignment.ranges(read,write,patch)

    cradle(read,write,patch)
    carrier(read,write,patch)
    import receiving
    receiving.install(read,write,unit,patch)
    import marshalling
    marshalling.apply(read,write,patch)
    if uses_lcd(version):bridge_instruments(read,write,unit,patch)
    if dispatch_track(version):
        import dock_signals
        dock_signals.integrate(read,write,unit,patch)
        if version!='lantern45':dock_signals.fittings(read,write,unit,patch)
    if staged_route(version):
        import route_staging
        route_staging.install(read,write,unit,patch)
    if version in ('harbour40','skymap41') or uses_lcd(version):
        port_view(read,write,patch)
    if version=='skymap41' or uses_lcd(version):
        # A slow first scene draw must not eat the reveal time. Advance by
        # actual presented steps up to 1/30 s. Leave all simulation clocks alone.
        name='WayfarerRuntime.cpp'
        write(name,patch(read(name),
            'Travel=ReducedMotion?1.f:FMath::Clamp(float((Now-Fade)/1.0),0.f,1.f);',
            '''const float Step=float(FMath::Clamp(Now-Fade,0.,1./30.));
        Fade=Now;
        Travel=ReducedMotion?1.f:FMath::Min(1.f,Travel+Step);'''))

    file='WayfarerCargoPresentation.h'
    write(file,patch(read(file),'    TMap<FString,UStaticMesh*> ByAsset;', '''    TMap<FString,UStaticMesh*> ByAsset;
    TMap<FString,TWeakObjectPtr<UMaterialInstanceDynamic>> PrintedLabels;'''))
    file='WayfarerCargoPresentation.cpp'
    write(file,patch(read(file),'WFCargoLabelPresentation::Add(Case,Parent);',
                                'WFCargoLabelPresentation::Add(Case,Parent,PrintedLabels);'))
    file='WayfarerCargoLabelPresentation.inl'
    ink=patch(read(file),'#include "Components/WidgetComponent.h"',
              '#include "Slate/WidgetRenderer.h"\n#include "Engine/TextureRenderTarget2D.h"')
    ink=patch(ink,'USceneComponent* Parent)','USceneComponent* Parent,TMap<FString,TWeakObjectPtr<UMaterialInstanceDynamic>>& Printed)')
    first=ink.index('        auto* W=NewObject<UWidgetComponent>')
    last=ink.index('        W->RequestRedraw();',first)+len('        W->RequestRedraw();')
    write(file,ink[:first]+unit('waybill.inl').rstrip()+ink[last:])
    import sheath_light
    sheath_light.install(read,write,unit,patch)
    if version in ('sling47','witness48','tray49','pulse50') or yard_stage(version):dock_signals.carriage(read,write,patch)
    if version in ('witness48','tray49','pulse50') or yard_stage(version):
        import work_witness
        work_witness.install(read,write,patch,unit)
    if version in ('tray49','pulse50') or yard_stage(version):
        import single_tray
        single_tray.install(read,write,patch)
    if yard_stage(version):
        import yard_stage as yard
        yard.install(read,write,patch,version)
    if rail_stage(version):
        import apron_face
        apron_face.install(read,write,patch,unit)
    if walk_stage(version):
        import crew_motion
        crew_motion.install(read,write,patch,unit)
    if live_stage(version):
        import heel_hud
        heel_hud.install(read,write,patch,revised_yard(version))
    if revised_yard(version):
        import lamp_cradle
        lamp_cradle.install(read,write,patch)
    if ink_stage(version):
        import deck_card
        deck_card.install(read,write,patch)
        deck_card.release(read,write,patch)
    if gate_stage(version):
        import threshold
        threshold.fit(read,write,unit,patch,version,receiving_warm(version))
    if version=='quayside62' or enameled(version):
        import quayside
        quayside.install(read,write,patch,unit,enameled(version))
    if version in ('orbit66','orbit67'):
        import option_study
        option_study.enable(read,write,unit,patch,version)
    if plated(version):
        import foundry
        foundry.install(read,write,patch,unit,version)
        import crossing
        if crossing.iteration(version)>=73:crossing.install(read,write,unit,patch,version)
    file='WayfarerFreightTheme.h'
    write(file,patch(read(file),'TArray<UTexture2D*> Textures;', 'TArray<TObjectPtr<UTexture2D>> Textures;'))
    file='WayfarerClientHUD.cpp'
    write(file,patch(read(file),'if(CompactFlight() && !G.Paused && G.Panel.IsEmpty() && DisplayToast==WFUI225::Copy(TEXT("notice.departing")))', '''if(!G.Flight.State.StellarTransfer&&!G.Flight.State.InterstellarTransfer &&
            (G.Flight.Speed<.05f||G.Flight.Cruise) && DisplayToast==WFUI225::Copy(TEXT("notice.braking")))return {};
        if(CompactFlight() && !G.Paused && G.Panel.IsEmpty() && DisplayToast==WFUI225::Copy(TEXT("notice.departing")))'''))


def port_view(read,write,patch):
    # The first view into the port bunk could stall a normal turn for 100 ms.
    # Use the real viewport during an opaque map, before the actual view is
    # presented. Never rotate the pawn, its controller or a returning player's POV.
    name='WayfarerRuntime.cpp'
    t=patch(read(name),'    static bool Used=false, ViewReadyOnTick=false, PresentedView=false;', '''    static bool Used=false, ViewReadyOnTick=false, PresentedView=false;
    static int32 PortDraws=0;
    static bool DrawingPort=false,RestoreEye=false;''')
    t=patch(t,'    bool IsCovering(){return Screen.IsValid();}', '''    bool IsCovering(){return Screen.IsValid();}
    bool FirstPortView(bool& Cut){
        Cut=RestoreEye;
        RestoreEye=false;
        if(!Screen.IsValid() || !ViewReadyOnTick || Fade>=0. || PortDraws>=2)return false;
        DrawingPort=true;
        PresentedView=false;
        return true;
    }''')
    t=patch(t,'SceneDraw=Viewport->OnEndDraw().AddLambda([](){if(ViewReadyOnTick)PresentedView=true;});','''SceneDraw=Viewport->OnEndDraw().AddLambda([](){
            if(DrawingPort){
                DrawingPort=false;
                RestoreEye=++PortDraws>=2;
            }else if(ViewReadyOnTick)PresentedView=true;
        });''')
    write(name,t)
    name='WayfarerCharacter.cpp'
    t=patch(read(name),'#include "Camera/CameraComponent.h"','#include "Camera/CameraComponent.h"\n#include "Camera/PlayerCameraManager.h"\nnamespace WFEntry {bool FirstPortView(bool& Cut);}')
    t=patch(t,'    Super::CalcCamera(DeltaTime,OutResult);','''    Super::CalcCamera(DeltaTime,OutResult);
    if(!Seated && !External && Runtime && Runtime->Game && !Runtime->Game->Started &&
       Runtime->Save && Runtime->Save->LoadKind==TEXT("new")){
        bool Cut=false;
        if(WFEntry::FirstPortView(Cut)){
            OutResult.Rotation=FRotator(-9.,-68.,0.);
        }else if(Cut){
            auto* PC=Cast<APlayerController>(GetController());
            if(PC && PC->PlayerCameraManager)PC->PlayerCameraManager->SetGameCameraCutThisFrame();
        }
    }''')
    write(name,t)

def cradle(read,write,patch):
    # Author delivery ZG-K01-FIRSTHAUL-CRADLE-01. Adapt the berth-only choice
    # to a call argument so two loaded presentations cannot share build state.
    from pathlib import Path
    from hashlib import sha256
    p=(Path(__file__).resolve().parents[3]/"Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1"/
       "candidate-firsthaul-cradle-01/WayfarerCargoPresentation.nofloat.cpp")
    if sha256(p.read_bytes()).hexdigest()!="51ba39e662c02f597a46287abdc9e886a21b21fce084fd9a525c37d1f28335df":
        raise ValueError('Cradle delivery changed')
    cpp="WayfarerCargoPresentation.cpp";h=cpp[:-3]+"h"
    s=p.read_text('utf-8-sig')
    decl='Visual(const FWayfarerBay& Bay,bool Secured)'
    write(h,patch(read(h),decl,decl[:-1]+',bool ShipStrapAtOuterEdge=false)'))
    s=patch(s,decl,decl[:-1]+',bool ShipStrapAtOuterEdge)')
    s=section(s,'// True only while Apply builds','bool ShipStrapAtOuterEdge=false;', '')
    s=patch(s,'bool ShipStrapAtOuterEdge=false;', '')
    s=patch(s,'K01Cradle::ShipStrapAtOuterEdge=!Model.Visible[J].Upper;','')
    s=patch(s,'K01Cradle::ShipStrapAtOuterEdge=false;','')
    s=patch(s,'Visual(Model.Visible[J],Secured)','Visual(Model.Visible[J],Secured,!Model.Visible[J].Upper)')
    # The side web folds into the top web, rather than ending 2mm below.
    s=s.replace(',Row.Top));',',Row.Top+BandTopGap+BandThick*.5));')
    write(cpp,s)

def carrier(read,write,patch):
    # Delivered CARRIAGE-02, based on our CRADLE-01 adaptations.
    # Receipt and artist status are checked separately from this build input.
    from pathlib import Path
    from hashlib import sha256
    file='WayfarerCargoPresentation.cpp'
    if sha256(read(file).encode()).hexdigest()!='ba1aef1a7a3eadadf9859916d2468b006b3c9b303a42454ee527cfbf50e4dd4d':
        raise ValueError("unexpected carriage baseline")
    p=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-carriage-02'/file
    if sha256(p.read_bytes()).hexdigest()!='7af250f048dcfdbd14b3967936f4e2d097ad9415d10e5baf122f2f0ded8f1b5e':
        raise ValueError("CARRIAGE-02 changed, inspect the author delta before rebasing")
    s=p.read_text('utf-8-sig')
    # End both the folded strap and the buckle on the new sill. The outside
    # strap lane in the low berth belongs to the fixed C02 hardware.
    for i in ('00515','00516','00510','00512'):
        k='Fit(TEXT("cpart_'+i+'"),'
        j=s.index(k)
        old=s[j:s.index(';',j)]
        s=patch(s,old,old.replace(',DeckTop),',',DeckTop+RailHigh),'))
    write(file,s)
