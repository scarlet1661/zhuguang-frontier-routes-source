    Map VerifyCompact393(){
        using namespace WFPursuit;
        auto& R=*Runtime;const auto Saved=Json(R.Game->Session.Data());const bool Started=R.Game->Started,Paused=R.Game->Paused;
        R.Game->Started=false;R.Game->Paused=true;
        bool Controls=true,Readonly=true,Stable=true,NoFocus=true,Readable=true,Entries=true;int Cases=0;
        const TArray<FString> Actions={TEXT("practice:balance"),TEXT("practice:fullthrust"),TEXT("practice:turnaft"),TEXT("practice:turnside")};
        for(const FString Profile:{TEXT("light"),TEXT("shield"),TEXT("limp")}){
            R.StartPursuitPractice(Profile);auto& P=R.PursuitPractice.GetValue();
            for(int Mode=0;Mode<4;++Mode){P=FPractice(Profile);P.Paused=Mode==1||Mode==3;P.Run.Result=Mode>=2?EResult::HullHit:EResult::Pursuing;RefreshStructure();
                int Found=0;for(const auto& A:Actions)if(auto W=AuditButtons.FindRef(A).Pin()){++Found;Controls&=W->IsEnabled()==(Mode==0);}
                Controls&=Found==((Profile!=TEXT("light")&&Mode<2)?1:0);
                Controls&=AuditButtons.Contains(TEXT("practice:back"))==(Mode>0);
                Controls&=AuditButtons.Contains(TEXT("practice:pause"))==(Mode<2);
                for(const auto& Pair:AuditButtons)if(Pair.Key.StartsWith(TEXT("practice:")))if(auto W=Pair.Value.Pin())NoFocus&=!W->SupportsKeyboardFocus();
                ++Cases;
            }
            P=FPractice(Profile);P.Paused=true;RefreshStructure();
            const TArray<FString> Wanted=Profile==TEXT("light")?TArray<FString>{TEXT("full"),TEXT("defend"),TEXT("incoming"),TEXT("shield"),TEXT("limp"),TEXT("damaged"),TEXT("patrol")}:
                Profile==TEXT("shield")?TArray<FString>{TEXT("reserve"),TEXT("light")}:TArray<FString>{TEXT("patch"),TEXT("escort"),TEXT("light")};
            for(const auto& Id:Wanted)Entries&=AuditButtons.Contains(TEXT("practice:")+Id);
            P.Paused=false;RefreshStructure();const int Before=Builds;
            for(int I=0;I<120;++I){P.Run.Hauler.Velocity.X+=.01;P.Run.Hauler.Position.X+=.01;RefreshStructure();}
            Stable&=Builds==Before;Readonly&=FMath::IsNearlyEqual(PracticeView393.SpeedMps,P.Run.Hauler.Velocity.Size(),1.e-8);
            if(Profile==TEXT("limp")){
                P.Run.TwinDrive->Port=.3884;P.Run.TwinDrive->FirstShot=EResult::HullHit;RefreshStructure();
                Readable&=PracticeStage393()==TEXT("左推进受损")&&PatchPrimary387.Num()==1&&PatchPrimary387[0]==TEXT("practice:balance");
                R.Execute(TEXT("practice:balance"));RefreshStructure();
                Readable&=PracticeDrive393(false)==TEXT("左推 39%")&&PracticeDrive393(true)==TEXT("右推 39%（配平）")&&AuditButtons.Contains(TEXT("practice:fullthrust"));
                R.Execute(TEXT("practice:fullthrust"));RefreshStructure();Readable&=PracticeDrive393(true)==TEXT("右推 100%");
                P.Run.TwinDrive->Port=1.;P.Run.Incoming.Fired=true;P.Run.TwinDrive->FirstShot=EResult::ClearPass;RefreshStructure();
                Readable&=PracticeStage393()!=TEXT("来弹");
            }
            if(Profile==TEXT("shield")){
                R.Execute(TEXT("practice:turnside"));RefreshStructure();Readable&=AuditButtons.Contains(TEXT("practice:turnaft"))&&PracticeStage393()==TEXT("转舷中");
                P.Run.Result=EResult::HullHit;P.Run.Protection.Plate=EPlate::Starboard;P.Run.Protection.Through=.1;P.Paused=true;RefreshStructure();
                Readable&=PracticeResult393()==TEXT("右舷装甲被击穿");
            }
            R.EndPursuitPractice();
        }
        R.Game->Started=Started;R.Game->Paused=Paused;Rebuild();const bool Preserved=Saved==Json(R.Game->Session.Data());
        return Make({{"passed",Controls&&Readonly&&Stable&&NoFocus&&Readable&&Entries&&Preserved},{"paneStates",Cases},{"controlsFollowPhase",Controls},
            {"liveReadouts",Readonly},{"numericNoRebuild",Stable},{"nonFocusable",NoFocus},{"stateMeaning",Readable},{"allOldEntriesReachable",Entries},{"campaignPreserved",Preserved}});
    }
