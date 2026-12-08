    Map VerifyMotion388(){
        using namespace WFPursuit;
        auto& R=*Runtime;const auto Before=Json(R.Game->Session.Data());const bool Started=R.Game->Started,Reduced=Motion->Reduced;
        R.Game->Started=false;SetReducedMotion(false,false);R.StartPursuitPractice(TEXT("patch"));Rebuild();
        auto& P=R.PursuitPractice.GetValue();auto& J=P.Patch.GetValue();auto& E=P.Run.TwinDrive.GetValue();
        auto Left=[&](Cue C){return DrillMotion->Tracks[int(C)].TimeLeft;};
        bool First=!DrillMotion->Active;
        E.FirstShot=EResult::HullHit;E.Port=.3884;RefreshStructure();
        bool Hit=FMath::IsNearlyEqual(Left(Cue::DrillStage),.18f)&&FMath::IsNearlyEqual(Left(Cue::DrillReady),.16f);
        const auto Count=Builds;TickBenchMotion(.04f);TickDrill388(.04f);RefreshStructure();
        bool Separate=Motion->Active==false&&Left(Cue::DrillStage)>.13f&&Builds==Count;
        const float Previous=DrillMotion->Progress(Cue::DrillStage);
        J.Stage=EPatchStage::EnRoute;E.Balanced=true;RefreshStructure();
        bool Reentry=FMath::IsNearlyEqual(DrillMotion->Progress(Cue::DrillStage),Previous);
        TickDrill388(.181f);bool End=Left(Cue::DrillStage)==0&&Left(Cue::DrillReady)==0;
        J.Stage=EPatchStage::Permission;RefreshStructure();bool Arrival=Left(Cue::DrillStage)>0&&Left(Cue::DrillReady)>0;
        P.Paused=true;RefreshStructure();bool Pause=!DrillMotion->Active;
        J.Stage=EPatchStage::Isolated;P.Paused=false;RefreshStructure();Pause&=!DrillMotion->Active;
        J.Stage=EPatchStage::Bypassing;RefreshStructure();J.ConsoleView=true;RefreshStructure();bool View=!DrillMotion->Active;
        J.Stage=EPatchStage::Limited;RefreshStructure();DrillSize388+=FVector2D(1,0);TickDrill388(.001f);bool Resize=!DrillMotion->Active;
        SetReducedMotion(true,false);J.Stage=EPatchStage::Permission;RefreshStructure();bool Reduce=!DrillMotion->Active&&DrillMotion->Reduced;
        SetReducedMotion(false,false);J.Stage=EPatchStage::Isolating;RefreshStructure();P.Elapsed=-1;TickDrill388(0);RefreshStructure();bool Restart=!DrillMotion->Active;
        P.Run.Result=EResult::Patrol;RefreshStructure();bool Result=!DrillMotion->Active;
        bool PaintOnly=true;
        for(Cue C:{Cue::DrillStage,Cue::DrillReady})for(const auto& Ref:DrillMotion->Tracks[int(C)].Targets)if(auto W=Ref.Pin())
            PaintOnly&=W->GetRenderOpacity()==1&&!W->GetRenderTransform().IsSet()&&W->GetVisibility()==EVisibility::SelfHitTestInvisible;
        R.EndPursuitPractice();R.Game->Started=Started;SetReducedMotion(Reduced,false);Rebuild();
        const bool Preserved=Before==Json(R.Game->Session.Data());
        return Make({{"passed",First&&Hit&&Separate&&Reentry&&End&&Arrival&&Pause&&View&&Resize&&Reduce&&Restart&&Result&&PaintOnly&&Preserved},
            {"initialQuiet",First},{"hitTwoCues",Hit},{"independentPlayer",Separate},{"continuousReentry",Reentry},{"boundedDuration",End},
            {"arrival",Arrival},{"pauseResumeNoReplay",Pause},{"viewStops",View},{"resizeStops",Resize},{"reduced",Reduce},
            {"restartStops",Restart},{"resultStops",Result},{"paintOnly",PaintOnly},{"campaignPreserved",Preserved}});
    }
