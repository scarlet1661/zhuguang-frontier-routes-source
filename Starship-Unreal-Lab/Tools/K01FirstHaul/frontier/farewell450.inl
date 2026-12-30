    // Stock package close regression. No arbitrary commands, external paths
    // or observer required. Both opens go through the actual title and HUD.
    if(Phase==128){
        static int32 Step=0;
        static double At=0.;
        auto& G=*R.Game;
        auto* PC=Cast<APlayerController>(Person->Controller);
        auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
        if(Frames>1600){Check(TEXT("close case ready in time"),false);Finish(R);return;}
        if(!HUD||WFEntry::IsCovering())return;
        const auto D=G.Session.Data();
        const auto E=M(D,"economy");
        const bool Dock=G.Flight.State.Dock==TEXT("relay") && G.Session.Stage()==TEXT("loading") &&
            I(D,"credits")==1130 && I(D,"serial")==2 && S(D,"order_key")==TEXT("bulk") &&
            S(M(D,"contract_terms"),"instance")==TEXT("BR-002") && A(D,"paid").Num()==1 &&
            WFEconomy::Units(E)==0 && Person->Seated;
        const bool Dim=G.Flight.State.Dock==TEXT("haven") && G.Session.Stage()==TEXT("available") &&
            I(D,"credits")==3616 && I(D,"serial")==1 && WFEconomy::Units(E)==24 &&
            I(M(M(E,"hold"),"water"),"units")==24 && !Person->Seated;
        if(!(Dock||Dim)){Check(TEXT("wrong isolated exit case"),false);Finish(R);return;}
        if(Step==0){
            if(!Check(TEXT("ready and resumed from the real title"),!G.Started&&HUD->ClickAuditButton(TEXT("title:resume"))&&G.Started&&!G.Paused)){
                Finish(R);return;
            }
            Step=1;At=FPlatformTime::Seconds();return;
        }
        const double Now=FPlatformTime::Seconds();
        if(Now-At<.80)return;
        if(Dim&&Step<=2){
            PC->SetControlRotation(FRotator(-7.,Step==1?0.:180.,0.));
            ++Step;At=Now;return;
        }
        PC->PlayerCameraManager->UpdateCamera(0);
        const FRotator Facing=PC->GetControlRotation();
        if(Dim)Check(TEXT("walking in full hold, aft view"),FMath::Abs(FRotator::NormalizeAxis(Facing.Yaw-180.))<1.);
        const auto* Warm=IConsoleManager::Get().FindConsoleVariable(TEXT("r.PSOPrecache.GlobalShaders"));
        PresentationMetrics=Make({{"preload",Warm?Warm->GetInt():-9},{"seated",Person->Seated},{"look",Facing.ToString()},
            {"serial",I(D,"serial")},{"paid",A(D,"paid").Num()},{"port",G.Flight.State.Dock},{"order",S(D,"order_key")}});
        Check(TEXT("active player, stable checkpoint"),G.Started&&!G.Paused&&!G.ExitSaveFailed&&G.PrepareExit());
        Finish(R);return;
    }
