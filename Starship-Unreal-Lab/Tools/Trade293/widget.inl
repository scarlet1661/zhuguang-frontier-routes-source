// Included only in the private test host. Walk the same Slate tree the trade tab builds.
public:
bool CheckOutlets293(const FString& Picture){
    Tab=TEXT("market");Rebuild();
    auto Click=[&](const FString& Name){auto Btn=AuditButtons.FindRef(Name).Pin();if(!Btn||!Btn->IsEnabled())return false;Btn->SimulateClick();return true;};
    const FString Key=TEXT("parts-outlets"),Full=TEXT("展开卖到哪里 · 4 U");
    if(!Click(Full)||!ExpandedContents.FindRef(Key).Contains(TEXT("本批成本 326 CR")))return false;
    if(!Click(TEXT("trade:parts:sell"))||!ExpandedContents.FindRef(Key).Contains(TEXT("本批成本 81 CR")))return false;
    for(int I=0;I<3;++I)if(!Click(TEXT("+")))return false;
    if(!Click(TEXT("trade:parts:sell"))||!ExpandedContents.FindRef(Key).Contains(TEXT("本批成本 326 CR")))return false;
    // Ensure the comparison is physically below the executable quote, and is present once.
    TArray<FString> Captions;
    TFunction<void(TSharedRef<SWidget>)> Visit=[&](TSharedRef<SWidget> W){
        if(!W->GetVisibility().IsVisible())return;
        if(W->GetTypeAsString()==TEXT("STextBlock"))Captions.Add(StaticCastSharedRef<STextBlock>(W)->GetText().ToString());
        auto Children=W->GetChildren();for(int I=0;I<Children->Num();++I)Visit(Children->GetChildAt(I));
    };
    Visit(Root.ToSharedRef());
    const int Confirm=Captions.Find(TEXT("确认交易")),Outlets=Captions.Find(TEXT("收起卖到哪里 · 4 U"));
    if(Confirm==INDEX_NONE||Outlets<=Confirm||!Captions.Contains(TEXT("买后 -1"))||!ExpandedContents.FindRef(Key).Contains(TEXT("780 / +454")))return false;
    if(Picture.IsEmpty())return true;
    if(!Scroll.IsValid())return false;
    FAssetCompilingManager::Get().FinishAllCompilation();
    IStreamingManager::Get().StreamAllResources(5.f);
    FlushRenderingCommands();
    TSharedRef<SWidget> Widget=AsShared();
    const FVector2D Size(1920,1080);
    auto* RT=FWidgetRenderer::CreateTargetFor(Size,TF_Bilinear,true);
    if(!RT)return false;
    FWidgetRenderer* Renderer=new FWidgetRenderer(true);
    for(int I=0;I<8;++I){
        if(I==2){if(!Click(TEXT("收起卖到哪里 · 4 U"))||!Click(Full))return false;}
        GFrameCounter++;Renderer->DrawWidget(RT,Widget,Size,1.f/30.f);FlushRenderingCommands();
    }
    TArray<FColor> Pixels;
    FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
    const bool Read=RT->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags);
    BeginCleanup(Renderer);FlushRenderingCommands();
    if(!Read||Pixels.Num()!=1920*1080)return false;
    for(auto& Pixel:Pixels)Pixel.A=255;
    TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(1920,1080,Pixels,PNG);
    if(!FFileHelper::SaveArrayToFile(PNG,*Picture))return false;
    const auto& Content=PartsOutletsRows.Pin()->GetCachedGeometry();
    const auto& View=Scroll->GetCachedGeometry();
    const auto Y=Content.GetAbsolutePosition().Y,EndY=Y+Content.GetAbsoluteSize().Y;
    UE_LOG(LogTemp,Display,TEXT("OUTLETS293 content [%.1f,%.1f] visible [%.1f,%.1f]"),Y,EndY,View.GetAbsolutePosition().Y,View.GetAbsolutePosition().Y+View.GetAbsoluteSize().Y);
    return Y>=View.GetAbsolutePosition().Y-1&&EndY<=View.GetAbsolutePosition().Y+View.GetAbsoluteSize().Y+1;
}
bool NoOutlets293(){Tab=TEXT("market");Rebuild();return !SectionNames.Contains(TEXT("parts-outlets"));}
private:
