    Map VerifyPatch387(){
        using namespace WFPursuit;
        auto& R=*Runtime;const auto Before=Json(R.Game->Session.Data());const bool Started=R.Game->Started;
        R.Game->Started=false;R.StartPursuitPractice(TEXT("patch"));Rebuild();
        auto& P=R.PursuitPractice.GetValue();auto& J=P.Patch.GetValue();auto& E=P.Run.TwinDrive.GetValue();
        bool Absent=!AuditButtons.Contains(TEXT("patch:dispatch"))&&!AuditButtons.Contains(TEXT("patch:take"));
        E.FirstShot=EResult::HullHit;E.Port=.3884;RefreshStructure();
        const bool Hit=AuditButtons.Contains(TEXT("patch:dispatch"))&&PatchPrimary387.Num()==1&&PatchPrimary387[0]==TEXT("practice:balance");
        const auto BuildsBefore=Builds;
        for(int I=0;I<120;++I){P.Elapsed+=.001;P.Run.Hauler.Velocity.X+=.001;RefreshStructure();}
        const bool Stable=Builds==BuildsBefore;
        J.Stage=EPatchStage::EnRoute;J.CrewBlocked=true;RefreshStructure();
        P.Elapsed+=.49;RefreshStructure();bool Debounced=!PatchBlocked387;
        P.Elapsed+=.011;RefreshStructure();Debounced&=PatchBlocked387;
        J.CrewBlocked=false;RefreshStructure();Debounced&=!PatchBlocked387;
        J.CrewBlocked=true;RefreshStructure();P.Elapsed+=.3;RefreshStructure();P.Paused=true;RefreshStructure();
        for(int I=0;I<90;++I)RefreshStructure();Debounced&=!PatchBlocked387;
        P.Paused=false;P.Elapsed+=.21;RefreshStructure();Debounced&=PatchBlocked387;
        P.Elapsed=0;RefreshStructure();Debounced&=!PatchBlocked387;
        J.Stage=EPatchStage::Permission;J.CrewBlocked=false;J.RepairKits=0;E.Balanced=true;RefreshStructure();
        const auto NoKit=AuditButtons.FindRef(TEXT("patch:authorize")).Pin();
        const bool NoKitSafe=NoKit&&!NoKit->IsEnabled()&&AuditButtons.Contains(TEXT("practice:patch"))&&PatchPrimary387.Num()==1;
        P.Paused=true;RefreshStructure();const auto PausedTake=AuditButtons.FindRef(TEXT("patch:take")).Pin();
        const bool PausedSafe=PausedTake&&!PausedTake->IsEnabled()&&AuditButtons.Contains(TEXT("practice:back"))&&PatchPrimary387.Num()==1;
        P.Run.Result=EResult::MissedGate;RefreshStructure();
        const bool ResultSafe=!AuditButtons.Contains(TEXT("patch:authorize"))&&!AuditButtons.Contains(TEXT("patch:take"))&&
            !AuditButtons.Contains(TEXT("practice:pause"))&&AuditButtons.Contains(TEXT("practice:patch"))&&PatchPrimary387.Num()==1;
        R.EndPursuitPractice();R.Game->Started=Started;Rebuild();
        const bool Preserved=Before==Json(R.Game->Session.Data());
        return Make({{"passed",Absent&&Hit&&Stable&&Debounced&&NoKitSafe&&PausedSafe&&ResultSafe&&Preserved},
            {"absentControlsNotRegistered",Absent},{"singlePrimary",Hit},{"numericUpdatesWithoutRebuild",Stable},
            {"simulationTimeDebounce",Debounced},{"emptyKitGuard",NoKitSafe},{"pauseGuard",PausedSafe},
            {"resultPrecedence",ResultSafe},{"campaignPreserved",Preserved}});
    }
