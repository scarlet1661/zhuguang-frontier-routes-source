bool Check298(const FString& Picture){
    if(!Expect295(WorkbenchInput(EKeys::F2)&&Bench==EBench::Dock&&HasText295(TEXT("工程配件")),TEXT("F2 opens the actual C2 dock bench")))return false;
    WorkbenchInput(EKeys::Down);if(Good298==TEXT("parts"))return false;
    WorkbenchInput(EKeys::Up);if(Good298!=TEXT("parts")||Quantity!=4)return false;
    if(!Click295(TEXT("qty:-"))||!Click295(TEXT("trade:parts:sell"))||I(TradePanel.Quote,"qty")!=3)return false;
    if(!WorkbenchInput(EKeys::Escape)||TradePanel.Quote||!Click295(TEXT("qty:+")))return false;
    if(!WorkbenchInput(EKeys::Enter)||!HasText295(TEXT("274 CR"))||!HasText295(TEXT("326 CR"))||!HasText295(TEXT("-52 CR")))return false;
    if(!Click295(TEXT("展开比较港口 · 4 U"))||!HasText295(TEXT("约 780")))return false;
    if(Picture.IsEmpty())return true;
    FAssetCompilingManager::Get().FinishAllCompilation();FlushRenderingCommands();
    auto* Renderer=new FWidgetRenderer(true);ON_SCOPE_EXIT{BeginCleanup(Renderer);FlushRenderingCommands();};
    for(int H:{1080,720}){
        const int W=H*16/9;const FVector2D Size(W,H);
        auto* Target=FWidgetRenderer::CreateTargetFor(Size,TF_Bilinear,true);if(!Target)return false;
        for(int I=0;I<4;++I){++GFrameCounter;Renderer->DrawWidget(Target,AsShared(),Size,1.f/30.f);FlushRenderingCommands();}
        const auto Confirm=AuditButtons.FindRef(TEXT("trade:confirm")).Pin();
        if(!Confirm)return false;
        const auto& Geo=Confirm->GetCachedGeometry();const auto Min=Geo.GetAbsolutePosition();const auto Max=Min+Geo.GetAbsoluteSize();
        if(Min.X<0||Min.Y<0||Max.X>W+1||Max.Y>H+1||Geo.GetAbsoluteSize().Y<19)return false;
        TArray<FColor> Pixels;FReadSurfaceDataFlags Flags(RCM_UNorm);Flags.SetLinearToGamma(false);
        if(!Target->GameThread_GetRenderTargetResource()->ReadPixels(Pixels,Flags)||Pixels.Num()!=W*H)return false;
        for(auto& P:Pixels)P.A=255;
        TArray64<uint8> PNG;FImageUtils::PNGCompressImageArray(W,H,Pixels,PNG);
        const FString File=H==1080?Picture:FPaths::GetPath(Picture)/TEXT("trade-720.png");
        if(!FFileHelper::SaveArrayToFile(PNG,*File))return false;
    }
    return true;
}
// Null-renderer coverage while a player's game owns the GPU. All writes go to
// the enclosing audit's disposable fixture, including the refused departure.
bool DepartFromWork310(){
    auto& G=*Runtime->Game;
    if(!G.Trade(G.Session.Quote(TEXT("parts"),4,false))||!G.Cargo.Busy())return false;
    WorkbenchInput(EKeys::F3);
    for(int I=0;I<4400&&!G.Cargo.FinalReturn()&&G.Cargo.Busy();++I)G.Cargo.Tick(.05f,true);
    if(!Expect295(G.Cargo.FinalReturn()&&!G.Cargo.PendingUnits()&&WorkbenchInput(EKeys::C)&&Bench==EBench::Work&&
        !G.Flight.Cruise&&!G.Flight.State.Dock.IsEmpty(),TEXT("310 final rover return keeps the cargo desk")))return false;
    for(int I=0;I<440&&G.Cargo.Busy();++I)G.Cargo.Tick(.05f,true);
    Rebuild();
    const FString Path=Runtime->Save->Path(),Port=G.Flight.State.Dock;
    FString Before,After;
    if(!DockReady()||!FFileHelper::LoadFileToString(Before,*Path))return false;
    {
        TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
        if(!Lock||!Click295(TEXT("travel")))return false;
    }
    RefreshStructure();
    if(!Expect295(Bench==EBench::Work&&G.Flight.State.Dock==Port&&G.Flight.SaveFailed&&!G.Flight.Cruise&&
        HasText295(TEXT("重试启航   C"))&&UI.Alert==TEXT("启航未保存，仍在泊位。")&&ToastText().IsEmpty()&&
        FFileHelper::LoadFileToString(After,*Path)&&Before==After,TEXT("310 refused departure keeps save, berth and retry button")))return false;
    if(!Expect295(WorkbenchInput(EKeys::C)&&Bench==EBench::Helm&&G.Flight.State.Dock.IsEmpty()&&G.Flight.Cruise&&
        !G.Flight.SaveFailed&&HasText295(TEXT("航线与船务")),TEXT("310 saved departure restores helm on the same action")))return false;
    UE_LOG(LogTemp,Display,TEXT("WF310 actual cargo desk: final return blocked, failed save preserved, retry restored helm"));
    return true;
}
bool Trade298Audit(){
    auto& G=*Runtime->Game;const FString Before=Json(G.Session.Data()),Path=Runtime->Save->Path();
    FString DiskBefore,DiskAfter;if(!FFileHelper::LoadFileToString(DiskBefore,*Path))return false;
    WorkbenchInput(EKeys::F2);
    WorkbenchInput(EKeys::Two);
    if(!Click295(TEXT("order:bulk"))||!Click295(TEXT("order:sell-parts"))||
        !TradePanel.Quote||I(TradePanel.Quote,"qty")!=4||Json(G.Session.Data())!=Before)return false;
    WorkbenchInput(EKeys::Left);
    if(!TradePanel.Quote||I(TradePanel.Quote,"cost")!=244||!Click295(TEXT("order:return"))||!Click295(TEXT("order:refit"))||
        !UpgradeQuote||I(UpgradeQuote,"price")!=900||Json(G.Session.Data())!=Before||!Click295(TEXT("order:return")))return false;
    WorkbenchInput(EKeys::Four);if(!HasText295(TEXT("雇佣轮机员")))return false;
    WorkbenchInput(EKeys::One);Quantity=4;Rebuild();
    if(!Click295(TEXT("trade:parts:sell"))||!Click295(TEXT("取消报价"))||TradePanel.Quote||Json(G.Session.Data())!=Before)return false;
    WorkbenchInput(EKeys::Enter);
    {
        TUniquePtr<IFileHandle> Lock(FPlatformFileManager::Get().GetPlatformFile().OpenWrite(*(Path+TEXT(".lock")),false,false));
        if(!Lock||!Click295(TEXT("trade:confirm")))return false;
    }
    if(!Expect295(HasText295(TEXT("重新报价"))&&!TradePanel.Quote&&Json(G.Session.Data())==Before&&FFileHelper::LoadFileToString(DiskAfter,*Path)&&DiskBefore==DiskAfter,TEXT("C2 save failure consumes quote without changing cargo, cash or save")))return false;
    if(!Click295(TEXT("重新报价"))||!Click295(TEXT("trade:confirm"))||!HasText295(TEXT("已成交"))||Click295(TEXT("trade:confirm")))return false;
    const auto Industrial=WFBusiness::FirstIndustrialRun(G.Session.Data());
    if(!Expect295(Industrial&&I(Industrial,"realized")==2908&&I(Industrial,"cashDelta")==2662,TEXT("C2 scoped ledger reconciles the sale")))return false;
    WorkbenchInput(EKeys::Two);
    if(Bench!=EBench::Dock||!G.Cargo.Busy()||!Click295(TEXT("blocked:act:accept"))||!Refusal.Contains(TEXT("装卸")))return false;
    WorkbenchInput(EKeys::One);WorkbenchInput(EKeys::F3);if(Bench!=EBench::Work||!G.Cargo.Busy())return false;
    bool SawFinal=false;
    for(int I=0;I<4000&&G.Cargo.Busy();++I){
        if(G.Cargo.FinalReturn()){Depart298();SawFinal|=G.Cargo.PendingUnits()==0&&Refusal.Contains(TEXT("归位"))&&!G.Flight.Cruise;}
        G.Cargo.Tick(.1f,true);
    }
    WorkbenchInput(EKeys::F2);
    if(!Expect295(SawFinal&&HasText295(TEXT("已成交"))&&Click295(TEXT("ledger"))&&HasText295(TEXT("2908 CR")),TEXT("final empty return blocks launch and receipt survives tab switch")))return false;
    return FFileHelper::LoadFileToString(DiskAfter,*Path)&&Json(FWayfarerSaveStore::Decode(DiskAfter))==Json(G.Session.Data());
}
