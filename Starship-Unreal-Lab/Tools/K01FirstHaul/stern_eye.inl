// The stationary ship frame is shared with the forward windscreen. WorldFrame
// turns outside it. A fixed lens on the upper sill sees the actual loading deck,
// not a second, animated representation of the approach.
void AWayfarerCabinPresentation::SampleStern(const FWayfarerGameplay& Game,
    const WFUI225::FSnapshot& S,float Delta)
{
    const bool Use=HelmModuleCount>0 && Game.Seated && !Game.External &&
        !S.Cold && !S.Docked && S.HasBerthPlot && !S.EncounterOwnsHelm &&
        S.Guide.Valid && S.Guide.Kind==TEXT("berth") && S.Segment==TEXT("approach") &&
        S.BerthDelta.Z<0 && S.Guide.Distance<165. &&
        FMath::Abs(S.Guide.RightDegrees)>107. && FMath::Abs(S.Guide.UpDegrees)<57.;
    SternDirty=false;
    if(!Use){
        SternPhase=0;
        return;
    }
    // A held simulation retains its last valid image. No capture in the
    // menu, during a save failure or if a different deck has taken over.
    if(!S.DynamicVisible || Game.Paused || Delta<=0)return;
    if(!SternView){
        SternPixels=NewObject<UTextureRenderTarget2D>(this);
        SternPixels->ClearColor=FLinearColor(.005f,.009f,.011f,1.f);
        // 2:1 Slate atlas on a narrower physical instrument. Use the active
        // physical rectangle (not atlas UV aspect) for the projection.
        SternPixels->InitCustomFormat(448,304,PF_B8G8R8A8,false);
        SternPixels->UpdateResourceImmediate(true);
        auto* Eye=NewObject<USceneCaptureComponent2D>(this);
        Eye->SetupAttachment(RootComponent);
        Eye->SetMobility(EComponentMobility::Movable);
        Eye->bCaptureEveryFrame=false;
        Eye->bCaptureOnMovement=false;
        Eye->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
        Eye->ShowFlags.SetMotionBlur(false);
        Eye->ShowFlags.SetTemporalAA(false);
        Eye->ShowFlags.SetLensFlares(false);
        Eye->ShowFlags.SetBloom(false);
        Eye->ShowFlags.SetVolumetricFog(false);
        Eye->MaxViewDistanceOverride=35000.f;
        Eye->FOVAngle=88.f;
        Eye->TextureTarget=SternPixels;
        auto& PP=Eye->PostProcessSettings;
        PP.bOverride_AutoExposureMethod=true;
        PP.AutoExposureMethod=EAutoExposureMethod::AEM_Manual;
        PP.bOverride_AutoExposureBias=true;PP.AutoExposureBias=0;
        PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true;PP.AutoExposureApplyPhysicalCameraExposure=false;
        PP.bOverride_DynamicGlobalIlluminationMethod=true;PP.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::None;
        PP.bOverride_ReflectionMethod=true;PP.ReflectionMethod=EReflectionMethod::None;
        PP.bOverride_AmbientOcclusionIntensity=true;PP.AmbientOcclusionIntensity=0;
        Eye->SetRelativeLocationAndRotation(FVector(-1214.,0.,244.),FRotator(-8.,180.,0.));
        Eye->RegisterComponent();
        SternView=Eye;
    }
    if(SternPhase==1 && GFrameCounter>FirstSternFrame){
        // Only put a target on the physical LCD after a rendered frame.
        SternPhase=2;
        SternDirty=true;
    }
    const float Period=1.f/18.f;
    SternAge+=Delta;
    if(SternPhase==0 || SternAge>=Period){
        if(SternPhase==0){
            FirstSternFrame=GFrameCounter;
            SternPhase=1;
            SternAge=0;
        }else{
            SternAge=FMath::Fmod(SternAge,Period);
            SternDirty=true;
        }
        SternView->CaptureSceneDeferred();
    }
}
