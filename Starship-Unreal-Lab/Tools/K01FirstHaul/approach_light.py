"""The first-journey outer gates. Never reinterpret a previously saved path."""

def install(read,write,unit,patch,version):
    span=unit('port_span.inl')+'\n'
    file='WayfarerSessionStellar.cpp'
    write(file,patch(read(file),'Plan.Route.ExitSeconds==2.?7:6',
        'Plan.Route.ExitSeconds==2.?(Plan.OuterGate&&Plan.Smooth->Pieces.Num()==3?8:7):6'))
    file='WayfarerStellarTransit.cpp'
    write(file,patch(read(file),'P.Smooth->RecordRules==7','P.Smooth->RecordRules>=7'))
    file='WayfarerFlightPath.cpp'
    s=read(file)
    k='#include "WayfarerFlightPath.h"\n'
    s=patch(s,k,k+span)
    s=patch(s,'P.RecordRules==7?Cruise+','P.RecordRules>=7?Cruise+')
    s=patch(s,'Rolling=P.RecordRules==7&&','Rolling=P.RecordRules>=7&&')
    k='P.RecordRules==7?"rolling-arrival-1":'
    s=patch(s,k,'P.RecordRules==8?"sightline-transfer-1":'+k)
    k='&&!Equal(Get(D,"rules"),V(7).Data)'
    s=patch(s,k,k+k.replace('V(7)','V(8)'))
    s=patch(s,'if(P.RecordRules==7&&Legacy.Route.ExitSeconds!=2.)return false;',
             '''if(P.RecordRules>=7&&Legacy.Route.ExitSeconds!=2.)return false;
    if(P.RecordRules==8&&(!Legacy.OuterGate||P.Pieces.Num()!=3))return false;''')
    k='}else R=Read(*Found,t);\n        R.Phase='
    s=patch(s,k,''' }else if(P.RecordRules==8 && Found==&P.Pieces[1]){
            // Only this outer-gate leg is a single straight, rest-to-rest segment.
            // Keep the same orientation, swept line, passage time and boundaries.
            R=Read(*Found,t);
            const auto Delta=Found->P[5]-Found->P[0];
            const double H=Found->Seconds;
            const auto B=FPortSpan::Read(t,H,Delta.Size());
            R.Position=Found->Origin+Found->P[0]+Delta*B.Fraction;
            R.Velocity=Delta*(B.Rate/H);
            R.Acceleration=Delta*(B.Slope/(H*H));
        '''+k)
    write(file,s)
    file='WayfarerTransitPresentation.cpp'
    k='#include "WayfarerTransitPresentation.h"\n'
    s=patch(read(file),k,k+'#include "WayfarerFlightPath.h"\n'+span)
    s=patch(s,'if(S.Smooth.IsValid())Rate=S.Speed*P.Route.CruiseSeconds/Span.Size();',
        '''if(S.Smooth.IsValid()){
                    Rate=S.Speed*P.Route.CruiseSeconds/Span.Size();
                    if(P.Smooth && P.Smooth->RecordRules==8)
                        Rate*=1.875/FPortSpan::Peak(P.Route.CruiseSeconds,Span.Size());
                }''')
    write(file,s)

    # The optical frame is shared by the outer hulls only. Admission, local
    # sweep geometry, signs, service lights and the allocated lock are unchanged.
    file='WayfarerNearStations.h'
    s=read(file)
    k='    void ScheduleArrival(const FString& Id);'
    s=patch(s,k,k+'\n    void Sight(const FString& Id,const FTransform& Pose);')
    k='    UPROPERTY() TObjectPtr<USceneComponent> ParentFrame;'
    write(file,patch(s,k,k+'\n    UPROPERTY() TObjectPtr<USceneComponent> SkylineRoot;\n    FString OpticalPort;'))
    file='WayfarerNearStations.cpp'
    s=read(file)
    k='    ParentFrame=Frame;Groups=MoveTemp(Pending);return true;'
    s=patch(s,k,'''    SkylineRoot=NewObject<USceneComponent>(GetOwner());
    GetOwner()->AddInstanceComponent(SkylineRoot);
    SkylineRoot->SetupAttachment(Frame);
    SkylineRoot->SetMobility(EComponentMobility::Movable);
    SkylineRoot->RegisterComponent();
    if(!SkylineRoot->IsRegistered()){SkylineRoot->DestroyComponent();SkylineRoot=nullptr;return false;}
'''+k)
    for name in ['dawn','cropArc','relayEquipment']:
        k='WFBerth::'+name+'(*CastChecked<AWayfarerWorld>(GetOwner()),ParentFrame,'
        s=patch(s,k,k.replace('ParentFrame','SkylineRoot'))
    k='void UWayfarerNearStations::Context(const FString& Id,bool Enabled)'
    s=patch(s,k,'''void UWayfarerNearStations::Sight(const FString& Id,const FTransform& Pose)
{
    if(!SkylineRoot||!ParentFrame||(Id.IsEmpty()&&OpticalPort.IsEmpty()))return;
    OpticalPort=Id;
    const auto ToFlight=Id.IsEmpty()?FTransform::Identity:Pose.GetRelativeTransform(ParentFrame->GetRelativeTransform());
    SkylineRoot->SetRelativeTransform(ToFlight,false,nullptr,ETeleportType::TeleportPhysics);
}
'''+k)
    k='Groups.Reset();ParentFrame=nullptr;'
    s=patch(s,k,'Groups.Reset();OpticalPort.Empty();if(SkylineRoot){SkylineRoot->DestroyComponent();SkylineRoot=nullptr;}ParentFrame=nullptr;')
    i=s.index('    for(int32 i=0;i<G.Insulation.Num();++i)if(auto* C=')
    j=s.index('    if(auto W=G.Sign.Get())',i)
    s=s[:i]+'''    const bool Sighted=(On&&G.Near)||(!ActiveEnabled&&OpticalPort==G.Id&&G.Ready&&G.Failure.IsEmpty());
'''+s[i:j].replace('!On||!G.Near','!Sighted').replace('On&&G.Near','Sighted')+s[j:]
    k='const bool Open=ActiveEnabled&&ActiveId==G.Id&&G.Ready&&G.Near&&G.Failure.IsEmpty();'
    s=patch(s,k,'const bool Open=((ActiveEnabled&&ActiveId==G.Id&&G.Near)||(!ActiveEnabled&&OpticalPort==G.Id))&&G.Ready&&G.Failure.IsEmpty();')
    k='}else if(Now-G.LastRequested>5){Release(G);continue;}'
    s=patch(s,k,'}else if(!Enabled&&G.Id==OpticalPort){Request(G);'+k)
    write(file,s)
    file='WayfarerWorldStellar.cpp'
    k='#include "WayfarerNearStations.h"\n'
    s=patch(read(file),k,k+'#include "WayfarerFlightPath.h"\n#include "WayfarerSmoothFlight.h"\n')
    k='    if(NearStations)NearStations->Update(SpacePresentation.LocalContext,'
    s=patch(s,k,'''    if(NearStations){
        FString Ahead;FTransform Pose=FTransform::Identity;
        if(SpacePresentation.Valid&&SpacePresentation.LocalContext.IsEmpty()&&Game.Flight.State.StellarTransfer){
            WFTransit::FPlan Path;WFTransit::FState Motion;
            if(Game.StellarSample(Path,Motion)&&Path.Smooth&&Path.Smooth->RecordRules==8){
                // No screen-space pinning or surrogate station. Use exactly the
                // same basis and inverse flight pose as the two terminal scenes.
                for(const FString* Id:{&Path.Route.Origin,&Path.Route.Destination}){
                    const auto* Place=WFStellar::Find(*Id);
                    if(!Place)continue;
                    const auto Local=Place->Frame.ToLocal(SpacePresentation.ShipSystemMetres);
                    if(Local.SizeSquared()>1200000.*1200000.)continue;
                    const auto Here=Local+FVector3d(FWayfarerFlight::Port(*Id));
                    const auto Inv=WFSmoothFlight::Rotation(Path,Motion,*Id).Inverse();
                    const FVector Pos=FVector(-Here.Z,Here.X,Here.Y)*100.;
                    Pose=FTransform(Inv,Inv.RotateVector(-Pos));Ahead=*Id;break;
                }
            }
        }
        NearStations->Sight(Ahead,Pose);
    }
'''+k)
    write(file,s)
    file='WayfarerWorldReference.cpp'
    k='FMath::Clamp(P.BackgroundDepthCm,CelestialDepthCm,1.e11)'
    write(file,patch(read(file),k,'FMath::Clamp(P.BackgroundDepthCm,Scene.QuantumPassesMatter?1.25e8:CelestialDepthCm,1.e11)'))
