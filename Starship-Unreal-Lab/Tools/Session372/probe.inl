// Test-host only: collect repeated real frames without altering production Slate layout.
Map Crew368(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0,Probe=0;static bool Applied=false,Pending=false;static List Images,FramesUI;
    static Map Loaded;static FString Name;
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"layoutFrames",FramesUI},{"finalState",Clone(G.Session.Data())},{"phase",Phase}});};
    auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
    auto Same=[](const Map& A0,const Map& B0){return Equal(V(A0).Data,V(B0).Data);};
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Job=[&](){return M(M(G.Session.Data(),"ship_drive"),"field_job");};
    auto Installs=[&](){int N0=0;for(const auto& E:A(M(G.Session.Data(),"economy"),"ledger"))N0+=S(E->AsObject(),"kind")==TEXT("kit_install");return N0;};
    auto Finished=[&](){return !WFDriveDamage::HasFieldJob(G.Session.Data())&&Installs()==1&&
        I(M(G.Session.Data(),"economy"),"repair_kits")==0&&I(G.Session.Data(),"credits")==919&&
        FMath::RoundToInt(N(M(M(G.Session.Data(),"ship_drive"),"starboard_drive"),"capacity")*100)==83;};
    auto Seat=[&](){Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        if(!Pilot.Seated)Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();return Pilot.Seated;};
    auto Console=[&](){
        if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);
        const auto Station=FWayfarerGameplay::Stations().FindChecked(TEXT("engineering"));
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(Station.X,Station.Y,Station.Z)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        G.Feet=Station;G.SetPresentationView(false,false);FVector Point;
        if(!R.Cabin->ScreenPoint(TEXT("engineering"),Point))return false;
        PC->SetControlRotation((Point-Pilot.GetPawnViewLocation()).Rotation());
        const bool OK=G.OpenPanel(TEXT("engineering"));R.RefreshInput();return OK;};
    auto Operate=[&](const TCHAR* Id){const int Index=WFView::Actions(G,G.Panel).IndexOfByKey(FString(Id));
        if(Index<0||Index>=5)return false;R.Execute(FString::Printf(TEXT("screen:%d"),Index+1));return G.Panel.IsEmpty();};
    if(!ActionsDone){
        Loaded=Clone(G.Session.Data());
        if(!Need(G.Session.Dock()==TEXT("haven")&&I(Loaded,"credits")==919,TEXT("session372 isolated continuation at haven")))return Result(false);
        if(Phase==107){FString Raw;
            if(!Need(FFileHelper::LoadFileToString(Raw,*(Directory/TEXT("crew368-state-106.json")))&&Same(Parse(Raw),Loaded),TEXT("session372 new process restores exact state")))return Result(false);
        }else if(!Need(WFDriveDamage::CrewAssigned(Loaded)&&S(Job(),"phase")==TEXT("isolate")&&Installs()==0,TEXT("session372 seed is MAIN369 authorized job")))return Result(false);
        if(!Need(Click(TEXT("title:resume")),TEXT("session372 actual resume action")))return Result(false);
        ActionsDone=true;return {};
    }
    if(!Applied){bool OK=true;
        if(Phase==107){Name=TEXT("player-completed-reopen-first");OK=Same(Loaded,G.Session.Data())&&Finished();}
        else if(Step==0){
            OK=Seat()&&Press(Pilot,EKeys::F3)&&Click(TEXT("维修"));
            for(int N0=0;N0<2600&&S(Job(),"phase")!=TEXT("bypass")&&OK;++N0)R.Simulate(.05f);
            OK=OK&&G.DriveCrewAtStation()&&S(Job(),"phase")==TEXT("bypass");
            Name=TEXT("takeover-console-12");
            OK=OK&&Console()&&Operate(TEXT("drive_takeover"))&&S(Job(),"actor")==TEXT("player")&&S(Job(),"phase")==TEXT("isolated")&&Console();
        }else if(Step==1){
            Name=TEXT("player-completion-failed");
            OK=Operate(TEXT("drive_bypass"));
            const auto Before=Clone(G.Session.Data());FString Disk,After;
            OK=OK&&S(Job(),"actor")==TEXT("player")&&S(Job(),"phase")==TEXT("bypass")&&FFileHelper::LoadFileToString(Disk,*R.Save->Path());
            HANDLE Lock=CreateFileW(*(R.Save->Path()+TEXT(".lock")),GENERIC_READ|GENERIC_WRITE,0,nullptr,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
            if(Lock!=INVALID_HANDLE_VALUE){for(int N0=0;N0<120&&!G.DrivePatchSaveFailed;++N0)R.Simulate(.05f);CloseHandle(Lock);}else OK=false;
            OK=OK&&G.DrivePatchSaveFailed&&Same(Before,G.Session.Data())&&I(M(G.Session.Data(),"economy"),"repair_kits")==1&&Installs()==0&&
                FFileHelper::LoadFileToString(After,*R.Save->Path())&&After==Disk;
            for(int N0=0;N0<20;++N0)R.Simulate(.05f);
            OK=OK&&G.DrivePatchSaveFailed&&Same(Before,G.Session.Data())&&Console()&&WFView::Actions(G,G.Panel).Contains(TEXT("drive_retry"));
        }else{
            Name=TEXT("player-completion-retried");OK=Operate(TEXT("drive_retry"))&&Finished()&&!G.DrivePatchSaveFailed;
            OK=OK&&Console()&&!WFView::Actions(G,G.Panel).Contains(TEXT("drive_retry"))&&!WFView::Actions(G,G.Panel).Contains(TEXT("drive_bypass"));
        }
        if(!Need(OK,*FString::Printf(TEXT("session372 real action %s"),*Name)))return Result(false);
        Applied=true;Warm=0;R.RefreshInput();return {};
    }
    if(Phase!=107)R.Simulate(1.f/30.f);
    R.Cabin->Apply(G,1.f/30.f,R.Ship->GetExtension());R.RefreshInput();
    FramesUI.Add(V(Make({{"step",Step},{"warm",Warm},{"probe",Probe},{"ui",HUD->AuditRepair()}})).Data);
    if(++Warm<12)return {};
    if(!Pending){Images.Add(V(Make({{"file",Name+TEXT(".png")},{"ui",HUD->AuditRepair()},{"state",Clone(G.Session.Data())},
        {"message",G.Message},{"notice",G.Flight.Notice},{"firstScreen",Phase==107},{"completionSaveFailed",G.DrivePatchSaveFailed},
        {"diagnostic",R.Cabin->Text(TEXT("engineering"))}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};}
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<200)return {};Need(false,TEXT("session372 capture timeout"));return Result(false);}
    Set(Images.Last()->AsObject(),"uiAfterScreenshot",HUD->AuditRepair());
    if(Phase==107||Step==2){
        if(!Need(G.PrepareExit()&&FFileHelper::SaveStringToFile(Json(G.Session.Data()),*(Directory/FString::Printf(TEXT("crew368-state-%d.json"),Phase))),TEXT("session372 completed checkpoint")))return Result(false);
        return Result(true);
    }
    if(Step==0&&Probe<2){++Probe;Name=Probe==1?TEXT("takeover-console-followup"):TEXT("takeover-console-settled");Warm=0;Pending=false;return {};}
    ++Step;Warm=0;Applied=Pending=false;return {};
}
