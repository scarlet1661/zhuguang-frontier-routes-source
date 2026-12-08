    const FString Out=FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_OUT"));
    auto Hot=Parse(Read(FPlatformMisc::GetEnvironmentVariable(TEXT("WF467_HOT"))));
    Set(M(Hot,"voyage"),"temperature",12.);Set(M(Hot,"voyage"),"quality",80.);
    if(!Check(TEXT("reuse identical valid unrepaired candidate save for hot-only probe"),FWayfarerSession::Valid(Hot)&&F.Seed(Hot)))return Finish();
    const auto WithUnreportedRamp=WFUI225::Read(*F.G);
    Check(TEXT("initial unreported boarding telemetry correctly has higher warning priority"),WithUnreportedRamp.AlertId==TEXT("ramp")&&WithUnreportedRamp.LossIn<0&&WithUnreportedRamp.Temperature==12);
    // Supply the real existing navigation telemetry boundary; do not override warning rules.
    F.G->TickNavigation(0,true);
    const auto Before=WFUI225::Read(*F.G);double Last=80.;bool Monotonic=true;
    for(int J=0;J<400;J++){F.G->Session.AdvanceVoyage(.05);const double Q=N(M(F.D(),"voyage"),"quality");Monotonic&=Q<=Last;Last=Q;}
    Check(TEXT("hot cargo keeps real overtemperature warning, cools, never heals lost quality"),Before.AlertId==TEXT("cold_overtemp")&&Before.LossIn<0&&Monotonic&&Last<80&&Last>77&&N(M(F.D(),"voyage"),"temperature")==6);
    FFileHelper::SaveStringToFile(Json(Make({{"passed",Passed},{"initialAlert",WithUnreportedRamp.AlertId},{"stowedAlert",Before.AlertId},{"quality",Last},{"temperatureC",N(M(F.D(),"voyage"),"temperature")},{"scope","Only failed hot-cargo projection probe; 22 prior passing native checks reused unchanged."}})),*(Out/TEXT("hot-result.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    return Finish();
