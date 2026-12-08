// Disposable north-hub fixture. All geometry is attached to the published station frame.
Map Console603(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot,bool=false)
{
    auto& G=*R.Game;
    auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD||!R.Cargo)return {};
    static TArray<UStaticMeshComponent*> Parts;
    static USceneComponent* Site=nullptr;
    static List Shots,Trips;
    static int Step=0,Warm=0;
    static bool Pending=false;
    static Map Initial;
    static FTransform OriginalPilot,OriginalCamera,OriginalCargo;
    static bool External=false,Ticking=false,Control=false;
    static float Fov=76;
    auto End=[&](bool Ok,FString Reason){
        for(auto* C:Parts)C->DestroyComponent();Parts.Reset();
        if(Site){
            R.Cargo->SetActorTransform(OriginalCargo);R.Cargo->Apply();
            Pilot.SetActorTransform(OriginalPilot,false,nullptr,ETeleportType::TeleportPhysics);
            Pilot.SetExternal(External);G.SetPresentationView(External,Pilot.Seated);
            Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->bUsePawnControlRotation=Control;
            Pilot.Camera->SetWorldTransform(OriginalCamera);Pilot.Camera->SetFieldOfView(Fov);
        }
        return Make({{"passed",Ok},{"reason",Reason},{"restored",Site&&Equal(V(Initial).Data,V(G.Session.Data()).Data)},{"samples",Shots},{"trips",Trips}});
    };
    if(!Site){
        if(!Check(TEXT("west door 658"),Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Flight.State.Dock==TEXT("outer_hub")))return End(false,TEXT("fixture"));
        for(TActorIterator<AWayfarerWorld> It(R.GetWorld());It;++It){
            TInlineComponentArray<UStaticMeshComponent*> Cs(*It);
            for(auto* C:Cs)if(C->ComponentHasTag(TEXT("outer_hub/006")))Site=C->GetAttachParent();
        }
        if(!Site)return End(false,TEXT("station root"));
        OriginalPilot=Pilot.GetActorTransform();OriginalCamera=Pilot.Camera->GetComponentTransform();OriginalCargo=R.Cargo->GetActorTransform();
        External=Pilot.External;Control=Pilot.Camera->bUsePawnControlRotation;Ticking=Pilot.IsActorTickEnabled();Fov=Pilot.Camera->FieldOfView;
        G.ClosePanel();Initial=Clone(G.Session.Data());Pilot.SetExternal(true);G.SetPresentationView(true,Pilot.Seated);
        Pilot.SetActorTickEnabled(false);Pilot.Camera->bUsePawnControlRotation=false;
        const TCHAR* Paths[]={TEXT("/Game/Inspection646/SM_W10_NeighbourHangar_Grey"),TEXT("/Game/Inspection648/SM_W10_NeighbourHangar_Gallery_Grey"),
                              TEXT("/Game/Inspection658/WestDoor/SM_W10_NeighbourHangar_Grey"),TEXT("/Game/Inspection658/WestDoor/SM_W10_NeighbourHangar_Gallery_Grey")};
        for(auto Path:Paths){
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,Path);if(!Mesh)return End(false,Path);
            auto* C=NewObject<UStaticMeshComponent>(Site->GetOwner());Site->GetOwner()->AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);
            C->SetupAttachment(Site);C->SetRelativeTransform(FTransform(FRotator(0,90,0),FVector(-14900,6000,-205)));
            C->SetStaticMesh(Mesh);C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetCanEverAffectNavigation(false);C->RegisterComponent();Parts.Add(C);
        }
    }
    const FTransform Frame=Site->GetComponentTransform();
    auto Pos=[&](FVector P){return Frame.TransformPosition(P);};
    if(Step<2){
        if(!Warm)for(int I=0;I<Parts.Num();++I){bool Visible=(I/2)==Step;Parts[I]->SetVisibility(Visible);Parts[I]->SetCastShadow(Visible);}
        FVector Eye=Pos(FVector(-10450,6500,-45)),Target=Pos(FVector(-14000,6500,140));
        Pilot.Camera->SetWorldLocationAndRotation(Eye,(Target-Eye).Rotation());Pilot.Camera->SetFieldOfView(76);
        PC->PlayerCameraManager->UpdateCamera(0);
        if(++Warm<120)return {};
        if(!Pending){
            auto* LP=PC->GetLocalPlayer();auto* VC=LP?LP->ViewportClient.Get():nullptr;
            if(!VC||!VC->Viewport)return End(false,TEXT("viewport"));
            FSceneViewFamilyContext Family(FSceneViewFamily::ConstructionValues(VC->Viewport,R.GetWorld()->Scene,VC->EngineShowFlags).SetRealtimeUpdate(true));
            FVector Actual;FRotator Rot;auto* View=LP->CalcSceneView(&Family,Actual,Rot,VC->Viewport);
            if(!View||!Actual.Equals(Eye,.05)||!Rot.Equals((Target-Eye).Rotation(),.01))return End(false,TEXT("camera"));
            FString File=Step?TEXT("bridge-after.png"):TEXT("bridge-before.png");
            const auto& PP=View->FinalPostProcessSettings;
            Shots.Add(V(Make({{"file",File},{"eye",Actual.ToString()},{"rot",Rot.ToString()},{"fov",Pilot.Camera->FieldOfView},
                {"exposure",Make({{"min",PP.AutoExposureMinBrightness},{"max",PP.AutoExposureMaxBrightness},{"bias",PP.AutoExposureBias}})},{"port",G.Flight.State.Dock}})).Data);
            ShotPath=Directory/File;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return Warm<440?Map():End(false,TEXT("photo"));
        ++Step;Warm=0;Pending=false;return {};
    }
    // Only two shells are queryable. Never enable the solid P0 wall or both versions together.
    for(int I=2;I<4;++I){
        auto* C=Parts[I];C->SetCollisionResponseToAllChannels(ECR_Ignore);C->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        C->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    }
    FCollisionQueryParams Q(SCENE_QUERY_STAT(WestDoor658),false,&Pilot);Q.AddIgnoredActor(R.Cargo);
    auto Sweep=[&](FVector A,FVector B,FCollisionShape Shape,FHitResult& Hit){
        return R.GetWorld()->SweepSingleByChannel(Hit,Pos(A),Pos(B),Frame.GetRotation(),ECC_Pawn,Shape,Q);
    };
    FHitResult Wall,Top;
    if(!Sweep(FVector(-10800,6220,-80),FVector(-11400,6220,-80),FCollisionShape::MakeSphere(5),Wall)||Wall.GetComponent()!=Parts[2])return End(false,TEXT("closed jamb control"));
    if(!Sweep(FVector(-11150,6500,145),FVector(-11150,6500,235),FCollisionShape::MakeSphere(5),Top)||Top.GetComponent()!=Parts[2])return End(false,TEXT("lintel control"));
    Pilot.SetExternal(false);Pilot.GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
    auto Walk=[&](FVector A,FVector B){
        const double Half=Pilot.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
        const int N=FMath::Max(1,FMath::CeilToInt(FVector::Distance(A,B)/18));
        for(int I=0;I<=N;++I){
            const FVector P=FMath::Lerp(A,B,double(I)/N);FHitResult Floor,Hit;
            if(!Sweep(P+FVector(0,0,25),P-FVector(0,0,25),FCollisionShape::MakeSphere(2),Floor)||Floor.ImpactNormal.Z<.7)return false;
            const FVector To=Floor.ImpactPoint+FVector(0,0,Half+2);
            Pilot.SetActorLocation(To,true,&Hit);if(!Pilot.GetActorLocation().Equals(To,1))return false;
        }
        return true;
    };
    FVector Bridge(-10450,6500,-205),Junction(-11302.5,6500,-205),North(-11302.5,6700,-205);
    for(bool Snow:{true,false}){
        Pilot.SetActorLocation(Pos(Bridge)+FVector(0,0,Pilot.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+2),false,nullptr,ETeleportType::TeleportPhysics);
        FVector Board(Snow?-12440:-12467.8,Snow?6799:6761,-205);
        if(!Walk(Bridge,Junction)||!Walk(Junction,North)||!Walk(North,Board))return End(false,TEXT("person stopped on bridge to boarding point"));
    }
    Pilot.SetActorLocation(OriginalPilot.GetLocation(),false,nullptr,ETeleportType::TeleportPhysics);
    R.Cargo->SetActorTransform(Frame);
    FVector Failure;FString Obstacle;int Wheels=0;
    auto Roll=[&](FVector A,FVector B){
        const int N=FMath::Max(1,FMath::CeilToInt(FVector::Distance(A,B)/15.));
        for(int I=0;I<=N;++I){
            FVector P=FMath::Lerp(A,B,double(I)/N);Failure=P;FHitResult Hit;
            FVector Next=FMath::Lerp(A,B,double(FMath::Min(I+1,N))/N);
            if(Sweep(P+FVector(0,0,78),Next+FVector(0,0,78),FCollisionShape::MakeBox(FVector(62.25,79.02,68)),Hit)){
                Obstacle=GetNameSafe(Hit.GetComponent());return false;
            }
            if(!R.Cargo->AuditWestRoll(P)||R.Cargo->WheelGapCm>2.5||FMath::Abs(P.Z+205)>5){Obstacle=FString::Printf(TEXT("wheel support z %.2f gap %.2f"),P.Z,R.Cargo->WheelGapCm);return false;}
            Wheels+=4;
        }return true;
    };
    for(bool Snow:{true,false}){
        TArray<FWayfarerCargoTrack> Tracks;
        /* TRACKS */
        for(int J=0;J<Tracks.Num();++J){
            const auto& Keys=Tracks[J].Keys;
            const FVector Origin(Snow?-12600:-12467.8,6000,Snow?55:-41.5);
            const FVector Slot=Origin+FVector(Keys[0].RoverCm);
            const FVector Aisle(Junction.X,5254,-205),Lane(Slot.X,5254,-205);
            if(!Roll(Bridge,Junction)||!Roll(Junction,Aisle)||!Roll(Aisle,Lane)||!Roll(Lane,Slot))
                return End(false,FString::Printf(TEXT("bridge to slot %d: %s %s"),J,*Failure.ToString(),*Obstacle));
            // The first route key is the same receipt point. Continue to the parked ship using its validated waypoints.
            for(int I=1;I<Keys.Num()&&Keys[I].Time<=0;++I)
                if(!Roll(Origin+FVector(Keys[I-1].RoverCm),Origin+FVector(Keys[I].RoverCm)))
                    return End(false,FString::Printf(TEXT("slot %d to ship: %s %s"),J,*Failure.ToString(),*Obstacle));
        }
        auto* Definition=WFVessel::Find(Snow?TEXT("snowowl_c03"):TEXT("kestrel_k01"),1,false);
        for(bool Outbound:{false,true}){
            auto Empty=Make({{"stage","available"},{"economy",Make()}}),Full=Clone(Empty);
            Set(Full,"stage","ready");Set(Full,"loaded",8);auto Before=Outbound?Full:Empty,After=Outbound?Empty:Full;
            FWayfarerCargo Model;Model.WestBay=true;Model.WestKestrel=!Snow;
            if(!Definition||!Model.ConfigureVessel(*Definition,32,Tracks,Before)||!Model.Enqueue(Before,After))return End(false,TEXT("cargo queue"));
            int Ticks=0;while(Model.Busy()&&++Ticks<90000)Model.Tick(.025f,true);
            int Units=0;
            if(Outbound){for(const auto& Received:Model.Received)Units+=Received.Bay.Units;}
            else{for(const auto& Bay:Model.Visible)Units+=Bay.Units;}
            if(Model.Busy()||Units!=32)return End(false,TEXT("cargo transfer"));
            Trips.Add(V(Make({{"snow",Snow},{"outbound",Outbound},{"units",Units},{"bays",Tracks.Num()},{"wheelContactsSoFar",Wheels}})).Data);
        }
    }
    return End(true,FString());
}
