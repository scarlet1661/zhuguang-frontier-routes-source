// Inserted only in the isolated Shipping A/B copies of Crew368, after HUD lookup.
if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerRobotDispatch722"))){
    static int TickIndex=0,SendTick=0,ArrivedTick=0;
    static uint64 DispatchFrame=0;
    static double LastEntry=0,ClickMs=0,SimulationMs=0,IntervalMs=0;
    static FVector StartFeet;
    static List Preceding,Samples;
    const double Entry=FPlatformTime::Seconds();
    const double Interval=LastEntry>0?(Entry-LastEntry)*1000.:0;
    LastEntry=Entry;
    ++TickIndex;
    auto End=[&](bool OK,const TCHAR* Reason){return Make({
        {"passed",OK},{"reason",FString(Reason)},{"normalEntry",G.Started},{"arrived",G.DriveCrewAtStation()},
        {"dispatchFrameMs",IntervalMs},{"clickMs",ClickMs},{"dispatchSimulationMs",SimulationMs},
        {"precedingFrameMs",Preceding},{"arrivalTicks",ArrivedTick-SendTick},
        {"feet",R.Engineer?R.Engineer->Feet().ToString():FString()},{"samples",Samples}});};
    if(TickIndex==1){
        if(!HUD->ClickAuditButton(TEXT("title:resume"))||G.Session.Dock()!=TEXT("haven")||
           !WFEngineer::Employed(G.Session.Data())||WFDriveDamage::CrewAssigned(G.Session.Data()))
            return End(false,TEXT("expected hired idle engineer in independent haven save"));
        Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        if(!Pilot.Seated)Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();
        if(!Pilot.Seated)return End(false,TEXT("seat"));
    }
    if(TickIndex==12 && !(Press(Pilot,EKeys::F3)&&HUD->ClickAuditButton(TEXT("维修"))))
        return End(false,TEXT("F3 repair panel"));
    if(TickIndex>=30&&TickIndex<=59)Preceding.Add(V(Interval).Data);
    if(TickIndex==60){
        if(!R.Engineer)return End(false,TEXT("missing worker"));
        StartFeet=R.Engineer->Feet();DispatchFrame=GFrameCounter;SendTick=TickIndex;
        const double Start=FPlatformTime::Seconds();
        const bool OK=HUD->ClickAuditButton(TEXT("drive_send_starboard"));
        ClickMs=(FPlatformTime::Seconds()-Start)*1000.;
        if(!OK||!WFDriveDamage::CrewAssigned(G.Session.Data())||G.DriveCrewAtStation())
            return End(false,TEXT("real F3 dispatch did not start from standby"));
    }
    if(TickIndex==61){
        if(GFrameCounter!=DispatchFrame+1)return End(false,TEXT("nonconsecutive engine frames"));
        IntervalMs=Interval;
    }
    const double Start=FPlatformTime::Seconds();
    R.Simulate(1.f/30.f);
    if(TickIndex==60)SimulationMs=(FPlatformTime::Seconds()-Start)*1000.;
    R.Cabin->Apply(G,1.f/30.f,R.Ship->GetExtension());R.RefreshInput();
    if(SendTick && !ArrivedTick && G.DriveCrewAtStation()){
        if(!R.Engineer||FVector::Dist2D(StartFeet,R.Engineer->Feet())<=100.||
           !HUD->AuditRepair().IsValid())return End(false,TEXT("station without physical travel"));
        ArrivedTick=TickIndex;
    }
    if(TickIndex==25 || (ArrivedTick && TickIndex==ArrivedTick+4)){
        const FString Name=TickIndex==25?TEXT("standby.png"):TEXT("at-console.png");
        Samples.Add(V(Make({{"file",Name},{"atStation",G.DriveCrewAtStation()}})).Data);
        FScreenshotRequest::RequestScreenshot(Directory/Name,true,false);
    }
    if(ArrivedTick&&TickIndex>=ArrivedTick+8&&IFileManager::Get().FileSize(*(Directory/TEXT("at-console.png")))>1024)
        return End(true,TEXT("worker reached engineering; awaiting authorization"));
    if(TickIndex>2600)return End(false,TEXT("physical attendance timed out"));
    return {};
}
