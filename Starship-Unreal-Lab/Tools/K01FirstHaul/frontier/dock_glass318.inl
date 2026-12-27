// A seated operator cannot move the camera behind the docked monitor.
// Keep that view at full resolution. For this docked page reuse only the last
// pre-Slate world colour, never the terminal, text, or the moving bay image.
// No CPU readback, viewport read outside the game, or global quality change.
struct FDockGlass318 {
    explicit FDockGlass318(FIntPoint Extent):Size(Extent){}
    const FIntPoint Size;
    FTextureRHIRef Image;                 // render thread only
    std::atomic<bool> Ready{false};
};
TSharedPtr<FDockGlass318,ESPMode::ThreadSafe> Glass318;
TWeakObjectPtr<UGameViewportClient> DockViewport318;
FDelegateHandle Begin318,Finish318;
FQuat Direction318=FQuat::Identity;
FVector Position318=FVector::ZeroVector;
bool Requested318=false,Reuse318=false,Backing318=false;

bool OnMonitor318() const {
    if(!Runtime.IsValid()||!Runtime->Game||!LivePane.IsValid()||Bench!=EBench::Work||
       RepairSection||ExtraServices||WFEntry::IsCovering()||!BayEye.IsValid())return false;
    const auto& g=*Runtime->Game;
    return g.Started&&g.Seated&&!g.External&&!g.Paused&&!g.Flight.State.Dock.IsEmpty()&&
           !g.Cargo.UsesCustomRig();
}
void BeforeWorld318(){
    const bool Requested=Requested318;
    Requested318=false;
    auto* Owner=DockViewport318.Get();
    if(!Owner)return;
    FViewport* Surface=Owner->GetGameViewport();
    Backing318=Surface && !Owner->bDisableWorldRendering&&OnMonitor318()&&
        Owner->GetWorld()==Runtime->GetWorld()&&GEngine&&!GEngine->IsStereoscopic3D(Surface)&&
        Owner->GetWorld()->GetNumPlayerControllers()==1&&FApp::CanEverRender();
    if(!Backing318){
        Glass318.Reset();
        if(Requested&&LivePane.IsValid()&&BayEye.IsValid())BayEye->CaptureSceneDeferred();
        return;
    }
    const FIntPoint Size=Surface->GetSizeXY();
    if(!Glass318||Glass318->Size!=Size){
        Glass318=MakeShared<FDockGlass318,ESPMode::ThreadSafe>(Size);
    }
    // The world, sound, input and live feed all continue. Only the glass
    // under the 96.9% overlay can hold still. Keep cuts and seat motion live.
    auto* PC318=Owner->GetWorld()->GetFirstPlayerController();
    FVector Eye318=FVector::ZeroVector;
    FRotator Facing318=FRotator::ZeroRotator;
    if(PC318)PC318->GetPlayerViewPoint(Eye318,Facing318);
    const auto Heading318=Facing318.Quaternion();
    if(!Glass318->Ready.load()||!PC318||!Position318.Equals(Eye318,.5)||
       Direction318.AngularDistance(Heading318)>.002){
        Position318=Eye318;
        Direction318=Heading318;
        if(Requested)BayEye->CaptureSceneDeferred();
        return;
    }
    if(Requested)BayEye->CaptureScene();
    Reuse318=true;
    Owner->bDisableWorldRendering=true;
}
void AfterWorld318(){
    auto* Owner=DockViewport318.Get();
    const bool Reuse=Reuse318;
    Reuse318=false;
    if(Owner&&Reuse)Owner->bDisableWorldRendering=false;
    if(!Backing318)return;
    Backing318=false;
    if(!Owner||!Owner->GetGameViewport()||!Glass318)return;
    FViewport* Surface=Owner->GetGameViewport();
    ENQUEUE_RENDER_COMMAND(KeepDockUnderlay318)(
        [Surface,Cache=Glass318,Reuse](FRHICommandListImmediate& Cmd){
            const auto& Target=Surface->GetRenderTargetTexture();
            if(!Target||Target->GetSizeXY()!=Cache->Size||Target->GetNumSamples()!=1||
               Target->GetNumMips()!=1||Target->GetDesc().ArraySize!=1){
                Cache->Ready.store(false);
                return;
            }
            if(!Cache->Image||Cache->Image->GetFormat()!=Target->GetFormat()){
                Cache->Ready.store(false);
                if(Reuse)return;
                Cache->Image=Cmd.CreateTexture(FRHITextureCreateDesc::Create2D(
                    TEXT("DockUnderlay318"),Cache->Size,Target->GetFormat())
                    .SetFlags(ETextureCreateFlags::ShaderResource)
                    .SetInitialState(ERHIAccess::CopyDest));
            }
            if(!Cache->Image)return;
            FRHITexture* From=Reuse?Cache->Image.GetReference():Target.GetReference();
            FRHITexture* To=Reuse?Target.GetReference():Cache->Image.GetReference();
            Cmd.Transition(FRHITransitionInfo(From,ERHIAccess::Unknown,ERHIAccess::CopySrc));
            Cmd.Transition(FRHITransitionInfo(To,ERHIAccess::Unknown,ERHIAccess::CopyDest));
            Cmd.CopyTexture(From,To,FRHICopyTextureInfo());
            Cmd.Transition(FRHITransitionInfo(Target,ERHIAccess::Unknown,ERHIAccess::RTV));
            Cmd.Transition(FRHITransitionInfo(Cache->Image,ERHIAccess::Unknown,ERHIAccess::SRVMask));
            Cache->Ready.store(true);
        });
}
void Release318(){
    if(auto* Owner=DockViewport318.Get()){
        if(Reuse318)Owner->bDisableWorldRendering=false;
        Owner->OnBeginDraw().Remove(Begin318);
        Owner->OnEndDraw().Remove(Finish318);
    }
    DockViewport318.Reset();Glass318.Reset();
    Reuse318=Backing318=Requested318=false;
}
public:
virtual ~SWayfarerClient()override{Release318();}
private:
void DrawMonitor318(USceneCaptureComponent2D* Camera){
    auto* Owner=Runtime->GetWorld()->GetGameViewport();
    if(!Owner||GIsEditor||!Owner->GetGameViewport()||!OnMonitor318()){
        Camera->CaptureSceneDeferred();
        return;
    }
    if(DockViewport318.Get()!=Owner){
        Release318();
        DockViewport318=Owner;
        Begin318=Owner->OnBeginDraw().AddSP(this,&SWayfarerClient::BeforeWorld318);
        Finish318=Owner->OnEndDraw().AddSP(this,&SWayfarerClient::AfterWorld318);
    }
    Requested318=true;
}
