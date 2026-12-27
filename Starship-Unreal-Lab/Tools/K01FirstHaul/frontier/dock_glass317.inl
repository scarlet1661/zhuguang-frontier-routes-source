// A seated operator cannot move the camera behind the docked monitor.
// Keep that view at full resolution. On monitor updates reuse only the last
// pre-Slate world colour, never the terminal, text, or the moving bay image.
// No CPU readback, viewport read outside the game, or global quality change.
struct FDockGlass317 {
    explicit FDockGlass317(FIntPoint Extent):Size(Extent){}
    const FIntPoint Size;
    FTextureRHIRef Image;                 // render thread only
    std::atomic<bool> Ready{false};
};
TSharedPtr<FDockGlass317,ESPMode::ThreadSafe> Glass317;
TWeakObjectPtr<UGameViewportClient> DockViewport317;
FDelegateHandle Begin317,Finish317;
double Painted317=-1.;
bool Requested317=false,Reuse317=false,Backing317=false;

bool OnMonitor317() const {
    if(!Runtime.IsValid()||!Runtime->Game||!LivePane.IsValid()||Bench!=EBench::Work||
       RepairSection||ExtraServices||WFEntry::IsCovering()||!BayEye.IsValid())return false;
    const auto& g=*Runtime->Game;
    return g.Started&&g.Seated&&!g.External&&!g.Paused&&!g.Flight.State.Dock.IsEmpty()&&
           !g.Cargo.UsesCustomRig()&&g.Cargo.Busy();
}
void BeforeWorld317(){
    const bool Requested=Requested317;
    Requested317=false;
    auto* Owner=DockViewport317.Get();
    if(!Owner)return;
    FViewport* Surface=Owner->GetGameViewport();
    Backing317=Surface && !Owner->bDisableWorldRendering&&OnMonitor317()&&
        Owner->GetWorld()==Runtime->GetWorld()&&GEngine&&!GEngine->IsStereoscopic3D(Surface)&&
        Owner->GetWorld()->GetNumPlayerControllers()==1&&FApp::CanEverRender();
    if(!Backing317){
        Glass317.Reset();
        if(Requested&&LivePane.IsValid()&&BayEye.IsValid())BayEye->CaptureSceneDeferred();
        return;
    }
    const FIntPoint Size=Surface->GetSizeXY();
    if(!Glass317||Glass317->Size!=Size){
        Glass317=MakeShared<FDockGlass317,ESPMode::ThreadSafe>(Size);
        Painted317=-1.;
    }
    if(!Requested)return;
    // Never reuse twice in a row; always draw normally on a change of size,
    // first use, a late frame or a view transition.
    if(!Glass317->Ready.load()||FPlatformTime::Seconds()-Painted317>.12){
        BayEye->CaptureSceneDeferred();
        return;
    }
    BayEye->CaptureScene();
    Painted317=-1.;
    Reuse317=true;
    Owner->bDisableWorldRendering=true;
}
void AfterWorld317(){
    auto* Owner=DockViewport317.Get();
    const bool Reuse=Reuse317;
    Reuse317=false;
    if(Owner&&Reuse)Owner->bDisableWorldRendering=false;
    if(!Backing317)return;
    Backing317=false;
    if(!Owner||!Owner->GetGameViewport()||!Glass317)return;
    FViewport* Surface=Owner->GetGameViewport();
    if(!Reuse)Painted317=FPlatformTime::Seconds();
    ENQUEUE_RENDER_COMMAND(KeepDockUnderlay317)(
        [Surface,Cache=Glass317,Reuse](FRHICommandListImmediate& Cmd){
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
                    TEXT("DockUnderlay317"),Cache->Size,Target->GetFormat())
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
void Release317(){
    if(auto* Owner=DockViewport317.Get()){
        if(Reuse317)Owner->bDisableWorldRendering=false;
        Owner->OnBeginDraw().Remove(Begin317);
        Owner->OnEndDraw().Remove(Finish317);
    }
    DockViewport317.Reset();Glass317.Reset();
    Reuse317=Backing317=Requested317=false;
}
public:
virtual ~SWayfarerClient()override{Release317();}
private:
void DrawMonitor317(USceneCaptureComponent2D* Camera,bool Cut){
    auto* Owner=Runtime->GetWorld()->GetGameViewport();
    if(!Owner||GIsEditor||!Owner->GetGameViewport()||Cut||!OnMonitor317()){
        Camera->CaptureSceneDeferred();
        return;
    }
    if(DockViewport317.Get()!=Owner){
        Release317();
        DockViewport317=Owner;
        Begin317=Owner->OnBeginDraw().AddSP(this,&SWayfarerClient::BeforeWorld317);
        Finish317=Owner->OnEndDraw().AddSP(this,&SWayfarerClient::AfterWorld317);
    }
    Requested317=true;
}
