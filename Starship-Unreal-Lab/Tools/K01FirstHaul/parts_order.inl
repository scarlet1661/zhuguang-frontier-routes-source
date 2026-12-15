    void ClearShelf(){
        SpareQuote.Reset();SpareResult.Reset();SpareIsPump=false;
    }
    void PrepareSpare(bool IsPump,const Map& Bid){
        if(!B(Bid,"ok"))return;
        ClearShelf();SpareIsPump=IsPump;SpareQuote=Bid;Rebuild();
    }
    void Supply332(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){
        auto& G=*Runtime->Game;
        const auto D=G.Session.Data(),E=M(D,"economy"),Kit=G.Session.RepairKitQuote(),Core=G.Session.PumpCoreQuote();
        const int Credits=I(D,"credits");
        const bool Free=G.RemoteServices()&&!G.Cargo.Busy();
        Row298(Mid,TEXT("随船备件"),TEXT("在船 / 上限"));
        Ruling(Mid,12.f);
        const auto Stock=[&](const TCHAR* Name,const char* Field,const char* Out,int Cap){
            const int Issued=int(B(E,Out));
            Row298(Mid,Name,FString::Printf(TEXT("%d / %d"),I(E,Field)+Issued,Cap),WFBenchColor::Text,true);
            if(Issued)Line(Mid,TEXT("其中 1 件已领用"),17);
        };
        Stock(TEXT("抢修包"),"repair_kits","kit_issued",WFEconomy::KitCapacity);
        Stock(TEXT("泵芯"),"pump_cores","pump_issued",WFPumpStock::Capacity);
        if(!SpareQuote){
            Line(Detail,TEXT("本港报价"),26);
            const auto Quote=[&](bool IsPump,const Map& Bid){
                const bool Offered=B(Bid,"ok");
                const FString Name=IsPump?TEXT("泵芯"):TEXT("抢修包");
                const int Price=I(Bid,"price");
                const FString Msg=S(Bid,"message");
                FString Cost;
                if(Has(Bid,"price"))Cost=CR298(Price);
                else if(Msg==TEXT("随船抢修包已备齐")||Msg==TEXT("随船泵芯已备齐"))Cost=TEXT("已满");
                else if(Msg.StartsWith(TEXT("本站不供")))Cost=TEXT("本站不供应");
                else if(Msg==TEXT("港口缺货"))Cost=TEXT("缺货");
                else Cost=TEXT("暂不可购");
                if(Offered){
                    const FString Id=IsPump?TEXT("supply:pick-pump"):TEXT("supply:pick-kit");
                    const FString Caption=TEXT("选购")+Name+TEXT("      ")+Cost;
                    Detail->AddSlot().AutoHeight().Padding(0,6)[BenchButton(Id,Caption,
                        [this,IsPump,Bid](){PrepareSpare(IsPump,Bid);},true,false,false,false,EBenchControl::Action,21)];
                }else{
                    Row298(Detail,Name,Cost,WFBenchColor::Secondary,true);
                    if(Price>Credits)Line(Detail,FString::Printf(TEXT("还缺 %d CR"),Price-Credits),18);
                    else if(Cost==TEXT("暂不可购")&&!Msg.IsEmpty())Line(Detail,Msg,18);
                }
            };
            Ruling(Detail,11.f);
            Quote(false,Kit);Quote(true,Core);
            if(!SpareResult.IsEmpty()){
                Ruling(Detail,16.f);
                Detail->AddSlot().AutoHeight()[Motion->Bind(Cue::Saved,WatchLabel(SpareResult,22,WFBenchColor::Good))];
            }
            return;
        }
        const bool Pump=SpareIsPump;
        const auto Bid=SpareQuote;
        const int Amount=I(Bid,"price");
        Line(Detail,Pump?TEXT("泵芯   1 枚"):TEXT("抢修包   1 件"),26);
        Ruling(Detail,11.f);
        Row298(Detail,TEXT("应付"),CR298(Amount),WFBenchColor::Text,true);
        const auto Current=Pump?Core:Kit;
        const bool Live=B(Current,"ok")&&I(Current,"revision")==I(Bid,"revision")
            &&S(Current,"port")==S(Bid,"port")&&I(Current,"price")==Amount;
        if(!Live)Line(Detail,TEXT("报价已变，请重新选购。"),18);
        else{
            Row298(Detail,TEXT("购买后余额"),CR298(Credits-Amount),WFBenchColor::Text,true);
            if(!SpareResult.IsEmpty())Line(Detail,SpareResult,18);
        }
        BenchAction(Pump?TEXT("supply:buy-pump"):TEXT("supply:buy-kit"),TEXT("确认购买"),[this,Pump,Bid,Amount](){
            auto& Game=*Runtime->Game;
            if(SpareQuote!=Bid||SpareIsPump!=Pump||!Game.RemoteServices()||Game.Cargo.Busy())return;
            const auto Result=Pump?Game.Session.BuyPumpCore(Bid):Game.Session.BuyRepairKit(Bid);
            if(Result.Ok){
                ClearShelf();
                SpareResult=FString(Pump?TEXT("泵芯"):TEXT("抢修包"))+TEXT("已入柜    −")+CR298(Amount);
                Motion->Start(Cue::Saved);Motion->Start(Cue::Balance);
            }else SpareResult=Result.Message;
            Rebuild();
        },Free&&Live,true);
        BenchAction(TEXT("supply:cancel"),TEXT("返回报价"),[this](){ClearShelf();Rebuild();});
    }
