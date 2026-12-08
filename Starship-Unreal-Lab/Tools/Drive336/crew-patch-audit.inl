    FRun Crew(Root/TEXT("save_drive_crew"));
    if(!Check(TEXT("hire at Haven after bringing the damaged ship home"),Crew.Seed(WithKit)&&
        Crew.G->ChooseDestination(TEXT("haven"))&&Crew.Fly(TEXT("haven"))&&Crew.G->EngineerCommand(TEXT("hire"))))return Finish();
    auto& G=Crew.G;
    auto SideJob=[&](){return M(M(Crew.D(),"ship_drive"),"field_job");};
    auto Attend=[&](bool Here){G->RepairTelemetry={true,{TEXT("engineering"),Here,!Here}};};
    auto TickRobot=[&](int Frames){for(int J=0;J<Frames;++J)G->TickDrivePatch(.1,true);};
    if(!Check(TEXT("dispatch is durable but reserves nothing"),G->DriveCrewCommand(TEXT("drive_send_starboard"))&&Crew.Reload()&&
        G->Session.MoveRepairKit(true).Ok&&!G->DriveCrewCommand(TEXT("drive_authorize"))&&G->Session.MoveRepairKit(false).Ok))return Finish();
    Crew.Remote();Attend(false);
    Check(TEXT("cannot authorize from a blocked route"),!G->DriveCrewCommand(TEXT("drive_authorize")));
    Attend(true);Crew.WriteOk=false;
    Check(TEXT("failed authorization preserves request and kit"),!G->DriveCrewCommand(TEXT("drive_authorize"))&&!WFDriveDamage::HasFieldJob(Crew.D())&&I(Crew.E(),"repair_kits")==1);
    Crew.WriteOk=true;
    if(!Check(TEXT("authorize once and reserve the cabinet part"),G->DriveCrewCommand(TEXT("drive_authorize"))&&
        !G->DriveCrewCommand(TEXT("drive_authorize"))&&!G->Session.MoveRepairKit(true).Ok&&S(SideJob(),"actor")==TEXT("engineer")))return Finish();
    const auto Authorized=Clone(Crew.D());const int Credits=I(Crew.D(),"credits");
    const auto Before=Json(Crew.D());G->Paused=true;TickRobot(40);G->Paused=false;Attend(false);TickRobot(40);
    Check(TEXT("paused and blocked robot cannot isolate"),Before==Json(Crew.D()));
    Attend(true);TickRobot(20);TickRobot(1);
    if(!Check(TEXT("real attendance checkpoints isolated and bypass phases"),S(SideJob(),"phase")==TEXT("bypass")&&WFDriveDamage::Capacity(Crew.D(),true)==0.))return Finish();
    if(!Check(TEXT("reload never grants attendance"),Crew.Reload()&&!G->DriveCrewAtStation()))return Finish();
    TickRobot(40);Attend(true);Crew.WriteOk=false;const int Count=Crew.Writes;TickRobot(80);
    Check(TEXT("failed automatic install stops with its single reserved part"),G->DrivePatchSaveFailed&&Crew.Writes==Count+1&&I(Crew.E(),"repair_kits")==1&&S(SideJob(),"actor")==TEXT("engineer"));
    Crew.WriteOk=true;Crew.Remote();Attend(true);
    if(!Check(TEXT("explicit robot retry completes exactly once"),G->DriveCrewCommand(TEXT("drive_crew_retry"))))return Finish();
    TickRobot(90);
    Check(TEXT("repair consumes one cabinet kit without charging again"),I(Crew.E(),"repair_kits")==0&&I(Crew.D(),"credits")==Credits&&
        !WFDriveDamage::HasFieldJob(Crew.D())&&B(M(M(Crew.D(),"ship_drive"),"starboard_drive"),"patched")&&Crew.Reload());
    for(bool DuringBypass:{false,true}){
        FRun Take(Root/(DuringBypass?TEXT("save_take_late"):TEXT("save_take_early")));
        if(!Check(TEXT("open independent takeover case"),Take.Seed(Authorized)))return Finish();
        Take.G->RepairTelemetry={true,{TEXT("engineering"),true,false}};
        for(int J=0;J<(DuringBypass?39:14);++J)Take.G->TickDrivePatch(.1,true);
        if(!Check(TEXT("only the physical terminal transfers the existing job"),!Take.G->Act(TEXT("drive_takeover"))&&
            Console(Take)&&Press(Take,TEXT("drive_takeover"))&&Take.Reload()))return Finish();
        const auto JobNow=M(M(Take.D(),"ship_drive"),"field_job");
        Check(TEXT("takeover keeps the same source and correct isolation boundary"),S(JobNow,"actor")==TEXT("player")&&
            S(JobNow,"source")==TEXT("cabinet")&&S(JobNow,"phase")== (DuringBypass?TEXT("isolated"):TEXT("isolate")));
        Console(Take);Take.G->ClosePanel();if(!DuringBypass)Work(Take,20);
        if(!Check(TEXT("player explicitly reconnects and installs once"),Console(Take)&&Press(Take,TEXT("drive_bypass"))))return Finish();
        Work(Take,40);Check(TEXT("takeover leaves one installation receipt"),I(Take.E(),"repair_kits")==0&&I(Take.D(),"credits")==Credits&&
            S(A(Take.E(),"ledger").Last()->AsObject(),"kind")==TEXT("kit_install")&&Take.Reload());
    }
