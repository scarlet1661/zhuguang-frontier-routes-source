// In the isolated client only, sample the four actual MIDs after DrivePlumes.
static bool SampledFrameCache=false;
FString FrameAuditId;
if(!SampledFrameCache && Quality>0 && FParse::Param(FCommandLine::Get(),TEXT("WayfarerCanopy657")) &&
   FParse::Value(FCommandLine::Get(),TEXT("WayfarerAuditId="),FrameAuditId)){
    SampledFrameCache=true;
    bool Correct=true;
    auto Set=[&](double Sample,double Left,double Right){
        DrivePlumes(Eye,Sample,1.,Left,Right,false,VesselRoot);
    };
    auto ReadFrame=[&](int32 Index){
        return PlumeMaterials[Index]->K2_GetScalarParameterValue(TEXT("Frame"));
    };
    auto CheckPair=[&](int32 Side,int32 Expected){
        for(int32 PartIndex=Side*2;PartIndex<Side*2+2;++PartIndex){
            Correct &= PlumeMeshes[PartIndex]->IsVisible();
            Correct &= ReadFrame(PartIndex)==Expected;
        }
    };
    Set(0,0,0);
    const int64 Start=FrameParamWrites;
    for(int32 TickIndex=0;TickIndex<60;++TickIndex){
        Set((TickIndex+.25)/60.,1,1);
        CheckPair(0,TickIndex/3%16);
        CheckPair(1,TickIndex/3%16);
    }
    const int64 CruiseWrites=FrameParamWrites-Start;
    Set(.015,1,1);
    Set(.425,0,1);
    Correct &= !PlumeMeshes[0]->IsVisible() && !PlumeMeshes[1]->IsVisible();
    CheckPair(1,8);
    const int64 BeforeRecovery=FrameParamWrites;
    Set(.425,1,1);
    CheckPair(0,8);
    CheckPair(1,8);
    const int64 RecoveryWrites=FrameParamWrites-BeforeRecovery;
    const double LeftCard=ReadFrame(0),LeftCone=ReadFrame(1);
    const auto Pivot=PlumeMeshes[0]->GetComponentLocation();
    DrivePlumes(Pivot+FVector(0,1000,0),.425,1.,1.,1.,false,VesselRoot);
    const auto PreviousCard=PlumeMeshes[0]->GetComponentQuat();
    DrivePlumes(Pivot+FVector(0,0,1000),.425,1.,1.,1.,false,VesselRoot);
    const bool FacesCamera=!PlumeMeshes[0]->GetComponentQuat().Equals(PreviousCard,.0001);
    const int64 FrozenWrites=FrameParamWrites-BeforeRecovery-RecoveryWrites;
    // Reconstruct the material set at the same clock, as happens when the vessel changes.
    InitializeDrivePlumes(VesselRoot);
    const int64 BeforeRebuild=FrameParamWrites;
    Set(.425,1,1);
    CheckPair(0,8);
    CheckPair(1,8);
    const int64 RebuildWrites=FrameParamWrites-BeforeRebuild;
    DrivePlumes(Eye,Clock,Order,Port,Starboard,Balanced,VesselRoot);
    auto Report=MakeShared<FJsonObject>();
    Report->SetBoolField(TEXT("passed"),Correct&&CruiseWrites==80&&RecoveryWrites==2&&FrozenWrites==0&&RebuildWrites==4&&FacesCamera);
    Report->SetNumberField(TEXT("cruiseWrites60Ticks"),CruiseWrites);
    Report->SetNumberField(TEXT("recoveryWrites"),RecoveryWrites);
    Report->SetNumberField(TEXT("leftCardOnRecovery"),LeftCard);
    Report->SetNumberField(TEXT("leftConeOnRecovery"),LeftCone);
    Report->SetNumberField(TEXT("frozenWrites"),FrozenWrites);
    Report->SetNumberField(TEXT("newMaterialWrites"),RebuildWrites);
    Report->SetBoolField(TEXT("cameraFacingStillUpdates"),FacesCamera);
    Report->SetBoolField(TEXT("allVisibleFrameValuesMatch"),Correct);
    FString Json;
    FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Json));
    FFileHelper::SaveStringToFile(Json,*(FPaths::ProjectDir()/TEXT("Automation/Verification")/
        (TEXT("save_package_")+FrameAuditId)/TEXT("plume-frames.json")));
}
