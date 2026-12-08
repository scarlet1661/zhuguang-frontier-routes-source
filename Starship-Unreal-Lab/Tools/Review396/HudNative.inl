public:
    Map VerifyVariants396(bool Inject=false){
        using namespace WFPursuit;using namespace WFPracticePresentation;
        auto& R=*Runtime;const FString Before=Json(R.Game->Session.Data());const bool Started=R.Game->Started,Paused=R.Game->Paused;
        R.Game->Started=false;R.Game->Paused=true;
        bool Fields=true,Guards=true,Controls=true,Stable=true,Entries=true,Readonly=true;int Cases=0;
        for(const FString Profile:{TEXT("light"),TEXT("full"),TEXT("damaged"),TEXT("patrol"),TEXT("defend"),TEXT("incoming"),TEXT("shield"),TEXT("reserve"),TEXT("limp"),TEXT("escort")}){
            R.StartPursuitPractice(Profile);if(!R.PursuitPractice.IsSet())return Make({{"passed",false}});
            auto& P=R.PursuitPractice.GetValue();
            for(int Mode=0;Mode<4;++Mode){
                P=FPractice(Profile);P.Paused=Mode==1||Mode==3;P.Run.Result=Mode>=2?EResult::HullHit:EResult::Pursuing;
                RefreshStructure();auto S=Read(P);Fields&=S.Supported()&&S.Profile==Profile&&S.Phase==(Mode>=2?EPhase::Result:Mode==1?EPhase::Paused:EPhase::Running);
                if(Profile==TEXT("damaged"))Fields&=!S.Propulsion.IsSet();
                if(Profile==TEXT("patrol"))Fields&=S.ZoneDistanceM.IsSet()&&FMath::Abs(S.ZoneDistanceM.GetValue()-((P.Run.Hauler.Position-P.Field.Patrol.GetValue()).Size()-P.Field.PatrolRadius))<1.e-8;
                if(Profile==TEXT("reserve"))Fields&=S.Shield.IsSet()&&FMath::IsNearlyEqual(S.Shield->Charge,.45);
                if(Inject&&Profile==TEXT("incoming")&&Mode==0)AuditButtons.FindRef(TEXT("practice:evade")).Pin()->SetEnabled(false);
                for(const auto& A:S.Actions){auto W=AuditButtons.FindRef(A.Command).Pin();
                    Controls&=Mode>=2?!W.IsValid():W.IsValid()?W->IsEnabled()==A.Enabled&&!W->SupportsKeyboardFocus():A.Command==TEXT("practice:balance")||A.Command==TEXT("practice:fullthrust")||A.Command==TEXT("practice:turnaft")||A.Command==TEXT("practice:turnside");
                    const auto Saved=P;bool Changed=false;
                    if(A.Command==TEXT("practice:permit")){R.Execute(A.Command);Changed=P.Run.Gun.Authorized!=Saved.Run.Gun.Authorized;}
                    else if(A.Command==TEXT("practice:evade")){R.Execute(A.Command);Changed=P.StrafeRemaining>0.;}
                    else if(A.Command==TEXT("practice:balance")||A.Command==TEXT("practice:fullthrust")){P.Run.TwinDrive->Balanced=A.Command==TEXT("practice:fullthrust");R.Execute(A.Command);Changed=P.Run.TwinDrive->Balanced==(A.Command==TEXT("practice:balance"));}
                    else {P.Broadside=A.Command==TEXT("practice:turnaft");R.Execute(A.Command);Changed=P.Broadside==(A.Command==TEXT("practice:turnside"));}
                    Guards&=Changed==A.Enabled;P=Saved;
                }
                ++Cases;
            }
            P=FPractice(Profile);RefreshStructure();const int Count=Builds;
            for(int I=0;I<30;++I){P.Run.Hauler.Velocity.X+=.01;P.Run.Hauler.Position.X+=.01;RefreshStructure();}
            Stable&=Builds==Count;Readonly&=FMath::IsNearlyEqual(PracticeView393.SpeedMps,P.Run.Hauler.Velocity.Size(),1.e-8);
            P.Paused=true;RefreshStructure();Entries&=AuditButtons.Contains(TEXT("practice:back"))&&AuditButtons.Contains(TEXT("practice:")+Profile);
            if(SnapshotPane(Profile)==EPane::Light){for(const FString Other:{TEXT("light"),TEXT("full"),TEXT("defend"),TEXT("incoming"),TEXT("shield"),TEXT("limp"),TEXT("damaged"),TEXT("patrol")})Entries&=AuditButtons.Contains(TEXT("practice:")+Other);}
            if(Profile==TEXT("reserve"))Entries&=AuditButtons.Contains(TEXT("practice:shield"));
            if(Profile==TEXT("escort"))Entries&=AuditButtons.Contains(TEXT("practice:limp"))&&AuditButtons.Contains(TEXT("practice:patch"));
            P.Paused=false;
            if(Profile==TEXT("incoming")){P.StrafeRemaining=2.;RefreshStructure();Controls&=!AuditButtons.FindRef(TEXT("practice:evade")).Pin()->IsEnabled();}
            if(Profile==TEXT("defend")){P.Run.Gun.Authorized=false;RefreshStructure();Fields&=PracticeStage393()==TEXT("停火");P.Run.Gun.Authorized=true;P.Run.Gun.Ammo=0;RefreshStructure();Fields&=PracticeStage393()==TEXT("弹药耗尽");}
            if(Profile==TEXT("escort")){P.Run.TwinDrive->FirstShot=EResult::ShieldStop;RefreshStructure();Fields&=PracticeStage393()==TEXT("艉盾截住来弹");}
            R.EndPursuitPractice();
        }
        R.Game->Started=Started;R.Game->Paused=Paused;Rebuild();const bool Preserved=Before==Json(R.Game->Session.Data());
        // A wrong enabled-state expectation must make the same oracle fail.
        return Make({{"passed",Fields&&Guards&&Controls&&Stable&&Entries&&Readonly&&Preserved},{"cases",Cases},{"fields",Fields},{"commandGuards",Guards},{"controls",Controls},{"numericNoRebuild",Stable},{"entries",Entries},{"readOnly",Readonly},{"campaignPreserved",Preserved}});
    }
    WFPracticePresentation::EPane SnapshotPane(const FString& Profile)const {return WFPracticePresentation::Read(WFPursuit::FPractice(Profile)).Pane;}
