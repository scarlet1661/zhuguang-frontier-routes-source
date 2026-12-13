// One live feed on the hold page of the K-01 deck. Uses the actual hold, rover
// and received cases. No duplicate scene, no fixed timer for a transfer.
TWeakObjectPtr<USceneCaptureComponent2D> BayEye;
TStrongObjectPtr<UTextureRenderTarget2D> BayPixels;
FSlateBrush BayPhoto;
TWeakPtr<SImage> LivePane;
double LastBayImage=-1.;
bool SideFeed=false,ReceivingFeed=false,ImageReady=false;

void BayView298(TSharedRef<SVerticalBox> Middle){
    if(Runtime->Game->Cargo.UsesCustomRig() || !IsValid(Runtime->Cargo.Get()))return;
    TSharedPtr<SImage> ImageWidget;
    auto Legend=Dynamic([this](){if(!SideFeed)return FString(TEXT("舱内货位"));
        if(ReceivingFeed)return FString(TEXT("仓库交接区"));
        return FString(Runtime->Game->Cargo.RoverPosition.X>10?TEXT("转运通道"):TEXT("右舷货梯"));},17);
    Legend->SetAutoWrapText(false);
    const auto Contents=SNew(SOverlay)
        +SOverlay::Slot()[SAssignNew(ImageWidget,SImage).Image(&BayPhoto)]
        +SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(12,10)[
            SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(10,4))[
                Legend
            ]
        ];
    // In the rear camera's field of view only the front two rails read clearly.
    // A box on the forks is attributed to the truck, not the rail behind it.
    for(int Slot=0;Slot<2;Slot++){
        auto QuantityMark=Dynamic([this,Slot](){
            const auto& M=Runtime->Game->Cargo;
            const int32 Count=M.BayUnitsOnBoard(Slot);
            if(M.BayMoving(Slot) && M.CarrierVisible)
                return FString::Printf(TEXT("车上  %d U"),M.Carrier.Units);
            return FString::Printf(TEXT("货位 %d   %d U"),Slot+1,Count);
        },18);
        QuantityMark->SetAutoWrapText(false);
        Contents->AddSlot().HAlign(Slot?HAlign_Right:HAlign_Left).VAlign(VAlign_Bottom).Padding(27,7)[
            SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(9,3))
            .Visibility_Lambda([this,Slot](){
                if(SideFeed||!Runtime.IsValid()||!Runtime->Game)return EVisibility::Collapsed;
                const auto& M=Runtime->Game->Cargo;
                return M.BayUnitsOnBoard(Slot)>0 || (M.BayMoving(Slot)&&M.CarrierVisible)
                       ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
            })[QuantityMark]
        ];
    }
    LivePane=ImageWidget;
    Middle->AddSlot().AutoHeight().Padding(0,6,0,6)[
        SNew(SBox).HeightOverride(348).Visibility(EVisibility::HitTestInvisible)[Contents]
    ];
    ImageReady=false;
}

void RefreshBayImage(double Now){
    // Let the first offscreen target and its rendering pipeline initialise with
    // the ship while the entry cover is up, never on the first transfer click.
    const bool Prime=!BayPixels && TitleSurface.IsValid() && WFEntry::IsCovering();
    auto Pane=LivePane.Pin();
    if((!Pane&&!Prime) || !Runtime.IsValid() || !Runtime->Game ||
       !IsValid(Runtime->Cargo.Get()) || (Runtime->Game->Paused&&!Prime))return;
    const auto& Model=Runtime->Game->Cargo;
    if(Model.UsesCustomRig())return;
    const bool Side=Prime || (Model.Busy() && Model.RoverPosition.X>(SideFeed?4.6f:5.2f));
    const bool Receiving=Prime || (Side && Model.RoverPosition.X>(ReceivingFeed?19.8f:20.8f));
    const bool Cut=!ImageReady || SideFeed!=Side || Receiving!=ReceivingFeed;
    if(!Cut && Now-LastBayImage < (Model.Busy()&&!Model.Waiting?.065:.52))return;
    if(!BayPixels){
        BayPixels.Reset(NewObject<UTextureRenderTarget2D>());
        BayPixels->ClearColor=FLinearColor(.012f,.017f,.019f,1);
        BayPixels->InitCustomFormat(840,348,PF_B8G8R8A8,false);
        BayPixels->UpdateResourceImmediate(true);
        BayPhoto.ImageSize=FVector2D(840,348);
        BayPhoto.SetResourceObject(BayPixels.Get());
    }
    auto* Feed=BayEye.Get();
    if(!Feed || Feed->GetOwner()!=Runtime->Cargo.Get()){
        if(Feed)Feed->DestroyComponent();
        Feed=NewObject<USceneCaptureComponent2D>(Runtime->Cargo.Get());
        Feed->SetMobility(EComponentMobility::Movable);
        Feed->bCaptureEveryFrame=false;
        Feed->bCaptureOnMovement=false;
        Feed->CaptureSource=ESceneCaptureSource::SCS_FinalColorLDR;
        Feed->ShowFlags.SetMotionBlur(false);
        Feed->ShowFlags.SetTemporalAA(false);
        Feed->ShowFlags.SetBloom(false);
        Feed->ShowFlags.SetLensFlares(false);
        Feed->ShowFlags.SetFog(false);
        Feed->ShowFlags.SetVolumetricFog(false);
        Feed->MaxViewDistanceOverride=4300.f;
        Feed->TextureTarget=BayPixels.Get();
        auto& PP=Feed->PostProcessSettings;
        PP.bOverride_AutoExposureMethod=true;PP.AutoExposureMethod=EAutoExposureMethod::AEM_Manual;
        PP.bOverride_AutoExposureBias=true;PP.AutoExposureBias=0;
        PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true;PP.AutoExposureApplyPhysicalCameraExposure=false;
        PP.bOverride_DynamicGlobalIlluminationMethod=true;PP.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::None;
        PP.bOverride_ReflectionMethod=true;PP.ReflectionMethod=EReflectionMethod::None;
        PP.bOverride_AmbientOcclusionIntensity=true;PP.AmbientOcclusionIntensity=0;
        Feed->SetupAttachment(Runtime->Cargo->GetRootComponent());
        Feed->RegisterComponent();
        BayEye=Feed;
    }
    SideFeed=Side;ReceivingFeed=Receiving;
    // The dock camera is fixed over the maintenance lane. Pan to follow the
    // transfer, keeping the warehouse threshold or the lift in the frame.
    const FVector Arm=Receiving?FVector(0,1684,224):FVector(-736,1332,260);
    const FVector CartSpot=Receiving?FVector(0,2600,-72.):FVector(0,FMath::Clamp(Model.RoverPosition.X*100.,514.,2070.),56.+Model.LiftHeight*95.);
    Feed->FOVAngle=Receiving?52.f:(Side?60.f:106.f);
    Feed->SetRelativeLocationAndRotation(Side?Arm:FVector(-667,0,211),
        Side?(CartSpot-Arm).Rotation():FRotator(-25,0,0));
    // Batch component updates with the main view. Don't flush the entire new
    // pallet and the cart twice during the single frame where the job starts.
    Feed->CaptureSceneDeferred();
    ImageReady=Pane.IsValid();
    LastBayImage=Now;
    if(Pane)Pane->Invalidate(EInvalidateWidgetReason::Paint);
}
