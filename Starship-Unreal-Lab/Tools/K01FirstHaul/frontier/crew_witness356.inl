// Fixed isolated setups. No state or filenames are supplied by the caller.
if(Op==TEXT("state")&&Arg==TEXT("crew-seed356")){
    auto proof356=Make();
    auto stage356=[&](bool cargo356){
        auto data356=Make();
        FWayfarerSession party356(cargo356?FWayfarerSession::Initial():WFPackageAudit::SyntheticSeed(),
            [](const Map&){return true;},[](int lo356,int){return lo356==0?99:18;});
        if(cargo356){party356.InterstellarCandidate=true;party356.WorkDistrict(.01);}
        auto step356=[&](const char* label356,const FWayfarerActionResult& res356){
            Set(data356,label356,res356.Ok);if(!res356.Ok)Set(data356,"why",res356.Message);return res356.Ok;
        };
        if(!step356("hire",party356.HireEngineer()))return data356;
        if(cargo356){
            const int revision356=I(M(M(party356.Data(),"economy"),"watch"),"rev");
            if(!step356("duty",party356.Shipwatch(4,revision356)))return data356;
        }else{
            if(!step356("auto",party356.ConfigureEngineer(true,false,0))||
               !step356("order",party356.SelectOrder(TEXT("medical")))||
               !step356("sign",party356.Act(TEXT("accept")))||
               !step356("load",party356.Act(TEXT("load"))))return data356;
            auto leg356=FWayfarerSession::FlightFrom(party356.Data());leg356.Dock.Empty();
            if(!party356.SaveFlight(FWayfarerSession::FlightData(leg356)))return data356;
            party356.AdvanceVoyage(20.);
            if(!WFCold::Broken(party356.Data()))return data356;
        }
        Set(data356,"wanted",WFEngineer::Target(party356.Data()));
        auto bytes356=FWayfarerSaveStore::Encode(party356.Data());
        if(party356.IsValid()&&FWayfarerSaveStore::Decode(bytes356))Set(data356,"file",bytes356);
        return data356;
    };
    const auto original356=Json(St);
    Set(proof356,"cargo",stage356(true));
    Set(proof356,"fault",stage356(false));
    FActorSpawnParameters opts356;
    opts356.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    auto* wrong356=Runtime->GetWorld()->SpawnActor<AWayfarerEngineerPawn>(FVector(0,0,-9000),FRotator::ZeroRotator,opts356);
    if(wrong356){
        Set(proof356,"missing",!wrong356->EnableRobotCandidate(nullptr));
        int visible356=0;
        for(auto part356:wrong356->PlaceholderParts)
            visible356+=(part356->IsVisible()||part356->GetStaticMesh()!=nullptr||!part356->bHiddenInGame);
        Set(proof356,"shapes",visible356);
        Set(proof356,"reported",wrong356->RobotBlockReason);
        Set(proof356,"attendance",wrong356->Attendance.AtStation);
        wrong356->Destroy();
    }
    Set(proof356,"clean",original356==Json(St));Packet->SetObjectField(TEXT("seed356"),proof356);
}
if(Op==TEXT("state")&&Arg==TEXT("frames356")){
    Packet->SetArrayField(TEXT("frames356"),Watch356::Drain());
    Packet->SetNumberField(TEXT("missing356"),Watch356::Missing());
    if(Runtime->Engineer)Packet->SetStringField(TEXT("block356"),Runtime->Engineer->RobotBlockReason);
}