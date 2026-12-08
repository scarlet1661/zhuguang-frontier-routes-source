// Sample the game widgets directly. The 3D commandlet does not create in-world UMG.
static bool CapturePanels296(FWayfarerGameplay& Game,UFont* Font,const FString& Directory)
{
    if(!Game.ChooseDestination(TEXT("relay"))||!Game.Travel())return false;
    Game.External=false;Game.Seated=true;
    for(int Frame=0;Frame<150;++Frame)Game.TickNavigation(1.f/30.f,true);
    const auto Snapshot=WFUI225::Read(Game);
    if(Snapshot.Docked||!Snapshot.DynamicVisible)return false;
    const FVector2D Size(1024,512);
    auto* Target=FWidgetRenderer::CreateTargetFor(Size,TF_Bilinear,true);
    if(!Target)return false;
    auto* Renderer=new FWidgetRenderer(true);
    ON_SCOPE_EXIT{BeginCleanup(Renderer);FlushRenderingCommands();};
    for(int Screen=0;Screen<3;++Screen){
        auto Widget=SNew(SWayfarerInstrument225).Font(Font).Index(Screen);
        if(!Widget->Update(Snapshot))return false;
        for(int Frame=0;Frame<3;++Frame){
            ++GFrameCounter;
            Renderer->DrawWidget(Target,Widget,Size,1.f/30.f);
            FlushRenderingCommands();
        }
        TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
        if(!Target->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||Pixels.Num()!=1024*512)return false;
        for(auto& Pixel:Pixels)Pixel.A=255;
        TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(1024,512,Pixels,PNG);
        if(!FFileHelper::SaveArrayToFile(PNG,*(Directory/FString::Printf(TEXT("instrument-%d.png"),Screen))))return false;
    }
    return true;
}
