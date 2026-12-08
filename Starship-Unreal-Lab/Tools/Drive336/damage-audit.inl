    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WF336_PHASE"))==TEXT("reopen")){
        Check(TEXT("another process restores settled campaign with the same one-sided damage"),
            !F.Store->ReadOnly&&F.G->Session.IsValid()&&WFDriveDamage::Capacity(F.D(),false)==1.&&WFDriveDamage::Capacity(F.D(),true)<1.&&
            B(M(M(F.D(),"ship_drive"),"starboard_drive"),"breached"));
        Set(Stats,"starboardCapacity",WFDriveDamage::Capacity(F.D(),true));
        return Finish();
    }
    auto Enemy=[](FRun& Run){return M(M(Run.D(),"voyage"),"interception");};
    auto Transfer=[](FRun& Run){return M(M(Run.D(),"flight"),"stellar_transfer");};
    auto Sign=[](FRun& Run,bool Candidate){
        Run.G->Session.DriveDamageCandidate=Candidate;
        Run.G->Session.SmoothFlightCandidate=true;
        return Run.G->ChooseDestination(TEXT("relay"))&&Run.G->SelectOrder(TEXT("precision"))&&Run.G->Act(TEXT("accept"));
    };
    auto TickUntil=[&](FRun& Run,const TCHAR* Phase){
        for(int T=0;T<12000&&S(Enemy(Run),"phase")!=Phase&&!Run.G->Flight.SaveFailed;++T)Run.G->TickNavigation(.05f,true);
        return S(Enemy(Run),"phase")==Phase&&!Run.G->Flight.SaveFailed;
    };
    FRun Legacy(Root/TEXT("save_legacy"));
    if(!Check(TEXT("current signed contracts keep original encounter rules after reload with candidate enabled"),Sign(Legacy,false)&&Legacy.Reload()&&
        I(Enemy(Legacy),"rules")==1&&!Has(Legacy.D(),"ship_drive")))return Finish();
    Legacy.G->Session.DriveDamageCandidate=true;
    Check(TEXT("legacy contract admission and display remain unchanged"),I(Enemy(Legacy),"rules")==1&&
        !B(Legacy.G->Session.OrderOffer(TEXT("precision")),"driveAtRisk")&&WFDriveDamage::Capacity(Legacy.D(),true)==1.);
    FRun Caution(Root/TEXT("save_caution"));
    Caution.G->Session.DriveDamageCandidate=true;
    if(!Check(TEXT("a new tier II shipment retains its signed non-damaging encounter"),
        Caution.G->ChooseDestination(TEXT("relay"))&&Caution.G->SelectOrder(TEXT("medical"))&&
        !B(Caution.G->Session.OrderOffer(TEXT("medical")),"driveAtRisk")&&Caution.G->Act(TEXT("accept"))&&
        I(M(M(Caution.D(),"contract_terms"),"security"),"tier")==2&&I(Enemy(Caution),"rules")==1&&
        !Has(Caution.D(),"ship_drive")&&Caution.Reload()&&I(Enemy(Caution),"rules")==1))return Finish();
    if(!Check(TEXT("sign and load a real high-risk contract"),Sign(F,true)&&I(Enemy(F),"rules")==2&&
        F.G->Act(TEXT("load"))&&F.Drain()&&F.G->Travel()))return Finish();
    if(!Check(TEXT("travel to contact under navigation and choose escape"),TickUntil(F,TEXT("decision"))&&F.G->Session.ChooseEscape()))return Finish();
    const auto AtContact=Clone(F.D());
    auto Future=Clone(F.D());Set(M(M(Future,"voyage"),"interception"),"rules",3);
    Check(TEXT("recognise signed rules 2 and protect a newer encounter on load"),!WFCatalog::UnsupportedState(F.D())&&WFCatalog::UnsupportedState(Future));
    if(!Check(TEXT("round in flight survives save and reload"),F.G->Session.CommitStellarPilot(Transfer(F),3.)&&
        S(Enemy(F),"round_result")==TEXT("flying")&&F.Reload()&&N(Enemy(F),"round_age")==3.))return Finish();
    const auto PreHit=Json(F.D()),FileBefore=Read(F.Store->Path());
    F.WriteOk=false;
    Check(TEXT("impact write failure restores hull, shot, journal and original file"),
        !F.G->Session.CommitStellarPilot(Transfer(F),1.)&&Json(F.D())==PreHit&&Read(F.Store->Path())==FileBefore);
    F.WriteOk=true;
    if(!Check(TEXT("stationary hauler hit through starboard armour; port remains healthy"),
        F.G->Session.CommitStellarPilot(Transfer(F),1.)&&S(Enemy(F),"round_result")==TEXT("hit")&&
        WFDriveDamage::Capacity(F.D(),false)==1.&&WFDriveDamage::Capacity(F.D(),true)<1.&&
        B(M(M(F.D(),"ship_drive"),"starboard_drive"),"breached")))return Finish();
    const auto Hull=Json(M(F.D(),"ship_drive"));Set(Stats,"impactAge",N(Enemy(F),"round_age"));
    Set(Stats,"starboardCapacity",WFDriveDamage::Capacity(F.D(),true));
    if(!Check(TEXT("impact is durable and cannot deal damage twice"),F.Reload()&&F.G->Session.CommitStellarPilot(Transfer(F),1.)&&Json(M(F.D(),"ship_drive"))==Hull))return Finish();
    if(!Check(TEXT("finish escape, resume route, dock and settle"),
        TickUntil(F,TEXT("await"))&&F.G->Travel()&&(F.G->ReturnSelection.IsEmpty()||F.G->Travel())))return Finish();
    for(int T=0;T<20000&&F.G->Session.Dock().IsEmpty()&&!F.G->Flight.SaveFailed;++T)F.G->TickNavigation(.05f,true);
    F.Remote();
    if(!Check(TEXT("damaged ship delivers consignment at relay"),F.G->Session.Dock()==TEXT("relay")&&F.G->Act(TEXT("deliver"))&&F.Drain()))return Finish();
    Check(TEXT("hull condition survives settlement, next voyage and reopen"),
        F.G->Act(TEXT("next"))&&F.Reload()&&Json(M(F.D(),"ship_drive"))==Hull);
    FRun Dodge(Root/TEXT("save_evade"));
    if(!Check(TEXT("same encounter, moving hauler clears incoming shot"),
        Dodge.Seed(AtContact)&&TickUntil(Dodge,TEXT("await"))&&S(Enemy(Dodge),"round_result")==TEXT("miss")&&
        WFDriveDamage::Capacity(Dodge.D(),false)==1.&&WFDriveDamage::Capacity(Dodge.D(),true)==1.))return Finish();
    WFPursuit::FDriveContact Glance,Left,Centre,Outside;
    const FVector CentreOfPod(-6.8,4.7,1.25);
    Check(TEXT("glancing shot stopped at starboard armour leaves engine intact"),
        WFPursuit::SweepFreightHull(WFDriveDamage::GunshipOrigin(),CentreOfPod,Glance)&&
        Glance.Plate==WFPursuit::EPlate::StarboardDrive&&Glance.Through==0.&&Glance.LostOutput==0.);
    Check(TEXT("physical sweeps distinguish port armour, centre hull and empty space"),
        WFPursuit::SweepFreightHull(FVector(-50,-4.7,1.25),FVector(0,-4.7,1.25),Left)&&Left.Plate==WFPursuit::EPlate::PortDrive&&
        WFPursuit::SweepFreightHull(FVector(50,0,0),FVector(-50,0,0),Centre)&&Centre.LostOutput==0.&&
        !WFPursuit::SweepFreightHull(FVector(50,50,0),FVector(-50,50,0),Outside));
    return Finish();
