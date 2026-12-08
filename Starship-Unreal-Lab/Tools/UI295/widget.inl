// Test-host only. Simulate clicks on the actual widgets; gameplay still owns transactions.
public:
bool Click295(const FString& Name){
    auto W=AuditButtons.FindRef(Name).Pin();
    if(!W||!W->IsEnabled())return false;
    W->SimulateClick();return true;
}
bool Expect295(bool Ok,const TCHAR* What){
    if(!Ok)UE_LOG(LogTemp,Error,TEXT("UI295: %s"),What);
    return Ok;
}
bool HasText295(const FString& Text) const{
    TFunction<bool(TSharedRef<SWidget>)> Has=[&](TSharedRef<SWidget> W){
        if(!W->GetVisibility().IsVisible())return false;
        if(W->GetTypeAsString()==TEXT("STextBlock")&&StaticCastSharedRef<STextBlock>(W)->GetText().ToString()==Text)return true;
        auto C=W->GetChildren();
        for(int I=0;I<C->Num();++I)if(Has(C->GetChildAt(I)))return true;
        return false;
    };
    return Has(Root.ToSharedRef());
}
bool CheckOutlets293(const FString& Picture){
    Tab=TEXT("market");Rebuild();
    const auto Key=TEXT("parts-outlets");
    if(!Expect295(Click295(TEXT("展开比较港口 · 4 U"))&&HasText295(TEXT("274"))&&HasText295(TEXT("约 780")) ,TEXT("browse compares whole batch including local price")))return false;
    if(!Expect295(Click295(TEXT("trade:parts:sell"))&&TradeSummary.IsValid()&&!HasText295(TEXT("274"))&&I(TradePanel.Quote,"cost")==81,TEXT("partial quote compares only selected quantity")))return false;
    if(!Click295(TEXT("取消报价"))||TradePanel.Quote||!HasText295(TEXT("274")))return false;
    for(int I=0;I<3;++I)if(!Click295(TEXT("+")))return false;
    if(!Expect295(Click295(TEXT("trade:parts:sell"))&&HasText295(TEXT("确认卖出 4 U"))&&HasText295(TEXT("应收  274 CR\n本批亏损  52 CR"))&&
        HasText295(TEXT("约 +454"))&&!HasText295(TEXT("274"))&&!HasText295(TEXT("买后 -1")),TEXT("quote has one current buyer and optional remote estimates")))return false;
    if(Picture.IsEmpty())return true;
    FAssetCompilingManager::Get().FinishAllCompilation();
    IStreamingManager::Get().StreamAllResources(5.f);FlushRenderingCommands();
    const FVector2D Size(1920,1080);
    auto* RT=FWidgetRenderer::CreateTargetFor(Size,TF_Bilinear,true);if(!RT)return false;
    auto* Renderer=new FWidgetRenderer(true);
    ON_SCOPE_EXIT{BeginCleanup(Renderer);FlushRenderingCommands();};
    const auto Draw=[&](){++GFrameCounter;Renderer->DrawWidget(RT,AsShared(),Size,1.f/30.f);FlushRenderingCommands();};
    Draw();if(!Click295(TEXT("收起比较港口 · 4 U"))||!Click295(TEXT("展开比较港口 · 4 U")))return false;
    for(int I=0;I<8;++I)Draw();
    auto Section=PartsOutletsRows.Pin();if(!Section||!Scroll)return false;
    const auto& View=Scroll->GetCachedGeometry();const auto& Rows=Section->GetCachedGeometry();
    UE_LOG(LogTemp,Display,TEXT("UI295 comparison %.1f..%.1f / viewport %.1f..%.1f"),Rows.GetAbsolutePosition().Y,Rows.GetAbsolutePosition().Y+Rows.GetAbsoluteSize().Y,View.GetAbsolutePosition().Y,View.GetAbsolutePosition().Y+View.GetAbsoluteSize().Y);
    const bool Fits=Rows.GetAbsoluteSize().Y>0&&Rows.GetAbsolutePosition().Y>=View.GetAbsolutePosition().Y-1&&
        Rows.GetAbsolutePosition().Y+Rows.GetAbsoluteSize().Y<=View.GetAbsolutePosition().Y+View.GetAbsoluteSize().Y+1;
    TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
    if(!RT->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||Pixels.Num()!=1920*1080)return false;
    for(auto& Pixel:Pixels)Pixel.A=255;
    TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(1920,1080,Pixels,PNG);
    return FFileHelper::SaveArrayToFile(PNG,*Picture)&&Expect295(Fits,TEXT("comparison is within the scroll viewport"));
}
bool NoOutlets293(){if(Layout.Workbenches)WorkbenchInput(EKeys::F2);else{Tab=TEXT("market");Rebuild();}return !SectionNames.Contains(TEXT("parts-outlets"));}
bool Transaction295(){
    if(Layout.Workbenches)return Trade298Audit();
    Tab=TEXT("market");Quantity=4;Rebuild();
    auto& G=*Runtime->Game;const FString Before=Json(G.Session.Data()),Path=Runtime->Save->Path();
    const int Balance=I(G.Session.Data(),"credits");
    FString DiskBefore,DiskAfter;if(!FFileHelper::LoadFileToString(DiskBefore,*Path))return false;
    if(!Click295(TEXT("trade:parts:sell"))||!Click295(TEXT("取消报价"))||TradePanel.CanConfirm(G)||Before!=Json(G.Session.Data()))return false;
    if(!Click295(TEXT("trade:parts:sell")))return false;
    {
        TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
        if(!Lock||!Click295(TEXT("trade:confirm")))return false;
    }
    if(!Expect295(!TradePanel.Feedback.IsEmpty()&&HasText295(TEXT("重新报价"))&&!Click295(TEXT("trade:confirm"))&&
        FFileHelper::LoadFileToString(DiskAfter,*Path)&&DiskAfter==DiskBefore&&Before==Json(G.Session.Data()),TEXT("failed save consumed quote; balance, cargo and bytes preserved")))return false;
    if(!Click295(TEXT("重新报价"))||Before!=Json(G.Session.Data())||!Click295(TEXT("trade:confirm")))return false;
    const auto D=G.Session.Data();
    return Expect295(HasText295(TEXT("已成交"))&&!Click295(TEXT("trade:confirm"))&&I(D,"credits")==Balance+274&&I(M(M(M(D,"economy"),"hold"),"parts"),"units")==0&&
        FFileHelper::LoadFileToString(DiskAfter,*Path)&&Json(FWayfarerSaveStore::Decode(DiskAfter))==Json(D),TEXT("explicit requote commits exactly once and persists"));
}
bool Helm295(){
    auto& G=*Runtime->Game;
    if(!G.ChooseDestination(TEXT("relay")))return false;
    if(Layout.Workbenches){if(!DepartFromWork310())return false;}
    else if(!G.Travel())return false;
    G.External=false;G.Seated=true;Rebuild();
    if(Layout.Workbenches){
        WorkbenchInput(EKeys::F2);if(Bench!=EBench::Helm)return false;
        WorkbenchInput(EKeys::F3);if(Bench!=EBench::Work||!HasText295(TEXT("维修")))return false;
        WorkbenchInput(EKeys::Escape);G.External=true;Rebuild();
        return Bench==EBench::Helm&&Click295(TEXT("stop"))&&!UI.Auto&&WorkbenchInput(EKeys::C)&&UI.Auto;
    }
    if(!Expect295(CompactFlight()&&CompactSummary().IsEmpty()&&FlightStrip().IsEmpty()&&AuditButtons.Contains(TEXT("船务"))&&!HasText295(TEXT("展开冷链风险")),TEXT("normal cockpit leaves the readouts on the instrument")))return false;
    if(!Click295(TEXT("船务"))||!HasText295(TEXT("账本"))||!Click295(TEXT("收起船务")))return false;
    G.External=true;Rebuild();
    if(!Expect295(CompactSummary().Contains(UI.Destination)&&CompactSummary().Contains(UI.Mode)&&FlightStrip().IsEmpty(),TEXT("exterior owns one destination and mode")))return false;
    if(!Click295(TEXT("stop")))return false;
    return Expect295(!UI.Auto&&Click295(TEXT("travel"))&&UI.Auto,TEXT("real stop and one-click navigator resume"));
}
private:
