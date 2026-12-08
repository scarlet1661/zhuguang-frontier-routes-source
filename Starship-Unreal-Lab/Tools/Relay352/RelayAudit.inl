// Compiled into the isolated Shipping runner only, in place of Parts349.
Map Parts349(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;
    auto* Controller=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=Controller?Cast<AWayfarerClientHUD>(Controller->GetHUD()):nullptr;
    if(!HUD)return {};
    static int Step=0,FramesInStep=0;
    static bool RequestedShot=false;
    static List Samples;
    static Map Markets;
    static FString BeforePreview;
    auto RelayResult=[&](bool Accepted){return Make({{"passed",Accepted},{"samples",Samples},{"markets",Markets?Markets:Make()}});};
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Drain=[&](TFunctionRef<bool()> Ready){
        for(int Tick=0;Tick<30000&&!Ready()&&!G.Flight.SaveFailed;++Tick)R.Simulate(.05f);
        return Ready()&&!G.Flight.SaveFailed;
    };
    auto Credits=[&](){return I(G.Session.Data(),"credits");};
    auto Parts=[&](){return M(M(M(G.Session.Data(),"economy"),"hold"),"parts");};
    auto Texts=[&](){List Values;for(const auto& Item:A(HUD->AuditRepair(),"texts"))Values.Add(V(S(Item->AsObject(),"text")).Data);return Values;};
    if(!ActionsDone){
        bool Ok=Click(TEXT("title:resume"))&&G.Session.Dock()==TEXT("haven")&&Credits()==3609&&I(Parts(),"units")==3&&I(Parts(),"cost")==606;
        if(!Check(TEXT("relay352 resume real partial sale"),Ok))return RelayResult(false);
        Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();
        Ok=Pilot.Seated&&Drain([&](){return !G.Cargo.Busy();})&&Press(Pilot,EKeys::F1)&&G.ChooseDestination(TEXT("relay"))&&Press(Pilot,EKeys::C)
            &&Drain([&](){return G.Session.Dock()==TEXT("relay");})&&Credits()==3609;
        if(!Check(TEXT("land at relay from the cockpit"),Ok))return RelayResult(false);
        Markets=WFTradeRoutes::Parts(G.Session.Data(),3);
        BeforePreview=Json(G.Session.Data());
        Ok=Press(Pilot,EKeys::F2)&&Click(TEXT("market"))&&Click(TEXT("good:parts"))&&Click(TEXT("展开比较港口 · 3 U"));
        if(!Check(TEXT("open the relay comparison through F2"),Ok))return RelayResult(false);
        ActionsDone=true;return {};
    }
    const TCHAR* Names[]={TEXT("rv-arrive"),TEXT("rv-quote"),TEXT("rv-sold")};
    if(++FramesInStep<22)return {};
    if(Step==3){
        if(!Check(TEXT("empty hold disables sell"),!Click(TEXT("trade:parts:sell"))))return RelayResult(false);
        if(!Check(TEXT("default action previews purchase"),Press(Pilot,EKeys::Enter)))return RelayResult(false);
        ++Step;FramesInStep=0;return {};
    }
    if(Step==4){
        const auto Values=Texts();
        const bool Buying=Contains(Values,TEXT("应付"))&&Contains(Values,TEXT("确认买入 3 U"));
        if(!Buying&&FramesInStep<100)return {};
        return RelayResult(Check(TEXT("purchase preview leaves the sale final"),Buying&&Credits()==3873&&I(Parts(),"units")==0));
    }
    if(!RequestedShot){
        const auto Values=Texts();
        bool Ok=Pilot.Seated&&G.Session.Dock()==TEXT("relay")&&Contains(Values,TEXT("远望站"));
        if(Step==0)Ok &= Contains(Values,TEXT("报价 / CR"))&&Contains(Values,TEXT("3609 CR"));
        if(Step==1)Ok &= Contains(Values,TEXT("应收"))&&Contains(Values,TEXT("264 CR"))&&Contains(Values,TEXT("-342 CR"));
        if(Step==2)Ok &= Contains(Values,TEXT("实收"))&&Contains(Values,TEXT("264 CR"))&&Contains(Values,TEXT("3873 CR"));
        if(!Ok&&FramesInStep<100)return {};
        if(!Ok){Check(FString(Names[Step])+Json(Make({{"texts",Values}})),false);return RelayResult(false);}
        ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));
        Samples.Add(V(Make({{"file",FPaths::GetCleanFilename(ShotPath)},{"texts",Values},{"credits",Credits()},{"units",I(Parts(),"units")},{"cockpit",Pilot.Seated}})).Data);
        FScreenshotRequest::RequestScreenshot(ShotPath,true,false);RequestedShot=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){
        if(FramesInStep<200)return {};
        Check(TEXT("relay screenshot timeout"),false);return RelayResult(false);
    }
    bool Ok=true;
    if(Step==0)Ok=Click(TEXT("trade:parts:sell"))&&Click(TEXT("trade:cancel"))&&Json(G.Session.Data())==BeforePreview&&Click(TEXT("trade:parts:sell"));
    if(Step==1)Ok=Click(TEXT("trade:confirm"))&&Credits()==3873&&I(Parts(),"units")==0&&Drain([&](){return !G.Cargo.Busy();});
    if(!Check(FString(TEXT("relay branch after "))+Names[Step],Ok))return RelayResult(false);
    ++Step;FramesInStep=0;RequestedShot=false;return {};
}
