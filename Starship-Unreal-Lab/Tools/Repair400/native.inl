    // Added to the existing real-hit/field-repair journey, not a second save model.
    using WFRepair::ERecovery;
    const auto Fixed=WFRepair::Drive(F.D(),true),Healthy=WFRepair::Drive(F.D(),false);
    Check(TEXT("one assessment keeps a patched breach yard-only and healthy side untouched"),
        Fixed.Recovery()==ERecovery::Yard&&Fixed.NeedsYard()&&!Fixed.CanFieldPatch()&&
        Healthy.Recovery()==ERecovery::None&&Healthy.Capacity==1.);
    Check(TEXT("historical saves without a hull record stay healthy"),
        WFRepair::Drive(FWayfarerSession::Initial(),false).Recovery()==ERecovery::None);
    for(bool Right:{false,true})for(bool Breach:{false,true})for(bool Patched:{false,true})for(double Capacity:{0.,.5,1.}){
        auto D=Clone(F.D());Set(M(D,"ship_drive"),WFDriveDamage::SideKey(Right),Make({{"capacity",Capacity},{"breached",Breach},{"patched",Patched}}));
        auto A=WFRepair::Drive(D,Right);
        Check(TEXT("capability agrees with original guard for every boundary"),
            A.CanFieldPatch()==(Breach&&!Patched&&Capacity<1.)&&WFDriveDamage::NeedsPatch(D,Right)==A.CanFieldPatch()&&A.NeedsYard()==(Breach||Capacity<1.));
    }
    {
        auto D=Clone(F.D());const auto JobHull=M(D,"ship_drive");
        Set(JobHull,"field_job",Make({{"side","starboard_drive"},{"phase","isolated"},{"source","issued"}}));
        auto A=WFRepair::Drive(D,true);
        Check(TEXT("legacy player work order has an owner and retains its reserved source"),A.Actor==TEXT("player")&&A.Phase==TEXT("isolated")&&A.MaterialSource==TEXT("issued")&&WFRepair::Drive(D,false).Phase.IsEmpty());
        Set(M(JobHull,"field_job"),"actor","engineer");Set(M(JobHull,"field_job"),"source","cabinet");
        A=WFRepair::Drive(D,true);Check(TEXT("engineer work reads the same reservation"),A.Actor==TEXT("engineer")&&A.MaterialSource==TEXT("cabinet"));
    }
    {
        auto D=FWayfarerSession::Initial();Set(D,"stage","fault");
        Check(TEXT("legacy pump classification remains replacement"),WFRepair::Resolve(D).Recovery==ERecovery::Replace);
        Set(D,"stage","enroute");auto V0=M(D,"voyage");Set(V0,"legacy",false);Set(V0,"event","fan");Set(V0,"resolved",false);
        Check(TEXT("fan fault is permanent-tool reset, not a consumable job"),WFRepair::Resolve(D).Recovery==ERecovery::Reset);
    }
    // A priced transaction is intentionally absent. Preview identity and scope are session-only.
    auto Docked=Clone(Issued.D());auto Flight=FWayfarerSession::FlightFrom(Docked);
    Flight.Dock=TEXT("haven");Flight.SceneContext=TEXT("haven");Flight.Position=FWayfarerFlight::Port(TEXT("haven"));
    Set(Docked,"flight",FWayfarerSession::FlightData(Flight));
    const auto BeforePreview=Json(Docked);
    const auto Q=WFYard::Preview(Docked,true,true),OwnQ=WFYard::Preview(Docked,true,false);
    Check(TEXT("price-free preview is immutable single-side with independent identities"),
        Q.Id.IsValid()&&OwnQ.Id.IsValid()&&Q.Id!=OwnQ.Id&&Q.Starboard&&Q.FromPort&&!OwnQ.FromPort&&
        WFYard::Current(Docked,Q)&&Json(Docked)==BeforePreview&&!WFYard::Preview(Docked,false,true).Id.IsValid());
    auto Changed=[&](const TCHAR* Name,TFunction<void(Map)> Change){auto D=Clone(Docked);Change(D);Check(Name,!WFYard::Current(D,Q)&&WFYard::Current(Docked,Q));};
    Changed(TEXT("new damage on unquoted side invalidates preview"),[](Map D){Set(M(M(D,"ship_drive"),"port_drive"),"capacity",.8);});
    Changed(TEXT("same-side patch state invalidates preview"),[](Map D){Set(M(M(D,"ship_drive"),"starboard_drive"),"patched",false);});
    Changed(TEXT("cabinet change invalidates preview"),[](Map D){Set(M(D,"economy"),"repair_kits",1);});
    Changed(TEXT("issued piece invalidates preview"),[](Map D){Set(M(D,"economy"),"kit_issued",true);});
    Changed(TEXT("port stock invalidates preview"),[](Map D){Set(M(M(M(D,"economy"),"stocks"),"haven"),"parts",0);});
    Changed(TEXT("moving to another port invalidates preview"),[](Map D){Set(M(D,"flight"),"dock","relay");});
    Changed(TEXT("a reservation invalidates preview"),[](Map D){Set(M(D,"ship_drive"),"crew_request","starboard_drive");});
    Changed(TEXT("changed balance invalidates preview"),[](Map D){Set(D,"credits",0);});
    const auto Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF400_OUT"));
    Check(TEXT("limited-drive Shipping fixture is a valid independent signed campaign"),FWayfarerSession::Valid(Docked));
    FFileHelper::SaveStringToFile(Json(Docked),*(Out/TEXT("shipping-seed.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    auto Core=Make({{"freight",WFReliabilityAudit::Freight()},{"transport",WFTransportAudit::Run()},{"farm",WFFarmTradeAudit::Run()},{"mine",WFMineTradeAudit::Run()},
        {"repair",WFRepairAudit::Run()},{"crew",WFEngineerAudit::Run()}});
    const auto Baseline=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF400_BASECORE"))));
    auto Failures=[](const Map& Report){List R;for(const auto& C:A(Report,"checks"))if(!B(C->AsObject(),"pass"))R.Add(Get(C->AsObject(),"name"));return V(R).Data;};
    for(const auto& It:Core->Values){const auto Report=It.Value->AsObject();Check(FString(TEXT("core baseline "))+It.Key,B(Report,"passed")||Equal(Failures(Report),Failures(M(Baseline,TCHAR_TO_UTF8(*It.Key)))));}
    FFileHelper::SaveStringToFile(Json(Core),*(Out/TEXT("core.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Finish();
