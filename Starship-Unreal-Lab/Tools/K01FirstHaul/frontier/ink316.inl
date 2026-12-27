// Decode immutable PNGs off the Slate/game thread. No UObjects, runtime
// pointers, brushes or references to a dying HUD may cross this boundary.
static TUniquePtr<FImage> ReadInk316(const FString& chart){
    TArray<uint8> packed;
    const auto encoded=EncodedInk316(chart);
    if(!FBase64::Decode(encoded,packed))return nullptr;
    auto pixels=MakeUnique<FImage>();
    if(!FImageUtils::DecompressImage(packed.GetData(),packed.Num(),*pixels))return nullptr;
    return pixels;
}
static void MountInk316(FChartStock& stock,const FImage& pixels){
    check(IsInGameThread());
    stock.Page.Reset(FImageUtils::CreateTexture2DFromImage(pixels));
    if(stock.Page.IsValid()){
        stock.Paper.ImageSize=FVector2f(float(stock.Page->GetSizeX()),float(stock.Page->GetSizeY()));
        stock.Paper.DrawAs=ESlateBrushDrawType::Image;
        stock.Paper.SetResourceObject(stock.Page.Get());
    }
}
int32 NextInk316=0;
FString WorkingInk316;
TFuture<TUniquePtr<FImage>> Sheet316;
void WarmInk316(){
    static const TCHAR* const Keys[]={TEXT("daylight"),TEXT("kestrel"),TEXT("lift"),TEXT("mesh"),
        TEXT("water"),TEXT("parts"),TEXT("food"),TEXT("medicine"),TEXT("ore"),TEXT("cold")};
    if(Sheet316.IsValid()){
        if(!Sheet316.IsReady())return;
        auto pixels=Sheet316.Consume();
        const FString cacheKey=FString(TEXT("DSK/"))+WorkingInk316;
        if(!pixels){UE_LOG(LogTemp,Error,TEXT("Failed reading terminal view %s"),*WorkingInk316);}
        else if(!PortCharts.Contains(cacheKey)){
            auto stock=MakeShared<FChartStock>();
            MountInk316(*stock,*pixels);
            if(stock->Page.IsValid())PortCharts.Add(cacheKey,MoveTemp(stock));
            else UE_LOG(LogTemp,Error,TEXT("Failed mounting terminal view %s"),*WorkingInk316);
        }
    }
    if(NextInk316>=int32(UE_ARRAY_COUNT(Keys))||!FApp::CanEverRender()||!Runtime.IsValid()||!Runtime->Game)return;
    const auto& g=*Runtime->Game;
    if(g.Flight.State.Dock.IsEmpty()||(!g.Seated&&!WFEntry::IsCovering())||
        !FModuleManager::Get().IsModuleLoaded(TEXT("ImageWrapper")))return;
    while(NextInk316<int32(UE_ARRAY_COUNT(Keys))){
        WorkingInk316=Keys[NextInk316++];
        if(PortCharts.Contains(FString(TEXT("DSK/"))+WorkingInk316))continue;
        Sheet316=Async(EAsyncExecution::ThreadPool,[chart=WorkingInk316](){return ReadInk316(chart);});
        return;
    }
}
const FSlateBrush* Image245(const FString& Key){
    auto& Print=PortCharts.FindOrAdd(FString(TEXT("DSK/"))+Key);
    if(!Print.IsValid()){
        Print=MakeShared<FChartStock>();
        // A very early click or another chart uses the original synchronous
        // path. Never wait on a worker, drop the first draw or replace a live brush.
        auto pixels=ReadInk316(Key);
        if(pixels)MountInk316(*Print,*pixels);
        if(!Print->Page.IsValid())UE_LOG(LogTemp,Error,TEXT("Missing terminal view %s"),*Key);
    }
    return Print->Page.IsValid()?&Print->Paper:FCoreStyle::Get().GetBrush(TEXT("NoBrush"));
}
