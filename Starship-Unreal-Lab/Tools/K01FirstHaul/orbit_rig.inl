// A second camera is only available in the disposable station comparison client.
        // No pawn, ship, port transform or player settings are changed.
        else if(Op==TEXT("overview")&&Runtime->Stations && G.Seated&&!G.External&&
              G.Flight.State.Dock==TEXT("relay")&&(Arg==TEXT("pier")||Arg==TEXT("aside")||Arg==TEXT("eye")||Arg==TEXT("below")||Arg==TEXT("side")||Arg==TEXT("close")||Arg==TEXT("back")||Arg==TEXT("pilot"))){
            if(auto* Base=Runtime->Stations->Resolve(TEXT("world/relay/FreightHangar"))){
                if(Arg==TEXT("pilot")){
                    PC->SetViewTarget(Pawn);FirstHaulAck=Op;
                }else{
                    const auto T=Base->GetComponentTransform();
                    const FVector Offset=Arg==TEXT("pier")?FVector(77.,-17.6,9.):Arg==TEXT("aside")?FVector(87.,-29.8,1.4):Arg==TEXT("eye")?FVector(116.,-1.3,6.2):Arg==TEXT("below")?FVector(504,-523,-284):
                      Arg==TEXT("side")?FVector(-265,-615,275):Arg==TEXT("back")?FVector(-648,381,-162):FVector(202,-186,-93);
                    const FVector Focus=Arg==TEXT("pier")?FVector(49.,-19.3,8.):Arg==TEXT("aside")?FVector(49.,-10.,9.):Arg==TEXT("eye")?FVector(49.,0.,8.):Arg==TEXT("close")?FVector(-36.,4.,-2.):FVector(-114.,-14.,24.);
                    const FVector From=T.TransformPosition(Offset*100.);
                    const FVector To=T.TransformPosition(Focus*100.);
                    auto* EyeCam=Runtime->GetWorld()->SpawnActor<ACameraActor>(From,(To-From).Rotation());
                    if(EyeCam){
                        EyeCam->GetCameraComponent()->SetFieldOfView(Arg==TEXT("pier")?33.f:Arg==TEXT("aside")?66.f:Arg==TEXT("eye")?61.f:72.f);
                        EyeCam->GetCameraComponent()->SetConstraintAspectRatio(false);
                        PC->SetViewTarget(EyeCam);FirstHaulAck=Op;
                    }
                }
            }
        }
