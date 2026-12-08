    using WFFreightPursuit::FState;
    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF405_OUT"));
    const bool Reopen=FPlatformMisc::GetEnvironmentVariable(TEXT("WF405_PHASE"))==TEXT("reopen");
    if(Reopen){
        FState GunMid,GunExpected;
        if(!Check(TEXT("second process restores own projectile and defense commitment"),WFFreightPursuit::Restore(Parse(Read(Out/TEXT("gun-mid.json"))),GunMid)&&WFFreightPursuit::Restore(Parse(Read(Out/TEXT("gun-end.json"))),GunExpected)))return Finish();
        for(int J=0;J<700;++J)WFFreightPursuit::Advance(GunMid,.02);
        Check(TEXT("own shots, burst and enemy evasion are identical after process restart"),Json(M(WFFreightPursuit::Record(GunMid),"gun"))==Json(M(WFFreightPursuit::Record(GunExpected),"gun"))&&GunMid.Run.Hauler.Position.Equals(GunExpected.Run.Hauler.Position,1e-6)&&GunMid.Run.Raider.Position.Equals(GunExpected.Run.Raider.Position,1e-6));
        FState Restored,Expected;
        if(!Check(TEXT("second process restores full dual-ship state and pending shot"),
            WFFreightPursuit::Restore(Parse(Read(Out/TEXT("mid.json"))),Restored)&&
            WFFreightPursuit::Restore(Parse(Read(Out/TEXT("continued.json"))),Expected)))return Finish();
        bool OK=true;for(int J=0;J<173;++J)OK&=WFFreightPursuit::Advance(Restored,.031);
        Check(TEXT("cross-process continuation matches both ships shot and encounter clock"),OK&&
            Restored.Run.Hauler.Position.Equals(Expected.Run.Hauler.Position,1e-6)&&
            Restored.Run.Raider.Position.Equals(Expected.Run.Raider.Position,1e-6)&&
            Restored.Run.Incoming.Round.Position.Equals(Expected.Run.Incoming.Round.Position,1e-6)&&
            Restored.Run.Incoming.Fired==Expected.Run.Incoming.Fired&&
            FMath::Abs(Restored.Elapsed-Expected.Elapsed)<1e-9&&FMath::Abs(Restored.Remainder-Expected.Remainder)<1e-9);
        if(!Check(TEXT("second process restores the active signed freight"),F.Seed(Parse(Read(Out/TEXT("campaign-mid.json"))))))return Finish();
        for(int J=0;J<16000&&WFSecurity::Phase(F.D())==TEXT("escape")&&!F.G->Flight.SaveFailed;++J)F.G->TickNavigation(.02f,true);
        if(!Check(TEXT("second process confirms patrol and resumes original navigation"),WFSecurity::Phase(F.D())==TEXT("await")&&F.G->Travel()))return Finish();
        for(int J=0;J<16000&&F.G->Session.Dock().IsEmpty()&&!F.G->Flight.SaveFailed;++J)F.G->TickNavigation(.02f,true);
        const auto ExpectedCampaign=Parse(Read(Out/TEXT("campaign-final.json")));
        Check(TEXT("cross-process freight has the same one-time settlement and balance"),F.G->Session.Dock()==TEXT("relay")&&F.G->Act(TEXT("deliver"))&&F.Drain()&&F.Reload()&&
            I(F.D(),"credits")==I(ExpectedCampaign,"credits")&&Json(M(F.D(),"receipt"))==Json(M(ExpectedCampaign,"receipt"))&&A(F.D(),"paid").Num()==A(ExpectedCampaign,"paid").Num());
        return Finish();
    }
    auto Plan=WFTransit::Plan(TEXT("haven"),TEXT("relay"),FVector3d(0,0,-300),false,true);
    WFTransit::FState Initial,Contact;
    if(!Check(TEXT("canonical finite route yields an 8 km real-world contact"),
        WFSmoothFlight::Enable(Plan,Initial,20.)&&WFFreightPursuit::Contact(Plan,Contact)))return Finish();
    Check(TEXT("admission is confined to new precision haven-relay orders"),WFFreightPursuit::Eligible(TEXT("precision"),TEXT("haven"),TEXT("relay"))&&
        !WFFreightPursuit::Eligible(TEXT("bulk"),TEXT("haven"),TEXT("relay"))&&!WFFreightPursuit::Eligible(TEXT("precision"),TEXT("relay"),TEXT("haven")));
    FState Seed;
    if(!Check(TEXT("real approach anchors seed two ships and a reachable patrol zone"),WFFreightPursuit::Begin(Plan,Contact,8./24.,1.,1.,Seed)))return Finish();
    const auto& Frame=WFStellar::Find(TEXT("relay"))->Frame;
    Set(Stats,"contactLocal",Array({Frame.ToLocal(Seed.Anchor).X,Frame.ToLocal(Seed.Anchor).Y,Frame.ToLocal(Seed.Anchor).Z}));
    Set(Stats,"patrolLocal",Array({0.,0.,-2500.}));Set(Stats,"patrolRadius",500.);
    // DEFENSE405
    FState A=Seed,B0=Seed;
    for(int J=0;J<900;++J)CheckStepA&=WFFreightPursuit::Advance(A,1./30.);
    for(int J=0;J<3600;++J)CheckStepB&=WFFreightPursuit::Advance(B0,1./120.);
    Check(TEXT("fixed-step pursuit is frame-rate independent"),CheckStepA&&CheckStepB&&A.Run.Hauler.Position.Equals(B0.Run.Hauler.Position,1e-7)&&A.Run.Raider.Position.Equals(B0.Run.Raider.Position,1e-7));
    auto Held=A;const auto HeldBytes=Json(WFFreightPursuit::Record(Held));
    for(int J=0;J<40;++J)WFFreightPursuit::Advance(Held,.1,FVector3f(1,1,1),1,true,true);
    Check(TEXT("hold freezes both ships all clocks and pending input"),Json(WFFreightPursuit::Record(Held))==HeldBytes);
    auto Manual=Seed;const auto StartSeconds=Manual.Elapsed;
    Check(TEXT("manual input takes ownership without resetting either ship"),WFFreightPursuit::Advance(Manual,.1,FVector3f(1,0,1))&&!Manual.Auto&&Manual.Elapsed>StartSeconds&&Manual.Run.Raider.Position!=Seed.Run.Raider.Position);
    Manual.Auto=true;const auto ResumeSeconds=Manual.Elapsed;
    Check(TEXT("navigation resumes same encounter rather than respawning opponent"),WFFreightPursuit::Advance(Manual,.1)&&Manual.Auto&&Manual.Elapsed>ResumeSeconds&&Manual.Run.Incoming.Held>=0);
    auto Unattended=Seed;Unattended.Auto=false;
    Check(TEXT("off-seat controls cannot steer or throttle the ship"),WFFreightPursuit::Advance(Unattended,.1,FVector3f(1,1,1),1,false)&&Unattended.Run.Hauler.Position.IsNearlyZero()&&Unattended.Heading.Equals(Seed.Heading,1e-8));
    FState Mid=Seed;WFFreightPursuit::Advance(Mid,3.);WFFreightPursuit::Advance(Mid,.137);
    const auto Encoded=Json(WFFreightPursuit::Record(Mid));FState Decoded;
    Check(TEXT("save round trip retains substep remainder and single-shot state"),WFFreightPursuit::Restore(Parse(Encoded),Decoded)&&Decoded.Remainder>0&&Decoded.Run.Incoming.Fired==Mid.Run.Incoming.Fired);
    FFileHelper::SaveStringToFile(Encoded,*(Out/TEXT("mid.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    auto Continued=Mid;for(int J=0;J<173;++J)WFFreightPursuit::Advance(Continued,.031);
    FFileHelper::SaveStringToFile(Json(WFFreightPursuit::Record(Continued)),*(Out/TEXT("continued.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    auto Bad=Parse(Encoded);Set(Bad,"rules",3);Check(TEXT("future encounter format is rejected"),!WFFreightPursuit::Restore(Bad,Decoded));
    Bad=Parse(Encoded);Set(Bad,"remainder",.04);Check(TEXT("corrupt substep cannot add time on load"),!WFFreightPursuit::Restore(Bad,Decoded));
    Bad=Parse(Encoded);Set(Bad,"patrol",Array({1.,2.,3.}));Check(TEXT("save cannot move the protected area into a convenient local drill position"),!WFFreightPursuit::Restore(Bad,Decoded));
    auto Invisible=Seed;Invisible.Run.Raider.Position=FVector(-4000,0,0);Invisible.Run.Tracking=true;
    const auto Hidden=WFFreightPursuit::Presentation(Invisible);
    Check(TEXT("enemy tracking is not exposed as player observation or guaranteed escape"),!B(M(Hidden,"contact"),"observed")&&!Has(M(Hidden,"contact"),"rangeMetres")&&S(Hidden,"outcome")==TEXT("none")&&!B(Hidden,"canResumeRoute"));
    List Runs;double LightTime=0,FullTime=0,DamagedTime=0;
    for(int Profile=0;Profile<3;++Profile){
        FState Run;const double Load=Profile==0?0.:1.,Health=Profile==2?.35:1.;
        bool OK=WFFreightPursuit::Begin(Plan,Contact,Load,Health,Health,Run);double MinRange=1e9;
        for(int J=0;J<12000&&Run.Run.Result==WFPursuit::EResult::Pursuing;++J){OK&=WFFreightPursuit::Advance(Run,.02);MinRange=FMath::Min(MinRange,WFPursuit::Separation(Run.Run));if(!OK)break;}
        Check(FString::Printf(TEXT("profile %d physically reaches patrol without six-second auto-success or ram"),Profile),OK&&Run.Elapsed>6&&Run.Run.Result==WFPursuit::EResult::Patrol&&MinRange>22.);
        if(Profile==0)LightTime=Run.Elapsed;else if(Profile==1)FullTime=Run.Elapsed;else DamagedTime=Run.Elapsed;
        Runs.Add(V(Make({{"profile",Profile},{"load",Load},{"initialHealth",Health},{"seconds",Run.Elapsed},{"result",int(Run.Run.Result)},
            {"minSeparation",MinRange},{"finalSpeed",Run.Run.Hauler.Velocity.Size()},{"portOutput",Run.Run.TwinDrive->Port},{"starboardOutput",Run.Run.TwinDrive->Starboard},
            {"incomingFired",Run.Run.Incoming.Fired},{"firstShot",int(Run.Run.TwinDrive->FirstShot)},{"snapshot",WFFreightPursuit::Record(Run)}})).Data);
    }
    Set(Stats,"profiles",Runs);
    Check(TEXT("load and damaged propulsion change the actual escape duration"),LightTime<FullTime&&FullTime<DamagedTime);
    // Default arena remains byte-for-byte compatible with established drills.
    WFPursuit::FPractice Light(TEXT("light")),Full(TEXT("full"));
    for(int J=0;J<10000&&Light.Run.Result==WFPursuit::EResult::Pursuing;++J)Light.Advance(.02,FVector3f::ZeroVector,0);
    for(int J=0;J<10000&&Full.Run.Result==WFPursuit::EResult::Pursuing;++J)Full.Advance(.02,FVector3f::ZeroVector,0);
    Check(TEXT("existing light and heavy drill outcomes remain distinct"),Light.Run.Result==WFPursuit::EResult::LostContact&&Full.Run.Result==WFPursuit::EResult::Intercepted);
    // CAMPAIGN405
    Set(Stats,"productionConfigEnabled",false);Set(Stats,"gpuVerified",false);
    return Finish();
