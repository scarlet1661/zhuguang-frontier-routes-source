// Only compiled into the isolated Shipping acceptance client.
Map Parts349(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;
    auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    static int Screen=0, FramesOnScreen=0;
    static bool AwaitingFile=false;
    static List Images;
    static Map RelayForecast, ArrivalQuote;
    auto Credits=[&](){return I(G.Session.Data(),"credits");};
    auto Eco=[&](){return M(G.Session.Data(),"economy");};
    auto Cycle=[&](){return I(M(Eco(),"market"),"cycle");};
    auto Parts=[&](){return M(M(Eco(),"hold"),"parts");};
    auto InventoryCost=[&](){return I(WFBusiness::Summary(G.Session.Data()),"inventoryCost");};
    auto Sales=[&](){
        List Rows;
        for(auto Entry:A(Eco(),"ledger")){
            const auto Row=Entry->AsObject();
            if(S(Row,"good")==TEXT("parts")&&S(Row,"kind")==TEXT("sell"))Rows.Add(Entry);
        }
        return Rows;
    };
    auto Result=[&](bool Ok){return Make({{"passed",Ok},{"samples",Images},{"relayForecast",RelayForecast?RelayForecast:Make()},
        {"arrivalQuote",ArrivalQuote?ArrivalQuote:Make()},{"sales",Sales()},{"credits",Credits()},{"units",I(Parts(),"units")},
        {"cycle",Cycle()},{"inventoryCost",InventoryCost()},{"port",G.Session.Dock()}});};
    auto Click=[&](const TCHAR* Id){return HUD->ClickAuditButton(Id);};
    auto Until=[&](TFunctionRef<bool()> Condition){
        for(int N=0;N<30000&&!Condition()&&!G.Flight.SaveFailed;++N)R.Simulate(.05f);
        return Condition()&&!G.Flight.SaveFailed;
    };
    auto OpenMarket=[&](){return Press(Pilot,EKeys::F2)&&Click(TEXT("market"))&&Click(TEXT("good:parts"));};
    auto Travel=[&](const TCHAR* Port){return Press(Pilot,EKeys::F1)&&G.ChooseDestination(Port)&&Press(Pilot,EKeys::C)
        &&Until([&](){return G.Session.Dock()==Port;});};
    auto Holding=[&](){return Credits()==3609&&I(Parts(),"units")==3&&I(Parts(),"cost")==606&&InventoryCost()==606&&Sales().Num()==1;};
    auto FinalState=[&](){
        const auto Rows=Sales();
        if(Rows.Num()!=2)return false;
        const auto First=Rows[0]->AsObject(),Last=Rows[1]->AsObject();
        return G.Session.Dock()==TEXT("meadow")&&Cycle()==8&&I(Parts(),"units")==0&&I(Parts(),"cost")==0&&InventoryCost()==0
            &&S(First,"port")==TEXT("haven")&&I(First,"qty")==1&&I(First,"delta")==54
            &&S(Last,"port")==TEXT("meadow")&&I(Last,"qty")==3&&I(Last,"cost")==606
            &&I(Last,"delta")>0&&I(Last,"profit")==I(Last,"delta")-606&&Credits()==3609+I(Last,"delta");
    };
    if(!ActionsDone){
        if(!Check(TEXT("meadow353 resume sale"),Click(TEXT("title:resume"))))return Result(false);
        if(Phase==92)return Result(Check(TEXT("new process restores both sales, empty hold and final balance"),FinalState()));
        if(!Check(TEXT("original one-unit sale at haven"),Holding()&&Cycle()==6&&G.Session.Dock()==TEXT("haven")))return Result(false);
        Pilot.SetExternal(false);
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(0,0,5.9)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        Pilot.ToggleSeat();G.SetPresentationView(false,Pilot.Seated);R.RefreshInput();
        if(!Check(TEXT("carry three units to relay"),Pilot.Seated&&Until([&](){return !G.Cargo.Busy();})&&Travel(TEXT("relay"))&&Holding()&&Cycle()==7&&OpenMarket()))return Result(false);
        ActionsDone=true;return {};
    }
    if(++FramesOnScreen<20)return {};
    if(Screen==0){
        const auto Before=Json(G.Session.Data());
        if(!Check(TEXT("decline relay quote without sale"),Click(TEXT("trade:parts:sell"))&&Click(TEXT("trade:cancel"))&&Json(G.Session.Data())==Before&&Holding()))return Result(false);
        for(auto V0:A(WFTradeRoutes::Parts(G.Session.Data(),3),"rows")){
            const auto Row=V0->AsObject();
            if(S(Row,"port")==TEXT("meadow"))RelayForecast=Clone(Row);
        }
        if(!Check(TEXT("relay shows a direct estimate for three units"),RelayForecast&&B(RelayForecast,"estimated")&&I(RelayForecast,"total")==352))return Result(false);
        if(!Check(TEXT("navigate to meadow with cargo and balance intact"),Travel(TEXT("meadow"))&&Holding()&&Cycle()==8&&OpenMarket()))return Result(false);
        Click(TEXT("展开比较港口 · 3 U"));
        ArrivalQuote=G.Session.Quote(TEXT("parts"),3,false);
        if(!Check(TEXT("live local sale quote"),B(ArrivalQuote,"ok")&&S(ArrivalQuote,"port")==TEXT("meadow")&&I(ArrivalQuote,"cost")==606))return Result(false);
        ++Screen;FramesOnScreen=0;return {};
    }
    const TCHAR* Names[]={TEXT("md-arrive"),TEXT("md-quote"),TEXT("md-sold"),TEXT("md-ledger")};
    if(!AwaitingFile){
        List Texts;
        for(auto Value:A(HUD->AuditRepair(),"texts"))Texts.Add(V(S(Value->AsObject(),"text")).Data);
        const FString Price=FString::Printf(TEXT("%d CR"),I(ArrivalQuote,"total"));
        const FString Profit=FString::Printf(TEXT("%d CR"),I(ArrivalQuote,"profit"));
        const FString Balance=FString::Printf(TEXT("%d CR"),Credits());
        bool Ok=Pilot.Seated&&Contains(Texts,TEXT("麦穗站"))&&Contains(Texts,Balance);
        if(Screen==1)Ok &= Holding()&&Contains(Texts,TEXT("报价 / CR"));
        if(Screen==2)Ok &= Holding()&&Contains(Texts,TEXT("应收"))&&Contains(Texts,Price)&&Contains(Texts,Profit)&&Contains(Texts,TEXT("606 CR"));
        if(Screen==3)Ok &= FinalState()&&Contains(Texts,TEXT("实收"))&&Contains(Texts,Price);
        if(Screen==4)Ok &= FinalState()&&Contains(Texts,TEXT("当前在船成本"))&&Contains(Texts,TEXT("0 CR"));
        if(!Ok&&FramesOnScreen<100)return {};
        if(!Ok){Check(FString(Names[Screen-1])+Json(Make({{"texts",Texts}})),false);return Result(false);}
        ShotPath=Directory/(FString(Names[Screen-1])+TEXT(".png"));
        Images.Add(V(Make({{"file",FPaths::GetCleanFilename(ShotPath)},{"texts",Texts},{"credits",Credits()},{"units",I(Parts(),"units")},{"cockpit",Pilot.Seated}})).Data);
        FScreenshotRequest::RequestScreenshot(ShotPath,true,false);AwaitingFile=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){
        if(FramesOnScreen<200)return {};
        Check(TEXT("meadow screenshot timeout"),false);return Result(false);
    }
    if(Screen==1){
        const auto Before=Json(G.Session.Data());
        if(!Check(TEXT("cancel at meadow and reopen same quote"),Click(TEXT("trade:parts:sell"))&&Click(TEXT("trade:cancel"))&&Json(G.Session.Data())==Before&&Click(TEXT("trade:parts:sell"))))return Result(false);
    }
    if(Screen==2){
        if(!Check(TEXT("sell once and unload"),Click(TEXT("trade:confirm"))&&!Click(TEXT("trade:confirm"))&&Credits()==3609+I(ArrivalQuote,"total")&&FinalState()&&Until([&](){return !G.Cargo.Busy();})))return Result(false);
    }
    if(Screen==3&&!Check(TEXT("open ledger through F2"),Click(TEXT("ledger"))))return Result(false);
    if(Screen==4)return Result(true);
    ++Screen;FramesOnScreen=0;AwaitingFile=false;return {};
}
