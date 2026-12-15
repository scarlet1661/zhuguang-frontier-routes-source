"""One actual event, one entry. Keep the session journal and port contracts intact."""
def apply(read,write,unit,patch,version):
    f='WayfarerNavigation580.inl'
    s=read(f)
    i=s.index('        auto TaskList=SNew(SVerticalBox);')
    j=s.index('        Columns->AddSlot().AutoWidth()',i)
    s=s[:i]+unit('directions.inl')+'\n'+s[j:]
    s=patch(s,'    FString NavigationSystem580=', '    bool BrowseAway580=false;\n    int32 RoutePage580=0;\n    FString NavigationSystem580=')
    s=patch(s,'        ExtraServices=true;FlightServicesOpen=true;Tab=TEXT("route");','''        BrowseAway580=false;RoutePage580=0;
        ExtraServices=true;FlightServicesOpen=true;Tab=TEXT("route");''')
    s=patch(s,'PickNavigation580(const FString& Id){Navigation580.Select','PickNavigation580(const FString& Id){BrowseAway580=false;RoutePage580=0;Navigation580.Select')
    s=patch(s,'            NavigationTask580=Id;if(auto P=','''            BrowseAway580=S(Task,"stage")==TEXT("remote");RoutePage580=0;
            NavigationTask580=Id;if(auto P=''')
    s=patch(s,'Navigation580.Cancel(*Runtime->Game);NavigationTask580.Empty();Rebuild();','Navigation580.Cancel(*Runtime->Game);BrowseAway580=false;RoutePage580=0;NavigationTask580.Empty();Rebuild();')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    # Leave the tab shortcuts and the special-situation precedence intact.
    s=patch(s,'        Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(34,22)[Tabs];',
        '''        if(!NavigationOpen580())Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(34,22)[Tabs];''')
    # Phase and stock, never a promise based on a fixed contract origin.
    s=patch(s,'        if(Status==TEXT("supply"))return TEXT("待送泵件");',
        '''        if(Status==TEXT("unavailable"))return TEXT("未开放");
        if(Status==TEXT("supply"))return TEXT("待送泵件");''')
    s=patch(s,'    if(Away)return S(Offer,"pickupLabel");','''    if(Away){
        auto Where=S(Offer,"pickupLabel");
        if(S(Offer,"id")==TEXT("meadow_return")){
            auto State=PortOfferAmount(Economy,Offer,false);
            if(!State.IsEmpty()&&!FChar::IsDigit(State[0]))return Where+TEXT("  ·  ")+State;
        }
        return Where;
    }''')
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=read(f)
    s=patch(s,'    FString LastMessage;TArray<FString> MessageHistory,MessageTimes;',unit('ledger_view.inl')+'\n    FString LastMessage;TArray<FString> MessageHistory,MessageTimes;')
    s=patch(s,'        auto AddHistory=[this](const FString& M){if(M.IsEmpty())return;MessageHistory.Add(M);',
        '''        TArray<FString> SeenThisFrame;
        RefreshPortLog(G,SeenThisFrame);
        auto AddHistory=[this,&SeenThisFrame](const FString& M){
            if(M.IsEmpty())return;
            const auto Note=PortEvent(M);
            if(!SeenThisFrame.RemoveSingle(Note)&&!(LogAwaitingLock&&M==TEXT("货物已装载并固定。")))RecordPortEvent(Note);
            MessageHistory.Add(M);''')
    i=s.index('            // Keep both histories intact.')
    j=s.index('            auto Sheet=SNew(SVerticalBox);',i)
    s=s[:i]+'            TGuardValue<bool> InDesk(BuildingWorkbenchColumns,true);\n'+s[j:]
    i=s.index('            for(int j=MessageHistory.Num()-1;')
    j=s.index('            auto Columns=SNew(SHorizontalBox);',i)
    s=s[:i]+'''            for(int j=PortLog.Num()-1;j>=0;--j){
                const auto& Note=PortLog[j];
                Entry(Note.Time,Note.Note,j==PortLog.Num()-1);
                if(j>0&&!Note.Time.IsEmpty()&&PortLog[j-1].Time.IsEmpty())Ruling(Notes,12.f);
            }
            if(!PortLog.Num())Line(Notes,TEXT("暂无记录"),19);
            auto Receipts=SNew(SVerticalBox);
            const auto Summary=WFBusiness::Summary(D);
            const auto Bill=M(D,"receipt"),Last=M(Summary,"latest");
            Row298(Receipts,TEXT("余额"),CR298(I(D,"credits")),WFBenchColor::Text,true);
            if(B(Summary,"hasSettlement")){
                Ruling(Receipts);
                Row298(Receipts,TEXT("最近结算"),S(Last,"id"));
                if(Has(Bill,"gross")&&S(Bill,"id")==S(Last,"id")){
                    Row298(Receipts,TEXT("报酬"),CR298(I(Bill,"gross")),WFBenchColor::Text,true);
                    auto Term=[&](const char* Key,const TCHAR* Name,int32 Sign=-1){
                        if(I(Bill,Key)>0)Row298(Receipts,Name,CR298(Sign*I(Bill,Key)),WFBenchColor::Secondary,true);
                    };
                    Term("completion_bonus",TEXT("履约奖励"),1);
                    Term("service",TEXT("服务费"));Term("parts",TEXT("泵芯"));
                    Term("loss",TEXT("货损"));Term("fuel",TEXT("燃料"));
                    if(Has(Bill,"quality")&&I(Bill,"quality")<100)Row298(Receipts,TEXT("交货品质"),FString::Printf(TEXT("%d%%"),I(Bill,"quality")));
                    Row298(Receipts,TEXT("实收"),CR298(I(Bill,"net")),WFBenchColor::Text,true);
                }else if(Has(Last,"net"))Row298(Receipts,TEXT("实收"),CR298(I(Last,"net")),WFBenchColor::Text,true);
            }
'''+s[j:]
    write(f,s)