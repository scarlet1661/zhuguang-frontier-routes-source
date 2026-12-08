    // Actual signed freight, not an imported drill or a rewritten personal save.
    auto Fresh=FWayfarerSession::Initial();
    if(!Check(TEXT("independent freight seed can be durably saved"),F.Seed(Fresh)))return Finish();
    FFileHelper::SaveStringToFile(Json(Fresh),*(Out/TEXT("shipping-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    const auto OldDisk=Read(F.Store->Path());
    F.G->Session.DriveDamageCandidate=true;F.G->Session.SmoothFlightCandidate=true;F.G->Session.FreightPursuitCandidate=true;
    if(!Check(TEXT("new eligible contract locks pursuit rule and preserves old save on envelope promotion"),F.G->SelectOrder(TEXT("precision"))&&F.G->Act(TEXT("accept"))&&
        I(M(M(F.D(),"voyage"),"interception"),"rules")==3&&I(Parse(Read(F.Store->Path())),"version")==22))return Finish();
    TArray<FString> Backups;IFileManager::Get().FindFiles(Backups,*(F.Store->Path()+TEXT(".upgrade-v*-*")),true,false);
    Check(TEXT("version promotion retains an older synthetic campaign"),!Backups.IsEmpty());
    if(!Check(TEXT("actual loading and departure begin the canonical route"),F.G->Act(TEXT("load"))&&F.Drain()&&F.G->Travel()))return Finish();
    auto TickUntil=[&](TFunction<bool()> Done,int Limit){for(int J=0;J<Limit&&!Done();++J){F.G->TickNavigation(.02f,true);if(F.G->Flight.SaveFailed)break;}return Done()&&!F.G->Flight.SaveFailed;};
    if(!Check(TEXT("actual voyage reaches the finite encounter after quantum exit"),TickUntil([&](){return WFSecurity::Phase(F.D())==TEXT("decision");},10000)))return Finish();
    const auto Decision=Clone(F.D());
    {auto Contradictory=Clone(Decision);auto E=M(M(Contradictory,"voyage"),"interception");auto R=M(E,"pursuit");Set(M(R,"hauler"),"position",Array({100.,0.,0.}));
        Check(TEXT("contradictory pursuit and navigation positions are rejected"),!FWayfarerSession::Valid(Contradictory));}
    Check(TEXT("legacy signed order retains old rules when candidate switch is on"),[&](){
        FRun Legacy(Root/TEXT("save_legacy"));Legacy.Seed(Fresh);Legacy.G->Session.DriveDamageCandidate=true;Legacy.G->Session.SmoothFlightCandidate=true;
        if(!Legacy.G->SelectOrder(TEXT("precision"))||!Legacy.G->Act(TEXT("accept")))return false;
        Legacy.G->Session.FreightPursuitCandidate=true;return I(M(M(Legacy.D(),"voyage"),"interception"),"rules")==2&&Legacy.Reload();}());
    if(!Check(TEXT("escape command starts the same freight encounter"),F.G->Session.ChooseEscape()))return Finish();
    for(int J=0;J<100;++J)F.G->TickNavigation(.02f,true);
    if(!Check(TEXT("ordinary navigation ticks commit both real ships"),!F.G->Flight.SaveFailed&&N(M(M(F.D(),"voyage"),"interception"),"seconds")>1.))return Finish();
    F.Remote();F.G->CheckpointNavigation();const auto NoDefense=Json(F.D());const auto BeforeAuthDisk=Read(F.Store->Path());
    FFileHelper::SaveStringToFile(Json(F.D()),*(Out/TEXT("campaign-defense-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    F.WriteOk=false;
    Check(TEXT("failed defense authorization changes neither gun nor disk"),!F.G->RequestPursuitDefense(true)&&F.G->Flight.SaveFailed&&Json(F.D())==NoDefense&&Read(F.Store->Path())==BeforeAuthDisk);
    F.WriteOk=true;if(!Check(TEXT("retry navigation does not secretly authorize a failed command"),F.G->Travel()&&Json(F.D())==NoDefense))return Finish();
    if(!Check(TEXT("explicit defense commits v23 with the old campaign preserved"),F.G->RequestPursuitDefense(true)&&I(Parse(Read(F.Store->Path())),"version")==23))return Finish();
    const auto Authorized=Json(F.D());Check(TEXT("double authorization is idempotent"),F.G->RequestPursuitDefense(true)&&Json(F.D())==Authorized);
    F.G->Panel=TEXT("map");Check(TEXT("panel blocks defense and cease commands"),!F.G->RequestPursuitDefense(false));F.G->ClosePanel();
    F.G->Pause();Check(TEXT("pause blocks defense commands"),!F.G->RequestPursuitDefense(false));F.G->Resume();
    WFFreightPursuit::FState Armed;
    for(int J=0;J<800;++J){F.G->TickNavigation(.02f,true);F.G->PursuitSample(Armed);if(Armed.Run.Gun.Fired==3)break;}
    if(!Check(TEXT("signed freight fires one three-shot burst through production ticks"),!F.G->Flight.SaveFailed&&Armed.Run.Gun.Fired==3&&!Armed.Run.Gun.Authorized&&Armed.Run.Gun.Ammo==15))return Finish();
    F.G->Pause();const auto Paused=Json(F.D());WFFreightPursuit::FState PBefore,PAfter;F.G->PursuitSample(PBefore);
    for(int J=0;J<100;++J)F.G->TickNavigation(.02f,true,FVector3f(1,0,1));F.G->PursuitSample(PAfter);
    Check(TEXT("game pause freezes both ships and campaign state"),Json(F.D())==Paused&&PBefore.Run.Hauler.Position==PAfter.Run.Hauler.Position&&PBefore.Run.Raider.Position==PAfter.Run.Raider.Position);
    F.G->Resume();F.Remote();
    F.G->Stop();F.G->PursuitSample(PBefore);const double AtManual=PBefore.Elapsed;
    for(int J=0;J<30;++J)F.G->TickNavigation(.02f,true,FVector3f(.2,0,1));F.G->PursuitSample(PAfter);
    Check(TEXT("X and manual thrust preserve the encounter while changing helm ownership"),!PAfter.Auto&&PAfter.Elapsed>AtManual&&PAfter.Heading!=PBefore.Heading);
    Check(TEXT("C resumes pursuit guidance without a new opponent or clock"),F.G->Travel()&&F.G->PursuitSample(PAfter)&&PAfter.Auto&&PAfter.Elapsed>=AtManual);
    F.G->CheckpointNavigation();const auto BeforeFail=Json(F.D()),DiskBefore=Read(F.Store->Path());F.WriteOk=false;
    for(int J=0;J<70&&!F.G->Flight.SaveFailed;++J)F.G->TickNavigation(.02f,true);
    Check(TEXT("failed dual-ship checkpoint changes neither disk money damage nor committed encounter"),F.G->Flight.SaveFailed&&Json(F.D())==BeforeFail&&Read(F.Store->Path())==DiskBefore);
    F.G->PursuitSample(PBefore);for(int J=0;J<100;++J)F.G->TickNavigation(.02f,true);F.G->PursuitSample(PAfter);
    Check(TEXT("save failure freezes both ships until explicit retry"),PBefore.Run.Hauler.Position==PAfter.Run.Hauler.Position&&PBefore.Run.Raider.Position==PAfter.Run.Raider.Position);
    F.WriteOk=true;Check(TEXT("C retries the checkpoint without resetting progress"),F.G->Travel()&&!F.G->Flight.SaveFailed&&Json(F.D())==BeforeFail);
    if(!Check(TEXT("in-flight reload preserves active pursuit even when new-order admission is disabled"),F.Reload()&&!F.G->Session.FreightPursuitCandidate&&WFSecurity::Phase(F.D())==TEXT("escape")))return Finish();
    FFileHelper::SaveStringToFile(Json(F.D()),*(Out/TEXT("campaign-mid.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    if(!Check(TEXT("loaded freight reaches real protection without timeout success"),TickUntil([&](){return WFSecurity::Phase(F.D())==TEXT("await");},16000)))return Finish();
    F.G->PursuitSample(PAfter);Set(Stats,"campaignPatrolSeconds",PAfter.Elapsed);
    Check(TEXT("safe result requires actual patrol boundary crossing"),PAfter.Elapsed>6.&&PAfter.Run.Result==WFPursuit::EResult::Patrol);
    if(!Check(TEXT("C hands the current position back to the original delivery route"),F.G->Travel()&&WFSecurity::Phase(F.D())==TEXT("resolved")))return Finish();
    if(!Check(TEXT("same signed freight docks at its original destination"),TickUntil([&](){return F.G->Session.Dock()==TEXT("relay");},16000)))return Finish();
    if(!Check(TEXT("delivery settles once and survives reload"),F.G->Act(TEXT("deliver"))&&F.Drain()&&!F.G->Act(TEXT("deliver"))&&F.Reload()&&F.G->Session.Stage()==TEXT("settled")))return Finish();
    Set(Stats,"campaignFinalBalance",I(F.D(),"credits"));Set(Stats,"campaignReceipt",M(F.D(),"receipt"));
    FFileHelper::SaveStringToFile(Json(F.D()),*(Out/TEXT("campaign-final.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
