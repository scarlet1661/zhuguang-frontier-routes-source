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
