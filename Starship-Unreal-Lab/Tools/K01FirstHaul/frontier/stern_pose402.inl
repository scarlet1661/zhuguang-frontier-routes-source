        else if(Op==TEXT("stern401") && Runtime->Cabin && G.Seated && !G.External &&
                !G.Blocked() && G.Panel.IsEmpty() && FParse::Param(FCommandLine::Get(),TEXT("FirstHaulStern401")) && !WFLane::QuayBoard()){
            auto& Nav401=G.Flight;
            if(Arg==TEXT("loss") || Arg==TEXT("recover")){
                if(auto* Lens401=Runtime->Cabin->FindComponentByClass<USceneCaptureComponent2D>()){
                    Lens401->SetVisibility(Arg==TEXT("recover"));
                    FirstHaulAck=Op;
                }
            }else{
                struct Test401 { const TCHAR* Label; float Stop,Y,Yaw; };
                const Test401 Pos401[]={
                    {TEXT("port"),7.f,-1.32f,0.f}, {TEXT("mid"),7.f,0.f,0.f},
                    {TEXT("starboard"),7.f,1.32f,0.f}, {TEXT("yaw"),7.f,.52f,10.f},
                    {TEXT("touch"),.15f,0.f,0.f}, {TEXT("door"),56.f,0.f,0.f},
                    {TEXT("out"),89.f,0.f,180.f}, {TEXT("over"),7.f,2.1f,0.f},
                    {TEXT("drift"),18.f,-2.f,30.f}, {TEXT("away"),18.f,2.f,30.f},
                    {TEXT("slide"),18.f,-2.f,0.f}
                };
                for(const auto& Probe401:Pos401)if(Arg==Probe401.Label){
                    Nav401.State={};
                    Nav401.State.Dock.Empty();
                    Nav401.State.SceneContext=Nav401.Destination=TEXT("haven");
                    Nav401.OriginPort=TEXT("relay");Nav401.Leg=TEXT("arrive");
                    Nav401.Speed=0;
                    Nav401.Cruise=Nav401.Docking=false;Nav401.SuspendManual();
                    Nav401.State.Position=FWayfarerFlight::Port(TEXT("haven"))+
                        FVector3f(Probe401.Y,0.f,-Probe401.Stop);
                    Nav401.State.Yaw=-FMath::DegreesToRadians(Probe401.Yaw);
                    FirstHaulObserver::Strafe402=Arg==TEXT("away")?-.25f:
                        (Arg==TEXT("drift")||Arg==TEXT("slide"))?.25f:0.f;
                    FirstHaulAck=Op;
                    break;
                }
            }
        }
