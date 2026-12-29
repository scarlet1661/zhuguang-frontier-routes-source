    // Three moments, three facts. The payment belongs to the ledger, the count of what is left to the
    // hold, and only this answers whether the ship may go: the one thing still in the way, or nothing.
    // The shed's belt is not in it, no ship ever waits for that. Same order as the game's own test.
    FString DepartureCause(bool Count=false)const{
        const auto& G=*Runtime->Game;const auto& C=G.Cargo;const auto D=G.Session.Data();
        if(WFLane::AwaitingCrew()||WFLane::StationBrake()){
            const auto Wait=WFLane::QuayIssue();
            if(!Wait.IsEmpty())return Wait;
            const auto Desk=M(M(WFLane::QuayBoard(),"crew"),"active");
            return WFLane::AwaitingCrew()||B(Desk,"online")?TruckStatus(C):FString(TEXT("货管离线"));
        }
        if(C.Waiting)return TEXT("请让开货梯和通道");
        if(G.IntakeRetry>0.f)return TEXT("待签收");
        if(C.Busy()){
            const bool Out=C.TransferOutbound();
            const int Left=C.FinalReturn()?0:C.PendingUnits()-(Out?OnTruck(C):0);
            if(Left<=0)return TEXT("等搬运车归位");
            if(Count)return FString::Printf(TEXT("还要%s %d U"),Out?TEXT("卸"):TEXT("装"),Left);
            return Out?TEXT("货还没卸完"):TEXT("货还没装完");
        }
        if(G.Session.WaitingForWarehouse())return TEXT("待签收");
        if(Has(D,"lane_pending"))return TEXT("待港务回单");
        const bool AtControls=G.Aboard()&&(G.External||G.Seated);
        if(!AtControls||!G.Flight.CanTravel||G.Session.ReadOnly){
            if(AtControls&&!G.Session.ReadOnly&&!G.Flight.SaveFailed){
                if(G.Session.Stage()==TEXT("loading"))return TEXT("货还没装完");
                if(G.Session.Allowed(TEXT("deliver")))return TEXT("货还没卸完");
            }
            return WFView::DepartureHint(G);
        }
        if(G.Flight.State.Dock.IsEmpty())return {};
        const int Short=WFEngineer::Employed(D)?WFEngineer::Wage-I(D,"credits"):0;
        if(Short>0)return FString::Printf(TEXT("轮机员工资还差 %d CR"),Short);
        if(G.Flight.State.Dock!=TEXT("relay")&&G.Flight.Destination==TEXT("relay")&&!G.Session.Harbour().Cleared())
            return FString::Printf(TEXT("远望站满泊，约 %lld 秒"),FMath::CeilToInt(G.Session.Harbour().Wait));
        return {};
    }
    bool Refused107()const{return !DockRefusal&&!Refusal.IsEmpty()&&FPlatformTime::Seconds()<RefusalUntil;}
    // One sentence for every page, live. What only the game knows is shown once it has been asked.
    FString BerthLine107(bool Count=true)const{
        const auto Until=RampClearance();
        if(!Until.IsEmpty())return Until;
        const auto Why=DepartureCause(Count);
        return Why.IsEmpty()&&Answered107&&Refused107()?Refusal:Why;
    }
    // Stands at the departure key. A refused press lights it where it is. If the page already offers
    // the missing step as a button, the sentence waits for the key instead of saying it twice. The work
    // page keeps its place free meanwhile, so that button does not move away under the pointer.
    // On the chart it stands in front of the open hangar, so there it brings its own dark ground.
    TSharedRef<SWidget> BerthNote107(int Size,bool Count,bool Always=true){
        static const FSlateRoundedBoxBrush Lit(FLinearColor(.032f,.022f,.0116f,.92f),4.f),Calm(FLinearColor(.0017f,.0032f,.0056f,.78f),4.f);
        const bool OverScene=NavigationOpen580();
        const float Edge=Bench==EBench::Helm&&!OverScene?10.f:20.f;     // above the key its words begin where the key's do
        const auto Rest=!Always&&Bench==EBench::Work?EVisibility::Hidden:EVisibility::Collapsed;
        ReasonAtKey107=true;
        TFunction<FString()> Read=[this,Count,Always](){
            return Runtime.IsValid()&&Runtime->Game&&(Always||Refused107())?BerthLine107(Count):FString();};
        auto Words=Dynamic(Read,Size);
        Words->SetAutoWrapText(false);
        Words->SetWrapTextAt(590.f);
        Words->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
            return FSlateColor(Refused107()?FLinearColor(1,.55,.125):FLinearColor(.75,.839,.859));
        }));
        return SNew(SBorder).Padding(FMargin(Edge,4))
            .BorderImage_Lambda([this,OverScene]()->const FSlateBrush*{
                if(Refused107())return &Lit;
                return OverScene?&Calm:FCoreStyle::Get().GetBrush(TEXT("NoBrush"));})
            .Visibility_Lambda([Read,Rest](){return Read().IsEmpty()?Rest:EVisibility::HitTestInvisible;})[Words];
    }
    // The books carry no clock, but the watches closed around a payment already say when it came.
    // Read back only, nothing is stored. -1 where the region is not running.
    static int PaidWatch107(const Map& E,int Entry){
        const auto Rows=A(E,"ledger");
        if(!Has(E,"district")||!Rows.IsValidIndex(Entry))return -1;
        const auto Watch=[&](int J){return S(Rows[J]->AsObject(),"kind")==TEXT("district_shift");};
        for(int J=Entry;J>=0;--J)if(Watch(J))return I(Rows[J]->AsObject(),"through");
        for(int J=Entry+1;J<Rows.Num();++J)
            if(Watch(J))return I(Rows[J]->AsObject(),"through")-I(Rows[J]->AsObject(),"count");
        return I(M(E,"district"),"shift");
    }
