    Map VerifyPracticePresentation392(){
        using namespace WFPursuit;
        namespace View=WFPracticePresentation;
        auto& R=*Runtime;
        const auto Saved=Json(R.Game->Session.Data());
        const bool Started=R.Game->Started,Paused=R.Game->Paused;
        // Exercises are entered from the title menu, never from an active voyage.
        R.Game->Started=false;R.Game->Paused=true;
        bool Phases=true,Guards=true,Readouts=true,Fallback=true,Replay=true,Invalid=true;
        int PhaseCases=0,GuardCases=0,FallbackCases=0,ReplayFrames=0;
        List NativeRows;
        const TArray<FString> Commands={TEXT("practice:balance"),TEXT("practice:fullthrust"),TEXT("practice:turnaft"),TEXT("practice:turnside")};
        const TArray<EResult> Results={EResult::Pursuing,EResult::LostContact,EResult::Patrol,EResult::Intercepted,
            EResult::HullHit,EResult::ClearPass,EResult::ShotBlocked,EResult::ShieldStop,EResult::MissedGate};
        for(const FString Profile:{TEXT("light"),TEXT("shield"),TEXT("limp")}){
            R.StartPursuitPractice(Profile);
            if(!R.PursuitPractice.IsSet()){
                R.Game->Started=Started;R.Game->Paused=Paused;Rebuild();
                return Make({{"passed",false},{"error",FString(TEXT("Native exercise entry rejected"))},{"profile",Profile}});
            }
            auto& P=R.PursuitPractice.GetValue();
            for(const auto Result:Results)for(const bool IsPaused:{false,true}){
                P=FPractice(Profile);P.Run.Result=Result;P.Paused=IsPaused;
                const auto S=View::Read(P);
                const auto Expected=Result!=EResult::Pursuing?View::EPhase::Result:IsPaused?View::EPhase::Paused:View::EPhase::Running;
                Phases&=S.Supported()&&S.Profile==Profile&&S.Result==Result&&S.Phase==Expected&&S.RestartCommand==TEXT("practice:")+Profile;
                Phases&=S.Actions.Num()==(Profile==TEXT("light")?0:2);
                ++PhaseCases;
                for(const auto& CommandId:Commands){
                    P=FPractice(Profile);P.Run.Result=Result;P.Paused=IsPaused;
                    const bool WantsBalance=CommandId==TEXT("practice:balance"),WantsSide=CommandId==TEXT("practice:turnside");
                    if(P.Run.TwinDrive.IsSet())P.Run.TwinDrive->Balanced=!WantsBalance;
                    P.Broadside=!WantsSide;
                    const auto Before=View::Read(P);
                    const bool Balanced=P.Run.TwinDrive.IsSet()&&P.Run.TwinDrive->Balanced,Broadside=P.Broadside;
                    R.Execute(CommandId);
                    const bool Changed=(P.Run.TwinDrive.IsSet()&&P.Run.TwinDrive->Balanced!=Balanced)||P.Broadside!=Broadside;
                    Guards&=Changed==Before.ActionEnabled(CommandId);
                    Guards&=P.Run.Result==Result&&P.Paused==IsPaused;
                    ++GuardCases;
                }
            }
            P=FPractice(Profile);P.Run.Hauler.Velocity=FVector(80,60,0);
            auto S=View::Read(P);
            Readouts&=FMath::IsNearlyEqual(S.SpeedMps,100.,1.e-8)&&!S.ActionEnabled(TEXT("practice:unknown"));
            if(Profile==TEXT("light"))Readouts&=!S.Propulsion.IsSet()&&!S.Shield.IsSet();
            if(Profile==TEXT("shield")){
                P.Run.Protection.Charge=0.;P.Run.Protection.Plate=EPlate::Stern;
                P.Run.Protection.PlateIntegrity=.37;P.Run.Protection.Through=.18;
                S=View::Read(P);
                Readouts&=S.Shield.IsSet()&&!S.Propulsion.IsSet()&&S.Shield->Charge==0.&&
                    S.Shield->Plate==EPlate::Stern&&S.Shield->PlateIntegrity==.37&&S.Shield->Through==.18;
            }
            if(Profile==TEXT("limp")){
                for(const auto Capacities:{FVector2D(.4,1.),FVector2D(0.,1.),FVector2D(.7,.2)})for(bool Balance:{false,true}){
                    auto& E=P.Run.TwinDrive.GetValue();E.Port=Capacities.X;E.Starboard=Capacities.Y;E.Balanced=Balance;
                    S=View::Read(P);const auto& D=S.Propulsion.GetValue();
                    Readouts&=!S.Shield.IsSet()&&D.PortCapacity==E.Port&&D.StarboardCapacity==E.Starboard&&D.Balanced==Balance;
                    Readouts&=D.PortOutput==(Balance?FMath::Min(E.Port,E.Starboard):E.Port)&&D.StarboardOutput==(Balance?FMath::Min(E.Port,E.Starboard):E.Starboard);
                }
            }
            P=FPractice(Profile);S=View::Read(P);
            List Actions;for(const auto& A:S.Actions)Actions.Add(V(Make({{"command",A.Command},{"enabled",A.Enabled},{"selected",A.Selected}})).Data);
            NativeRows.Add(V(Make({{"profile",Profile},{"speedMps",S.SpeedMps},{"restart",S.RestartCommand},{"actions",Actions}})).Data);
            R.EndPursuitPractice();
        }
        for(const FString Profile:{TEXT("full"),TEXT("defend"),TEXT("incoming"),TEXT("damaged"),TEXT("patrol"),TEXT("reserve"),TEXT("escort"),TEXT("patch")}){
            const FPractice P(Profile);const auto S=View::Read(P);
            Fallback&=!S.Supported()&&S.Actions.IsEmpty()&&S.RestartCommand.IsEmpty();++FallbackCases;
        }
        {FPractice P(TEXT("limp"));P.Run.TwinDrive.Reset();Invalid&=!View::Read(P).Supported();}
        {FPractice P(TEXT("shield"));P.Run.Protection.Equipped=false;Invalid&=!View::Read(P).Supported();}
        {FPractice P(TEXT("light"));P.Patch.Emplace();Invalid&=!View::Read(P).Supported();}
        for(const FString Profile:{TEXT("light"),TEXT("shield"),TEXT("limp")}){
            FPractice WithRead(Profile),WithoutRead(Profile);
            for(int I=0;I<3000;++I){
                if(I==500)WithRead.Paused=WithoutRead.Paused=true;
                if(I==550)WithRead.Paused=WithoutRead.Paused=false;
                if(I==900)WithRead.Auto=WithoutRead.Auto=false;
                if(I==1000)WithRead.Auto=WithoutRead.Auto=true;
                const auto Before=View::Read(WithRead);(void)Before;
                const FVector3f Manual=I>=900&&I<1000?FVector3f(.7f,.2f,0):FVector3f::ZeroVector;
                WithRead.Advance(.02,Manual,0);WithoutRead.Advance(.02,Manual,0);
                const auto After=View::Read(WithRead);(void)After;
                Replay&=WithRead.Elapsed==WithoutRead.Elapsed&&WithRead.Remainder==WithoutRead.Remainder&&WithRead.ResultAge==WithoutRead.ResultAge&&
                    WithRead.Run.Result==WithoutRead.Run.Result&&WithRead.Run.Hauler.Position==WithoutRead.Run.Hauler.Position&&
                    WithRead.Run.Hauler.Velocity==WithoutRead.Run.Hauler.Velocity&&WithRead.Run.Raider.Position==WithoutRead.Run.Raider.Position&&
                    WithRead.Run.Protection.Charge==WithoutRead.Run.Protection.Charge&&WithRead.Run.Incoming.Fired==WithoutRead.Run.Incoming.Fired;
                if(WithRead.Run.TwinDrive.IsSet())Replay&=WithRead.Run.TwinDrive->Port==WithoutRead.Run.TwinDrive->Port&&
                    WithRead.Run.TwinDrive->Starboard==WithoutRead.Run.TwinDrive->Starboard;
                ++ReplayFrames;
            }
        }
        R.Game->Started=Started;R.Game->Paused=Paused;Rebuild();
        const bool Preserved=Saved==Json(R.Game->Session.Data());
        return Make({{"passed",Phases&&Guards&&Readouts&&Fallback&&Replay&&Invalid&&Preserved&&PhaseCases==54&&GuardCases==216&&FallbackCases==8&&ReplayFrames==9000},
            {"phasePrecedence",Phases},{"phaseCases",PhaseCases},{"executeGuardParity",Guards},{"guardCases",GuardCases},
            {"readoutsAndCapacityVsOutput",Readouts},{"legacyFallback",Fallback},{"fallbackProfiles",FallbackCases},{"malformedStateRejected",Invalid},
            {"readDoesNotAffectReplay",Replay},{"replaySteps",ReplayFrames},{"campaignPreserved",Preserved},{"nativeBindings",NativeRows}});
    }
