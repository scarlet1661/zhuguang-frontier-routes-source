"""Shared station geometry, pedestrians and the operating freight apron."""
def apply(read,write,unit,patch,version):
    def file(key):return 'Wayfarer'+key+('' if '.' in key else '.cpp')
    def emit(k,text):write(file(k),text)
    def get(k):return read(file(k))
    from promenade_source import interior
    header=get("World.h")
    emit("World.h",patch(header,"    int32 LastOffice=-1;","""    TWeakObjectPtr<USceneComponent> ApronRail;
    TArray<TWeakObjectPtr<USceneComponent>> PassLeaves;
    UPROPERTY() TObjectPtr<UWidgetComponent> StationNotice;
    TArray<TWeakObjectPtr<USceneComponent>> HallTrucks;
    void RouteTrucks();
    FString WatchMessage;
    float PassageFraction=0.f;
    void RefreshWatch(const WFData::Map& State);
    TMap<FString,TArray<TWeakObjectPtr<USceneComponent>>> ScaleHeads;
    void IndicateLoad(const FString& Port,int first,int second);
    int32 LastOffice=-1;"""))
    world=get("World")
    world=patch(world,'Aperture=FMath::FInterpConstantTo(Aperture,Desired,Delta,Rate);',"""// Close the hall first. Neither the gate nor its lights issue an early release.
        const bool waitForHall=PortId==TEXT("relay")&&Back>.001f;
        // On attach the craft may already straddle either side of the door.
        // Treat the existing opening demand as a pose, never as a fresh request.
        const bool restoring=Delta<=0.f&&Desired>0.f&&Dock.IsEmpty();
        Aperture=restoring&&!waitForHall?1.f:FMath::FInterpConstantTo(Aperture,waitForHall?0.f:Desired,Delta,Rate);""")
    world=patch(world,'P.Z=FMath::FInterpConstantTo(P.Z,(Dock==PortId&&CargoBusy)||Occupied?550.f:0.f,Delta,990.f);',"""const bool underDoor=Occupied&&Local.Y>=2350.&&Local.Y<=2495.;
        P.Z=underDoor?550.f:FMath::FInterpConstantTo(P.Z,(Dock==PortId&&CargoBusy)||Occupied?550.f:0.f,Delta,990.f);""")
    world=patch(world,"        Back=FMath::FInterpConstantTo(Back,Opposite?0.f:Desired,Delta,Rate);","""        float innerDemand=Opposite?0.f:Desired;
        const bool relay=PortId==TEXT("relay");
        const bool berthed=relay&&PortId==Dock;
        // Ventral transfer hall is on the pressurised side. Neither a pilot
        // on approach nor an open outside door can release the freight grille.
        if(relay)innerDemand=berthed&&Aperture<=.001f?1.f:0.f;
        Back=restoring&&!relay?innerDemand:FMath::FInterpConstantTo(Back,innerDemand,Delta,(relay&&!berthed)?1.05f:Rate);
        if(relay&&LocalRoom){
            if(berthed||PassageFraction>0.f)RouteTrucks();
            const FVector traveller=PersonFeet?LocalRoom->GetComponentTransform().InverseTransformPosition(*PersonFeet):FVector::ZeroVector;
            // Restored on the threshold or beyond it. This is a spatial
            // interlock, independent of the order of pawn and world creation.
            // One must never key it from the pilot eye of a docking ship.
            const bool inStation=berthed&&PersonFeet&&traveller.X<=-4700.&&innerDemand>0.f;
            if(inStation)Back=1.f;
            if(auto* rail=ApronRail.Get()){
                const float old=rail->GetRelativeLocation().Z;
                // Finish raising the guard before the freight lock opens.
                const float endStop=berthed?0.f:-192.f;
                const float next=inStation?endStop:FMath::FInterpConstantTo(old,endStop,Delta,237.f);
                if(next!=old)rail->SetRelativeLocation({0.,0.,next});
                if(berthed&&next<-.1f)Back=0.f;
            }
            const bool wanted=berthed&&PersonFeet&&Back>.99f&&FMath::Abs(traveller.X+5610.)<593.
                && FMath::Abs(traveller.Y+1140.)<282. && traveller.Z<116.;
            const float old=PassageFraction;
            // Walk speed opens the door over 2.6 m. Reserve the
            // inner 0.8 m for a character already between the leaves.
            const bool atSeal=wanted&&FMath::Abs(traveller.X+5610.)<80.;
            PassageFraction=atSeal?1.f:FMath::FInterpConstantTo(old,wanted?1.f:0.f,Delta,1.61f);
            if(PassageFraction!=old){
                const double motion=99.*PassageFraction*PassageFraction*(3.-2.*PassageFraction);
                for(int j=0;j<PassLeaves.Num();j++)if(auto* part=PassLeaves[j].Get())
                    part->SetRelativeLocation({0.,j?motion:-motion,0.});
            }
        }""")
    emit("World",world)
    emit("SurfaceArt",patch(get("SurfaceArt"),'    // Pure presentation of the existing frontier phase, independent of the mining cache.',"""    if(DockedPort==TEXT("relay") && StationNotice)RefreshWatch(State);
    // Pure presentation of the existing frontier phase, independent of the mining cache."""))
    s=get('HangarSigns')
    include='#include "ProceduralMeshComponent.h"'
    s=patch(s,include,include+'\n#include "Components/StaticMeshComponent.h"\n#include "Engine/StaticMesh.h"\n#include "Math/RotationMatrix.h"')
    s=patch(s,'    Doors[Glass]=metalFinish(', '    auto* SheetGlass=Doors[Glass];\n    Doors[Glass]=metalFinish(')
    end='    Fix(Jambs.mount(Owner,Base,Base,Doors,TEXT("FreightThreshold")),Origin);'
    s=patch(s,end,end+'\n'+unit('dormant.inl'))
    a=s.index('static void receivingBeds(')
    b=s.index('// The lock, the customs gallery',a)
    s=s[:a]+unit('scalehouse.inl')+'\n'+interior(unit)+'\n'+unit('landing_bind.inl')+'\n'+unit('passage_bind.inl')+'\n'+s[b:]
    call='    SlipHouse lift(GateFront,1.,zone);lift.shutter();'
    s=patch(s,call,"""    // Nine tiny numeral sections share a single component on each scale.
    // Only one section is shown, and only its transition touches the render state.
    auto& Scales=Owner.ScaleHeads.FindOrAdd(Port.Id);
    for(int lane=0;lane<2;lane++){
        Metal Zero;ScaleHouse Label(Zero);Label.display(0);
        auto* Head=Zero.mount(Owner,Room,Room,Pal,TEXT("LoadIndicator"));
        Head->SetRelativeLocation(ScaleHouse::dial(lane?-1.:1.)*100.);
        for(int reading=1;reading<=8;reading++){
            Metal Digit;ScaleHouse Shape(Digit);Shape.display(reading);
            auto& Seg=Digit.Sections[Frost];
            Head->SetMaterial(reading,Pal[Frost]);
            Head->CreateMeshSection(reading,Seg.Vertex,Seg.Face,Seg.Normal,Seg.UV,TArray<FColor>(),Seg.Tangent,false);
            Head->SetMeshSectionVisible(reading,false);
        }
        Scales.Add(Head);
    }
"""+'    if(Port.Id==TEXT("relay")&&!publicRoom(Owner,Room,Font,Pal,Base,Laminate))return false;\n'+call)
    s=patch(s,'void AWayfarerWorld::ReportFarm(',unit('supply_notice.inl')+'\nvoid AWayfarerWorld::ReportFarm(')
    # The range line now terminates inside the existing steel jamb.
    # Remove its complete former collision and structural reach together.
    arm=s.index('static void leadIn(')
    stop=s.index('\n}',arm)+2
    old=s[arm:stop]
    assert 'U(N),Top' in old and 'FreightSweep' in old
    s=s[:arm]+unit('recessed_range.inl')+s[stop:]
    s=patch(s,'leadIn(Owner,Room,Fixed,Line,Side,Port.Id);','guideWash(Owner,Room,Side);')
    # Passing the owning group keeps the adjacent standard doors in the
    # station's own visibility and lifetime group, never as scenery actors.
    s=patch(s,'int Row,Shipyard* Stock){','int Row,Shipyard* Stock,TArray<TWeakObjectPtr<UPrimitiveComponent>>& Parts){')
    from quay_factory import TRACK_ZERO
    reserve=patch(unit('haven_reserve.inl'),'/*TRACK_ZERO*/',','.join(str(n)for n in TRACK_ZERO))
    s=patch(s,'    if(Stock&&Row<=1){Pack=Row==0?&Stock->City:&Stock->Track;}',reserve+'\n    if(Stock&&Row<=1){Pack=Row==0?&Stock->City:&Stock->Track;}')
    emit('HangarSigns',s)
    s=get('NearStations')
    s=patch(s,'dawn(AWayfarerWorld&,USceneComponent*,int,Shipyard*);','dawn(AWayfarerWorld&,USceneComponent*,int,Shipyard*,TArray<TWeakObjectPtr<UPrimitiveComponent>>&);')
    s=patch(s,'ParentFrame,layer,G.Delivery.Get());','ParentFrame,layer,G.Delivery.Get(),G.Insulation);')
    marker='    TArray<FSoftObjectPath> Paths;Paths.Add(FSoftObjectPath(FontPath));'
    s=patch(s,marker,marker+'\n    if(G.Id==TEXT("relay")){\n'+''.join(
        f'        Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_{m}.SM_{m}")));\n'
        for m in ('Annex','Baffle','Left','Right'))+'    }\n    if(G.Id==TEXT("haven")){\n'+''.join(
        f'        Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_{m}.SM_{m}")));\n'
        for m in ('Baffle','Left','Right','HavenDock','HavenHall','Traveller','Retainer'))+'    }')
    if int(version[8:])>=129:
        hdr=get('NearStations.h')
        hdr=patch(hdr,'    struct FSurfaceStrip {',"""    struct FCastingIndex {
        FBox Bounds=FBox(ForceInit);
        int32 Count=0;
        TArray<FBox> Range,Group;
    };
    struct FCastingUse {
        TWeakObjectPtr<class UPrimitiveComponent> Part;
        TSharedPtr<FCastingIndex> Tiles;
    };
    struct FSurfaceStrip {""")
        emit('NearStations.h',patch(hdr,'TArray<FSurfaceStrip> Skin;', 'TArray<FSurfaceStrip> Skin; TArray<FCastingUse> Castings;'))
        s=patch(s,'#include "Engine/StaticMesh.h"','#include "Engine/StaticMesh.h"\n#include "StaticMeshResources.h"')
        s=patch(s,'bool UWayfarerNearStations::PierClear(',unit('casting_contact.inl')+'\nbool UWayfarerNearStations::PierClear(')
        s=patch(s,'G->Skin.IsEmpty()||!ActiveEnabled','(G->Skin.IsEmpty()&&G->Castings.IsEmpty())||!ActiveEnabled')
        s=patch(s,'    for(const auto& S:G->Skin){',"""    if(!freeOfCastings(G->Castings,Start,End,Rotation,Half,Delta,Radius))return false;
    for(const auto& S:G->Skin){""")
        s=patch(s,'    for(auto& Node:G.Insulation)K01PortTraffic::cache(Node.Get(),G.Skin);',"""    for(auto& Node:G.Insulation)K01PortTraffic::cache(Node.Get(),G.Skin);
    if(!K01PortTraffic::chartCastings(G.Insulation,G.Castings)||
       (G.Id==TEXT("haven")&&G.Castings.Num()!=39)||(G.Id==TEXT("relay")&&G.Castings.Num()!=50)){
        G.Failure=TEXT("reserve_shell_chart");return;
    }""")
        s=patch(s,'G.Insulation.Reset();G.Skin.Reset();','G.Insulation.Reset();G.Skin.Reset();G.Castings.Reset();')
        s=patch(s,'{"skin",G.Skin.Num()}','{"skin",G.Skin.Num()},{"casings",G.Castings.Num()}')
    emit('NearStations',patch(s,'G.Insulation.Num()-G.FeederBase!=12','G.Insulation.Num()-G.FeederBase!=62'))
    # Keep existing surface desks and exterior inspection at other ports.
    # At relay, walking away from the ship must not convert V or a stale
    # services command into the invisible pilot. Always allow leaving V.
    h=get('Gameplay.h')
    h=patch(h,'    bool RemoteServices() const;',"""    bool CanTakeRelayControls() const {return Seated||Flight.State.Dock!=TEXT("relay")||Aboard();}
    bool RemoteServices() const;""")
    emit('Gameplay.h',h)
    s=get('Gameplay')
    s=patch(s,'(External||Seated||!StationService.IsEmpty());',
            '(Seated||!StationService.IsEmpty()||(External&&CanTakeRelayControls()));')
    emit('Gameplay',s)
    s=get('GameRuntime')
    # Resolve restored feet after view placement, including a paused title.
    # Zero simulation time, exactly once. Do not advance traffic on pause.
    opening='        FWayfarerSessionView::Open(*Player,Game->Session.Data());'
    s=patch(s,opening,opening+"""
        if(Stations){
            const auto restoredFeet=Player->GetActorLocation()-FVector(0.,0.,92.);
            Stations->Advance(0.f,Game->Flight.State.Dock,&restoredFeet,Cargo&&Cargo->Model.Busy());
        }""")
    adv='Stations->Advance(Delta,Game->Flight.State.Dock,&Feet,Cargo->Model.Busy());'
    s=patch(s,adv,adv+'Stations->IndicateLoad(Game->Flight.State.Dock,Cargo->Model.ScaleUnits(0),Cargo->Model.ScaleUnits(1));')
    s=patch(s,'Command==TEXT("services")){Game->ClosePanel();if(Player)Player->SetExternal(true);',
              'Command==TEXT("services")){if(Game->CanTakeRelayControls()){Game->ClosePanel();if(Player)Player->SetExternal(true);}else Game->Message=TEXT("请回船办理船务");')
    s=patch(s,'if(Player&&WFFlightGuidance::CanToggleView(*Game)){Player->SetExternal(!Player->External);',
              'if(Player&&WFFlightGuidance::CanToggleView(*Game)){if(!Player->External&&!Game->CanTakeRelayControls()){Game->Message=TEXT("登船后可切换外景");return;}Player->SetExternal(!Player->External);')
    emit('GameRuntime',patch(s,'(F.Docking&&F.Distance()<80)',
               '(F.Docking&&F.Distance()<(WFCatalog::IsSurface(F.Destination)?80.:36.))'))
    s=get('Session')
    line='    if(!State||ReadOnly||Dock().IsEmpty()||!Allowed(TEXT("next")))return Rates;'
    s=patch(s,line,line+"""
    // Forecast pending signed consignments, without posting any inventory.
    if(WFEconomy::DueFreight(State)>0){
        auto projected=Clone(State);
        const int total=4*I(projected,"loaded");
        for(int j=0;j<5;++j){
            const int due=WFEconomy::DueFreight(projected);
            if(!due)break;
            if(due>total||!WFEconomy::PostFreight(projected,FMath::Min(total,total-due+8)))return Rates;
        }
        if(WFEconomy::DueFreight(projected)!=0)return Rates;
        FWayfarerSession Preview(projected,[](const Map&){return false;},[](int32 a,int32){return a;});
        Preview.DriveDamageCandidate=DriveDamageCandidate;
        if(Preview.Data()&&Preview.Stage()==TEXT("settled")&&Preview.Dock()==Dock())return Preview.BerthQuotes();
        return Rates;
    }""")
    emit('Session',s)

    # One kinematic definition. In room coordinates x=+/-1.85 m, row=17.50 m.
    # Stock comes OUT on a spur; no teleports between receipt, pickup or aisle.
    s=get('Cargo.h')
    s=patch(s,'float PrepSeconds() const {return LoadingHere()?3.70f:0.f;}',"""static constexpr float FaceRow=17.5f;
    bool StagedAhead=false;
    bool NextTrayReady() const;
    static float SpurRow(float time);
    float PrepSeconds() const {return LoadingHere()?(StagedAhead?3.70f:6.70f):0.f;}
    float DispatchRow(int k) const;
    float InfeedRow(int k) const;
    int ScaleUnits(int k) const;
    """)
    s=patch(s,'struct FWayfarerReceived {FWayfarerBay Bay;FVector3f Position;};',
             'struct FWayfarerReceived {FWayfarerBay Bay;FVector3f Position;float BeltTime=0.f;};')
    emit('Cargo.h',s)
    s=get('Cargo')
    # The bay index is a ship address. Both scales are shared by all
    # levels; a second pallet for the same side waits back in the rack
    # until the previous cart is clear. Never reuse a tray after handoff.
    s=patch(s,'Busy() && Jobs[0].Slot<2 &&','Busy() && Jobs[0].Slot>=0 &&')
    s=patch(s,'    if(!LoadingHere())return nullptr;','''    if(!LoadingHere()||Slot<0||Slot>1)return nullptr;
    if(CarrierVisible&&!Returning&&(Jobs[0].Slot%2)==Slot)return nullptr;''')
    s=patch(s,'Jobs[i].Slot==Slot)return &Jobs[i].Load;', '(Jobs[i].Slot%2)==Slot)return &Jobs[i].Load;')
    s=patch(s,'FVector3f FWayfarerCargo::RackPosition(float T, bool Body) const {',"""
// Same cubic motion on both belts. The quay accepts a sealed pallet at
// the public scale. The private rack takes it only after the tines withdraw.
bool FWayfarerCargo::NextTrayReady() const{
    return LoadingHere()&&Jobs.Num()>1&&!Jobs[1].Outbound&&Jobs[1].Slot>=0;
}
int FWayfarerCargo::ScaleUnits(int k) const{
    if(CustomRig)return 0;
    if(const auto* tray=PackedTray(k)){
        if(FMath::IsNearlyEqual(DispatchRow(k),FaceRow,.001f))return tray->Units;
    }
    for(int i=Received.Num()-1;i>=0;--i){
        if((Received[i].Position.Z>0.f?0:1)!=k)continue;
        if(FMath::IsNearlyEqual(InfeedRow(i),FaceRow,.001f))return Received[i].Bay.Units;
    }
    return 0;
}
float FWayfarerCargo::SpurRow(float time){
    return FMath::Lerp(27.5f,FaceRow,Smooth((time-.38f)/2.6f));
}
float FWayfarerCargo::DispatchRow(int k) const{
    if(Returning&&NextTrayReady()&&(Jobs[1].Slot%2)==k)return SpurRow(ReturnClock);
    if(!LoadingHere()||Returning||CarrierVisible||(Jobs[0].Slot%2)!=k)return 27.5f;
    return StagedAhead?FaceRow:SpurRow(Elapsed);
}
float FWayfarerCargo::InfeedRow(int k) const{
    const auto& Part=Received[k];
    if(CustomRig||!FMath::IsNearlyEqual(Part.Position.X,FaceRow,.001f))return Part.Position.X;
    int lane=0;
    for(int j=0;j<k;j++)
        if(Received[j].Position.Z*Part.Position.Z>0.f && FMath::IsNearlyEqual(Received[j].Position.X,FaceRow,.001f))lane++;
    // Deepest first. The return cart runs on the centre track; at full
    // extension the guide end stays behind the pallet for .55 s.
    const float park=29.5f-2.f*FMath::Min(2,lane);
    return FMath::Lerp(FaceRow,park,Smooth((Part.BeltTime-.65f)/3.42f));
}
FVector3f FWayfarerCargo::RackPosition(float T, bool Body) const {""")
    s=patch(s,'    const float Row=Approaching?ReturnHead.X:LoadingHere()?27.5f:25.5f+2.f*(Slot/2);',"""    float Row=Approaching?ReturnHead.X:FaceRow;
    if(LoadingHere()&&T< -3.7f){
        if(Body)Row=FMath::Lerp(27.5f,FaceRow,Smooth((T+6.7f)/2.94f));
        else Row=FMath::Lerp(27.5f,FaceRow,Smooth((T+6.32f)/2.6f));
    }""")
    s=patch(s,'    if(Gripping){auto Home=Homes[Job.Slot]',"""    // Independent of the next job's clock. A short turn can end while
    // the belt is still feeding the previous crate into the warehouse.
    if(!CustomRig)for(int j=0;j<Received.Num();++j){
        auto& Box=Received[j];
        if(Box.BeltTime>=4.08f||!FMath::IsNearlyEqual(Box.Position.X,FaceRow,.001f))continue;
        const float Before=Box.BeltTime;
        auto A=Box.Position;A.X=InfeedRow(j);
        Box.BeltTime=FMath::Min(4.08f,Before+Dt);
        auto B=A;B.X=InfeedRow(j);
        if(A.X!=B.X&&Occupied(A,B,Crew)){
            Box.BeltTime=Before;
            // Do not let the vehicle/rear shutter outrun a blocked belt.
            for(int h=0;h<j;h++)Received[h].BeltTime=PriorBelt[h];
            Waiting=true;return;
        }
    }
    if(Gripping){auto Home=Homes[Job.Slot]""")
    s=patch(s,'    if(!CustomRig)for(int j=0;j<Received.Num();++j){',"""    TArray<float,TInlineAllocator<8>> PriorBelt;
    if(!CustomRig)for(auto& entry:Received)PriorBelt.Add(entry.BeltTime);
    if(!CustomRig)for(int j=0;j<Received.Num();++j){""")
    s=patch(s,'    const bool Reuse=Returning && HasReceivingDock() && Outbound && OnContractMove && Jobs[0].Outbound;',"""    StagedAhead=Returning && !Outbound && !Jobs[0].Outbound && LoadingHere() &&
        FMath::IsNearlyEqual(ReturnTail.X,FaceRow,.001f);
    const bool Reuse=StagedAhead||(Returning && HasReceivingDock() && Outbound && OnContractMove && Jobs[0].Outbound);""")
    s=patch(s,'Outbound && OnContractMove && HasReceivingDock() && Jobs.Num()>1 && Jobs[1].Outbound ? Base(ReturnEnd) : ParkPosition();}',
                '((Outbound && OnContractMove && HasReceivingDock() && Jobs.Num()>1 && Jobs[1].Outbound)||NextTrayReady()) ? Base(ReturnEnd) : ParkPosition();}')
    s=patch(s,'auto NextAt=At(NextTime),BaseAt=Base(NextTime);',"""if(HasReceivingDock())NextTime=Outbound?FMath::Max(ReceiptTime(),NextTime):FMath::Min(TripEnd(),NextTime);
    auto NextAt=At(NextTime),BaseAt=Base(NextTime);""")
    s=patch(s,'    if(Approaching||Returning){float NextClock=',"""    if(Returning&&NextTrayReady()&&Crew){
        const int k=Jobs[1].Slot%2;
        const FVector3f a(DispatchRow(k),-1.315f,k?-1.85f:1.85f);
        const FVector3f b(SpurRow(ReturnClock+Dt),a.Y,a.Z);
        if(a.X!=b.X && Occupied(a,b,Crew)){Waiting=true;return;}
    }
    if(Approaching||Returning){float NextClock=""")
    s=patch(s,'    for(int32 J=0;J<9;J++)if(T<=Times[J+1]||J==8)',"""    // Index in the bay while still elevated; take the weight before
    // releasing the fork. Unloading reverses the same vertical landing.
    if(T>=9.80f&&HasReceivingDock()){
        const float guide=Smooth((T-9.8f)/.858f);
        const float lower=.12f*Smooth((10.9f-T)/.242f);
        return FMath::Lerp(P[8],Home,guide)+FVector3f(0,lower,0);
    }
    for(int32 J=0;J<9;J++)if(T<=Times[J+1]||J==8)""")
    emit('Cargo',s)
    s=get('CargoPresentation')
    s=patch(s,'Model.Carrier.Index==k && PreparedKey[k]','(Model.Carrier.Index%2)==k && PreparedKey[k]')
    s=patch(s,'                    Holder->SetRelativeLocationAndRotation(FVector(k?-185.:185.,2750.,-131.5),FRotator(0.,k?90.:-90.,0.));\n                }',"""                }
                Staging[k]->SetRelativeLocationAndRotation(FVector(k?-185.:185.,Model.DispatchRow(k)*100.,-131.5),FRotator(0.,k?90.:-90.,0.));""")
    s=patch(s,'        Received.Add(C);}',"""        Received.Add(C);}
    if(Standard)for(int i=0;i<Received.Num();i++){
        auto q=Model.Received[i].Position;
        if(!FMath::IsNearlyEqual(q.X,FWayfarerCargo::FaceRow,.001f))continue;
        q.X=Model.InfeedRow(i);
        if(Received[i])Received[i]->SetRelativeLocation(Unity(q));
    }""")
    emit('CargoPresentation',s)
    s=get('ClientHUD')
    for a,b in [('ReceivingFeed?19.8f:20.8f','ReceivingFeed?13.65f:14.35f'),('Prime?2750.:','Prime?1750.:'),('FVector(-176.*Cross,2458.,218.)','FVector(-375.*Cross,1290.,324.)'),('Row-2240.)/320.','Row-1390.)/310.'),('Row,2010.,2950.','Row,1530.,2475.'),('Receiving?74.f:','Receiving?68.f:')]:
        s=patch(s,a,b)
    emit('ClientHUD',s)
    s=get('HoldPlan298.h')
    a=s.index('    const float Pos=FMath::Clamp(Cargo.RoverPosition.X')
    b=s.index('    Line(Column,Stop[0]',a)
    s=s[:a]+s[a:b].replace('25.5f','FWayfarerCargo::FaceRow').replace('Cargo.FinalReturn()?FMath::Clamp','Moving?FMath::Clamp')+s[b:]
    emit('HoldPlan298.h',s)
