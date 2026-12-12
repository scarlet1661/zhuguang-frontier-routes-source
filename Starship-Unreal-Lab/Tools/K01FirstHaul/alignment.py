"""Keep the guide geometry in the port inertial frame, including on manual detours."""

def approach(read,write,unit,patch):
    f='WayfarerFlightPath.cpp'
    s=read(f)
    s=patch(s,'P.RecordRules==3?"rapid-inbound-1":','P.RecordRules==4?"port-braking-1":P.RecordRules==3?"rapid-inbound-1":')
    s=patch(s,'!Equal(Get(D,"rules"),V(3).Data))return false;', '!Equal(Get(D,"rules"),V(3).Data)&&!Equal(Get(D,"rules"),V(4).Data))return false;')
    s=patch(s,'P.RecordRules==3 && !(Legacy.RapidQuantum','P.RecordRules>=3 && !(Legacy.RapidQuantum')
    s=patch(s,'R=Read(*Found,FMath::Clamp((T-Found->Begin)/Found->Seconds,0.,1.));','''const double t=FMath::Clamp((T-Found->Begin)/Found->Seconds,0.,1.);
        if(P.RecordRules==4 && Found==&P.Pieces.Last()){
            // The last 50 km leg has zero end velocity and acceleration. Change the
            // clock, not the curve, so the clearance check and both joins still hold.
            // Decrease the time scale toward the gate: more time for the pilot to
            // recognise a destination, without extending the transfer or a hold.
            constexpr double k=.655;
            const double rate=1.+k*(1.-2.*t);
            R=Read(*Found,t+k*t*(1.-t));
            R.Acceleration=R.Acceleration*(rate*rate)-R.Velocity*(2.*k/Found->Seconds);
            R.Velocity*=rate;
        }else R=Read(*Found,t);''')
    write(f,s)
    f='WayfarerSessionStellar.cpp'
    s=patch(read(f),'Plan.Smooth->RecordRules=3;','Plan.Smooth->RecordRules=4;')
    write(f,patch(s,'Plan.Smooth->RecordRules==3 ? UE_PI','Plan.Smooth->RecordRules>=3 ? UE_PI'))
    f='WayfarerSmoothFlight.cpp'
    write(f,patch(read(f),'const bool Inbound=P.Smooth->RecordRules==3;','const bool Inbound=P.Smooth->RecordRules>=3;'))
    f='WayfarerFlightVisuals.h'
    write(f,patch(read(f),'UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Lane;', '''UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Lane;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ApproachBeacons;'''))
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'Lane.Add(C);LaneMaterials.Add(D);','''Lane.Add(C);LaneMaterials.Add(D);
        // Sparse far-field markers retain their original angular core; the
        // unlit silhouette and the solar paddles now use the port's real buoy.
        auto Body=Part(*this,Buoys[1]->GetStaticMesh());if(!Body)return false;
        for(int J=0;J<Body->GetNumMaterials();++J){
            auto M=Mat(Body->GetStaticMesh()->GetStaticMaterials()[J].MaterialSlotName.ToString());
            if(!M)return false;
            auto Cap=UMaterialInstanceDynamic::Create(M,this);
            Cap->SetVectorParameterValue(TEXT("Tint"),(I&1)?FLinearColor(1,.62,.18):FLinearColor(.25,.85,.8));
            Cap->SetScalarParameterValue(TEXT("Intensity"),2.f);
            Body->SetMaterial(J,Cap);
        }
        Body->SetVisibility(false);ApproachBeacons.Add(Body);''')
    s=patch(s,'for(auto C:Lane)C->SetHiddenInGame(Hidden);','for(auto C:Lane)C->SetHiddenInGame(Hidden);for(auto C:ApproachBeacons)C->SetHiddenInGame(Hidden);')
    s=patch(s,'uint64 VisibleLane=0;', '''const FQuat PortOrientation=R.Game->NavigationRotation().Inverse();
    uint64 VisibleLane=0;''')
    s=patch(s,'const double CardScale=FMath::Clamp(350./CmPerPx,5.,13.)*CmPerPx/400.;','''const double CardScale=FMath::Clamp(350./CmPerPx,3.5,10.)*CmPerPx/400.;
        auto Marker=ApproachBeacons[Light.Slot];
        auto Bounds=Marker->GetStaticMesh()->GetBounds();
        const double MarkerSize=880./FMath::Max(Bounds.BoxExtent.GetMax(),1.);
        const FVector Lamp=FVector(Bounds.Origin)+FVector(0,0,Bounds.BoxExtent.Z*.90);
        Marker->SetWorldTransform(FTransform(PortOrientation,Pos-PortOrientation.RotateVector(Lamp*MarkerSize),FVector(MarkerSize)));
        Marker->SetVisibility(true);''')
    s=patch(s,'&&Lane[I]->IsVisible())Lane[I]->SetVisibility(false);','&&Lane[I]->IsVisible()){Lane[I]->SetVisibility(false);ApproachBeacons[I]->SetVisibility(false);}')
    write(f,s)

def power(read,write,unit,patch):
    f='WayfarerNearStations.h'
    write(f,patch(read(f),'TWeakObjectPtr<UWidgetComponent> Sign;', '''TWeakObjectPtr<UWidgetComponent> Sign;
        TArray<TWeakObjectPtr<class UPrimitiveComponent>> Insulation;'''))
    f='WayfarerNearStations.cpp'
    s=patch(read(f),'using namespace WFData;','''using namespace WFData;
namespace WFBerth {
    UPrimitiveComponent* plant(AWayfarerWorld&,USceneComponent*,int);
    UPrimitiveComponent* relayEquipment(AWayfarerWorld&,USceneComponent*);
}''')
    s=patch(s,'G.Ready=true;','''if(G.Id==TEXT("meadow")){
        for(int i=0;i<2;i++){
            auto Panel=WFBerth::plant(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,i);
            if(!Panel){G.Failure=TEXT("collector_setup");return;}
            G.Insulation.Add(Panel);
        }
    }
    if(G.Id==TEXT("relay")){
        auto Panel=WFBerth::relayEquipment(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame);
        if(!Panel){G.Failure=TEXT("relay_setup");return;}
        G.Insulation.Add(Panel);
    }
    G.Ready=true;''')
    s=patch(s,'if(auto W=G.Sign.Get()){W->SetVisibility', '''for(auto P:G.Insulation)if(auto C=P.Get()){C->SetVisibility(On&&G.Near);C->SetHiddenInGame(!On||!G.Near);}
    if(auto W=G.Sign.Get()){W->SetVisibility''')
    s=patch(s,'G.Pieces.Reset();','''G.Pieces.Reset();
    for(auto P:G.Insulation)if(auto C=P.Get())C->DestroyComponent();G.Insulation.Reset();''')
    write(f,s)
    f='WayfarerSurfaceArt.cpp'
    s=patch(read(f),'GreenhousePhase=Phase;','ReportFarm(Phase);GreenhousePhase=Phase;')
    write(f,s)
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'auto Body=Part(*this,Buoys[1]->GetStaticMesh());','auto Body=Part(*this,Buoys[0]->GetStaticMesh());')
    s=patch(s,'auto Cap=UMaterialInstanceDynamic::Create(M,this);','''const bool Reflect=M->GetName()==TEXT("M_MK_Reflector");
            if(Reflect)M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/World269Ready/Materials/M_W02_Opaque.M_W02_Opaque"));
            if(!M)return false;
            auto Cap=UMaterialInstanceDynamic::Create(M,this);
            if(Reflect)Cap->SetVectorParameterValue(TEXT("Emission"),(I&1)?FLinearColor(1.14f,.61f,.197f):FLinearColor(.26f,.782f,.77f));''')
    write(f,s)

def continuity(read,write,unit,patch):
    """Carry autopilot momentum across both frame changes on the express freight legs."""
    f='WayfarerFlight.h'
    write(f,patch(read(f),'bool Cruise=false,Docking=false,','bool ExpressPilot=false;\n    bool Cruise=false,Docking=false,'))
    f='WayfarerGameplay.cpp'
    s=patch(read(f),'Flight.Tick(Delta,BoardingStowed,Manual,External||Seated,Vertical,Lateral,RollKey,BodyControl);',
        '''Flight.ExpressPilot=Session.RapidQuantumCandidate&&In(Flight.OriginPort,{"haven","relay","meadow"})&&
        In(Flight.Destination,{"haven","relay","meadow"});
    Flight.Tick(Delta,BoardingStowed,Manual,External||Seated,Vertical,Lateral,RollKey,BodyControl);''')
    write(f,patch(s,'Flight.Speed=0;Flight.SuspendManual();','if(!RapidExit||!Flight.ExpressPilot)Flight.Speed=0;Flight.SuspendManual();'))
    f='WayfarerFlight.cpp'
    s=patch(read(f),'constexpr float Acceleration=20.f;','const float Acceleration=Cruise&&ExpressPilot&&Leg==TEXT("depart")?7.2f:20.f;')
    s=patch(s,'Throttle=FMath::Min(Throttle,PropulsionLimit);',
        '''if(Cruise && ExpressPilot && Leg==TEXT("depart"))Throttle=FMath::Min(Throttle,120.f/4.5f);
    Throttle=FMath::Min(Throttle,PropulsionLimit);''')
    s=patch(s,'if(FVector3f::DotProduct(Forward(),Offset/Length)>.97f)Throttle=',
        '''if(ExpressPilot&&Leg==TEXT("arrive")&&Length>125.f&&FVector3f::DotProduct(Forward(),Offset/Length)>.97f)
                Throttle=FMath::Min(32.f,FMath::Sqrt((Length-125.f)*5.1f+556.f));
            else if(FVector3f::DotProduct(Forward(),Offset/Length)>.97f)Throttle=''')
    s=patch(s,'if(Leg==TEXT("arrive")&&Distance()<132&&Speed<1){',
        '''if(Leg==TEXT("arrive")&&((Distance()<132&&Speed<1)||
                (ExpressPilot&&Distance()<=125.4f&&Distance()>121.f&&Speed<=24.f&&Speed>1.f&&
                 FMath::Abs(AngleDelta(State.Yaw,UE_PI))<.02f&&FMath::Abs(State.Pitch)<.02f))){
            // Hand the current velocity to the docking solver at the outer marker.
            ''')
    write(f,s)
    f='WayfarerFlightPath.cpp'
    s=patch(read(f),'P.RecordRules==4?"port-braking-1":','P.RecordRules==5?"port-momentum-1":P.RecordRules==4?"port-braking-1":')
    s=patch(s,'!Equal(Get(D,"rules"),V(4).Data))return false;',
        '!Equal(Get(D,"rules"),V(4).Data)&&!Equal(Get(D,"rules"),V(5).Data))return false;')
    s=patch(s,'if(P.RecordRules==4 && Found==&P.Pieces.Last()){','if(P.RecordRules>=4 && Found==&P.Pieces.Last()){')
    s=patch(s,'R.Velocity*=rate;','''R.Velocity*=rate;
            if(P.RecordRules==5){
                // Both constituent curves are monotone on the same clear straight
                // segment. Match 32 m/s at the 300 m marker with zero
                // longitudinal acceleration. No change to the cruise clock.
                const FVector3d D=Found->P[5]-Found->P[0];
                const double H=Found->Seconds,w=32.*H/(2.*D.Size());
                const FVector3d Pos=Found->Origin+Found->P[0]+D*(t*t*t*(2.-t));
                R.Position+=(Pos-R.Position)*w;
                R.Velocity=R.Velocity*(1.-w)+D*(w*t*t*(6.-4.*t)/H);
                R.Acceleration=R.Acceleration*(1.-w)+D*(w*12.*t*(1.-t)/(H*H));
            }
        }else if(P.RecordRules==5 && Found==&P.Pieces[0]){
            // The swept 60 m escape is traversed in 4.5 s, starting at 2D/H,
            // easing down to rest for the existing charge and turn in open space.
            const FVector3d D=Found->P[5]-Found->P[0];
            const double H=Found->Seconds;
            R=Read(*Found,t);
            R.Position=Found->Origin+Found->P[0]+D*(t*(2.-2.*t*t+t*t*t));
            R.Velocity=D*((2.-6.*t*t+4.*t*t*t)/H);
            R.Acceleration=D*((12.*t*t-12.*t)/(H*H));''')
    write(f,s)
    f='WayfarerSessionStellar.cpp'
    s=patch(read(f),'Plan.Smooth->RecordRules=4;','''{
        Plan.Smooth->RecordRules=4;
        if(FMath::Abs(Speed-120./4.5)<.01){
            Plan.Smooth->RecordRules=5;
            Step.Smooth->Velocity=WFFlightPath::Sample(*Plan.Smooth,0.).Velocity;
            Step.Speed=Step.Smooth->Velocity.Size();
        }
    }''')
    write(f,s)
    f='WayfarerSmoothFlight.cpp'
    s=patch(read(f),'const auto V0=Q.Velocity*Rate(C);',
        'const auto V0=(P.Smooth->RecordRules==5 && S.Elapsed==P.Duration())?FVector3d::ZeroVector:Q.Velocity*Rate(C);')
    write(f,s)
    f='WayfarerGameplayStellar.cpp'
    s=patch(read(f),'if(!Flight.StartJourney(true,false))StellarFailure();',
        '''const bool ForwardCapture=P.Smooth&&P.Smooth->RecordRules==5&&From.Smooth&&From.Smooth->Mode==WFSmoothFlight::EMode::Auto;
        if(ForwardCapture)Flight.Speed=FMath::Min(32.f,Flight.PropulsionLimit);
        if(!Flight.StartJourney(true,false))StellarFailure();''')
    write(f,s)
def collimation(read,write,unit,patch):
    f='WayfarerFlightVisuals.cpp'
    # Neither light is a cockpit fixture. The old map's scenery fill is
    # another parallel sun and currently casts a shadow locked to the ship.
    s=patch(read(f),'if(!MineCavern||!Scene.Valid||!Location)RestoreCavernFill();','''const bool Coherent=MineCavern||Scene.FrameId==TEXT("haven")||
        Scene.FrameId==TEXT("relay")||Scene.FrameId==TEXT("meadow")||Scene.FrameId==TEXT("agri_surface");
    if(!Coherent||!Scene.Valid||!Location)RestoreCavernFill();''')
    s=patch(s,'if(MineCavern&&CavernFill.IsValid()','if(Coherent&&CavernFill.IsValid()')
    write(f,s)

def ranges(read,write,patch):
    # Retain W01's catalogue, its inertial orientation and atmospheric extinction.
    # Use the compact, subpixel W01 direction lookup instead of the painted pinpoints.
    f='WayfarerWorldReference.cpp'
    write(f,patch(read(f),'/Game/World279/Materials/M_InertialStars.M_InertialStars',
                           '/Game/FirstHaulSky/M_W01_Angular.M_W01_Angular'))
    f='WayfarerFlightSpace.cpp'
    s=patch(read(f),'constexpr double HalfDiagonal=212.13203435596426;', '''const bool Haul=Port->Id==TEXT("haven")||Port->Id==TEXT("relay")||Port->Id==TEXT("meadow");
                constexpr double HalfDiagonal=212.13203435596426;''')
    s=patch(s,'const auto Fixed=Port->Frame.ToSystem(FVector3d(Left?-HalfDiagonal:HalfDiagonal,(J&2)?-HalfDiagonal:HalfDiagonal,-1300.-I*1000.));',
              '''// Keep the original 300 m cylinder free; lower one pair on
                        // each third section towards the pilots' lateral sightlines.
                        const bool Sector=Haul && I%3==0 && J<2;
                        const double H=Sector?65.:HalfDiagonal;
                        const double Radius=Sector?FMath::Sqrt(300.*300.-H*H):HalfDiagonal;
                        const auto Fixed=Port->Frame.ToSystem(FVector3d(Left?-Radius:Radius,(J&2)?-H:H,-1300.-I*1000.));''')
    write(f,s)
    f='WayfarerFlightVisuals.h'
    write(f,patch(read(f),'>> ApproachBeacons;', '''>> ApproachBeacons;
    UPROPERTY() TArray<TObjectPtr<class UPrimitiveComponent>> RangeVanes;'''))
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'using namespace WFData;', '''using namespace WFData;
namespace WFBerth {UPrimitiveComponent* dayboard(AActor&,bool);}''')
    s=patch(s,'ApproachBeacons.Add(Body);','''ApproachBeacons.Add(Body);
            if(I%12<2){
                auto* Vane=WFBerth::dayboard(*this,(I&1)!=0);
                if(!Vane)return false;
                RangeVanes.Add(Vane);
            }''')
    s=patch(s,'for(auto C:ApproachBeacons)C->SetHiddenInGame(Hidden);','for(auto C:ApproachBeacons)C->SetHiddenInGame(Hidden);for(auto C:RangeVanes)C->SetHiddenInGame(Hidden);')
    s=patch(s,'uint64 VisibleLane=0;','''uint64 VisibleLane=0;
    const bool Sleeve=S0.LocalContext==TEXT("haven")||S0.LocalContext==TEXT("relay")||S0.LocalContext==TEXT("meadow");''')
    s=patch(s,'Marker->SetVisibility(true);','''Marker->SetVisibility(true);
        if(Sleeve&&Light.Slot%12<2){
            auto* Vane=RangeVanes[(Light.Slot/12)*2+(Light.Slot&1)].Get();
            Vane->SetWorldLocationAndRotation(Pos,PortOrientation);
        }''')
    s=patch(s,'WFFreightPursuit::FState Pursuit;','''for(int i=0;i<RangeVanes.Num();++i){
        int k=(i/2)*12+(i&1);
        RangeVanes[i]->SetVisibility(Sleeve&&(VisibleLane&(uint64(1)<<k))!=0);
    }
    WFFreightPursuit::FState Pursuit;''')
    s=patch(s,'for(auto C:Lane)if(C->IsVisible())C->SetVisibility(false);','''for(auto C:Lane)if(C->IsVisible())C->SetVisibility(false);
    for(auto C:ApproachBeacons)C->SetVisibility(false);
    for(auto C:RangeVanes)C->SetVisibility(false);''')
    write(f,s)
