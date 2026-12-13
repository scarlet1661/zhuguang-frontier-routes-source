// A second camera is only available in the disposable station comparison client.
        // No pawn, ship, port transform or player settings are changed.
#if defined(WAYFARER_HAS_PIER_SWEEP)
        else if(Op==TEXT("proofPier")&&Runtime->Stations&&G.Seated&&!G.External&&G.Flight.State.Dock==TEXT("relay")){
            if(auto* Base=Runtime->Stations->Resolve(TEXT("world/relay/FreightHangar"))){
                if(auto* Berths=Runtime->Stations->NearStationsCandidate()){
                    const FTransform T=Base->GetComponentTransform();
                    const FQuat Tilt=FRotator(5.15,-13.7,-6.5).Quaternion();
                    const FVector Foot(14.,-122.,2.);
                    auto AtArm=[&](FVector Local){return T.TransformPosition((Foot+Tilt.RotateVector(Local-Foot))*100.);};
                    const FVector Upper=AtArm({117.,-92.,43.}),Lower=AtArm({117.,-92.,-8.});
                    const FVector A=T.TransformPosition({29000.,0.,0.}),B=T.TransformPosition({5500.,0.,0.});
                    // Only query the live geometry. Never change the pose, camera or rig.
                    const FVector H(1300.,650.,400.);
                    auto Free=[&](FVector P0,FVector P1){
                        return Berths->PierClear(TEXT("relay"),P0,P1,T.GetRotation(),H);
                    };
                    FirstHaulAck=FString::Printf(TEXT("sweep%d%d%d%d%d"),int(Free(Upper,Lower)),int(Free(Lower,Upper)),
                        int(Free(A,B)),int(Free(B,A)),int(Free(A,A)));
                    if(FirstHaulAck==TEXT("sweep00111"))FirstHaulAck=Op;
                }
            }
        }
#endif
        else if(Op==TEXT("overview")&&Runtime->Stations && G.Seated&&!G.External&&
              (G.Flight.State.Dock==TEXT("relay")||G.Flight.State.Dock==TEXT("meadow")||G.Flight.State.Dock==TEXT("haven"))&&(Arg==TEXT("wideLock")||Arg==TEXT("shuttle")||Arg==TEXT("track")||Arg==TEXT("ground")||Arg==TEXT("walk")||Arg==TEXT("shelf")||Arg==TEXT("crosswalk")||Arg==TEXT("portico")||Arg==TEXT("doorpost")||Arg==TEXT("corridor")||
                      Arg==TEXT("west")||Arg==TEXT("plaza")||Arg==TEXT("harbour")||Arg==TEXT("loft")||Arg==TEXT("east")||Arg==TEXT("under")||Arg==TEXT("watch")||Arg==TEXT("craneway")||Arg==TEXT("after")||Arg==TEXT("roof")||Arg==TEXT("support")||Arg==TEXT("observer")||Arg==TEXT("skyline")||Arg==TEXT("pier")||Arg==TEXT("aside")||Arg==TEXT("eye")||Arg==TEXT("below")||Arg==TEXT("side")||Arg==TEXT("close")||Arg==TEXT("back")||Arg==TEXT("arm")||Arg==TEXT("pit")||Arg==TEXT("trolley")||Arg==TEXT("pilot"))){
            if(auto* Base=Runtime->Stations->Resolve(TEXT("world/")+G.Flight.State.Dock+TEXT("/FreightHangar"))){
                if(Arg==TEXT("pilot")){
                    PC->SetViewTarget(Pawn);FirstHaulAck=Op;
                }else{
                    const auto T=Base->GetComponentTransform();
                    const FVector Offset=
                      Arg==TEXT("wideLock")?FVector(-31,-14,6):Arg==TEXT("shuttle")?FVector(20,14,2):Arg==TEXT("track")?FVector(19,-14,9.2):Arg==TEXT("ground")?FVector(10,8,0):Arg==TEXT("walk")?FVector(-17,-8,0.1):Arg==TEXT("shelf")?FVector(0.12,24.6,2.39):Arg==TEXT("crosswalk")?FVector(41.7,8,0.1):Arg==TEXT("portico")?FVector(0,-1,6.6):Arg==TEXT("doorpost")?FVector(-37,13,1):Arg==TEXT("corridor")?FVector(-0.3,7.5,0.22):
                      Arg==TEXT("west")?FVector(13,-293,90):Arg==TEXT("plaza")?FVector(156,3,25):Arg==TEXT("harbour")?FVector(-592,-431,233):Arg==TEXT("loft")?FVector(240,190,818):Arg==TEXT("east")?FVector(417,-201,48):Arg==TEXT("under")?FVector(202,-512,-506):
                      Arg==TEXT("arm")?FVector(93,-24,8.):Arg==TEXT("pit")?FVector(187.,-55.,31.):Arg==TEXT("trolley")?FVector(126.,-61.,19.):Arg==TEXT("watch")?FVector(84,26,10.2):Arg==TEXT("craneway")?FVector(112,108,64):Arg==TEXT("after")?FVector(-150,108,-62):Arg==TEXT("roof")?FVector(14,27,202):Arg==TEXT("support")?FVector(172,-68,42):Arg==TEXT("observer")?FVector(660,335,19):Arg==TEXT("skyline")?FVector(-430,536,558):Arg==TEXT("pier")?FVector(77.,-17.6,9.):Arg==TEXT("aside")?FVector(87.,-29.8,1.4):Arg==TEXT("eye")?FVector(116.,-1.3,6.2):Arg==TEXT("below")?FVector(504,-523,-284):
                      Arg==TEXT("side")?FVector(-265,-615,275):Arg==TEXT("back")?FVector(-648,381,-162):FVector(202,-186,-93);
                    const FVector Focus=
                      Arg==TEXT("wideLock")?FVector(2,2,1):Arg==TEXT("shuttle")?FVector(-6,-18,4.3):Arg==TEXT("track")?FVector(-5,18,3):Arg==TEXT("ground")?FVector(-7,6,1.2):Arg==TEXT("walk")?FVector(-6,20,3.5):Arg==TEXT("shelf")?FVector(0,28.15,-0.1):Arg==TEXT("crosswalk")?FVector(-5,-4,3):Arg==TEXT("portico")?FVector(0,20,5):Arg==TEXT("doorpost")?FVector(45,-6,4):Arg==TEXT("corridor")?FVector(0,-20,2):
                      Arg==TEXT("west")?FVector(149,-62,0):Arg==TEXT("plaza")?FVector(160,138,80):Arg==TEXT("harbour")?FVector(209,42,25):Arg==TEXT("loft")?FVector(210,62,-18):Arg==TEXT("east")?FVector(110,135,36):Arg==TEXT("under")?FVector(204,81,-35):
                      Arg==TEXT("arm")?FVector(110,-92,18.):Arg==TEXT("pit")?FVector(165.,-92.,23.):Arg==TEXT("trolley")?FVector(136.,-92.,21.):Arg==TEXT("watch")?FVector(49,23,8.4):Arg==TEXT("craneway")?FVector(8,19,9):Arg==TEXT("after")?FVector(1,16,1):Arg==TEXT("roof")?FVector(0,6,0):Arg==TEXT("support")?FVector(12,-40,6):Arg==TEXT("observer")?FVector(-120,0,139):Arg==TEXT("skyline")?FVector(-64,12,82):Arg==TEXT("pier")?FVector(49.,-19.3,8.):Arg==TEXT("aside")?FVector(49.,-10.,9.):Arg==TEXT("eye")?FVector(49.,0.,8.):Arg==TEXT("close")?FVector(-36.,4.,-2.):FVector(-114.,-14.,24.);
                    const FVector From=T.TransformPosition(Offset*100.);
                    const FVector To=T.TransformPosition(Focus*100.);
                    auto* EyeCam=Runtime->GetWorld()->SpawnActor<ACameraActor>(From,(To-From).Rotation());
                    if(EyeCam){
                        EyeCam->GetCameraComponent()->SetFieldOfView(
                      Arg==TEXT("wideLock")?69.f:Arg==TEXT("shuttle")?77.f:Arg==TEXT("track")?70.f:Arg==TEXT("ground")?77.f:Arg==TEXT("walk")?75.f:Arg==TEXT("shelf")?88.f:Arg==TEXT("crosswalk")?58.f:Arg==TEXT("portico")?70.f:Arg==TEXT("doorpost")?74.f:Arg==TEXT("corridor")?84.f:
                      Arg==TEXT("west")?68.f:Arg==TEXT("plaza")?85.f:Arg==TEXT("harbour")?66.f:Arg==TEXT("loft")?67.f:Arg==TEXT("east")?56.f:Arg==TEXT("under")?63.f:
                      Arg==TEXT("arm")?78.f:Arg==TEXT("trolley")?45.f:Arg==TEXT("watch")?37.f:Arg==TEXT("craneway")?61.f:Arg==TEXT("after")?64.f:Arg==TEXT("roof")?59.f:Arg==TEXT("support")?57.f:Arg==TEXT("observer")?57.f:Arg==TEXT("skyline")?61.f:Arg==TEXT("pier")?33.f:Arg==TEXT("aside")?66.f:Arg==TEXT("eye")?61.f:72.f);
                        EyeCam->GetCameraComponent()->SetConstraintAspectRatio(false);
                        PC->SetViewTarget(EyeCam);FirstHaulAck=Op;
                    }
                }
            }
        }
