"""Keep the receipt, the next quote and the cash book from overwriting each other."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    def edit(a,b):
        nonlocal s
        s=patch(s,a,b)
    # A transaction acknowledgement belongs to that panel exactly once.
    # A success keeps its original journal message and immutable ledger row.
    edit('FString Refit=TEXT("hold"),OrderPreview,ReturnOrder;',
        '''FString Refit=TEXT("hold"),OrderPreview,ReturnOrder;
    FString RefitAck,JustInstalled;
    int32 InstalledPrice=0;''')
    edit('if(Id!=DockSection)ResetBenchMotion();','if(Id!=DockSection){JustInstalled.Reset();ResetBenchMotion();}')
    edit('void CloseRefitQuote(){','void CloseRefitQuote(){\n        JustInstalled.Reset();')
    edit('if(!UpgradeQuote)return;\n        const bool Profile=',
        '''if(!UpgradeQuote)return;
        const int Amount=I(UpgradeQuote,"price");
        const bool Profile=''')
    edit('if(OK&&Profile)Game.Message.Empty();','''if(OK&&Profile)Game.Message.Empty();
        if(OK&&!Profile){
            JustInstalled=Refit;
            InstalledPrice=Amount;
            RefitAck=Game.Message;
            Motion->Start(Cue::Saved);
            Motion->Start(Cue::Balance);
        }''')
    # Preserve a single actionable row in the keyboard/mouse menu, with
    # the grade actually aligned below its heading, even in the 720p tier.
    a=s.index('const FString Caption=FString(Name(Id))')
    b=s.index('Line(Mid,TEXT("专长"),22);',a)
    edit(s[a:b],'''const FString Grade=FString::Printf(TEXT("%d / 2"),L);
            const bool Selected=Id==Refit;
            auto ChoiceContent=SNew(SBox).Padding(FMargin(14,11))[DataRow(Name(Id),Grade,Selected?WFBenchColor::Amber:WFBenchColor::Text,true)];
            auto Row=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Selected,false,false)).ContentPadding(0).HAlign(HAlign_Fill)
                .OnClicked_Lambda([this,Id](){
                    if(!BlockSeatCommand()){Refit=Id;CloseRefitQuote();}
                    return FReply::Handled();
                })[SelectedContent(ChoiceContent,Selected,EBenchControl::Row)];
            if(WFPackageAudit::Requested()||IsRunningCommandlet()){
                AuditButtons.Add(TEXT("refit:")+Id,Row);
                AuditButtons.Add(FString(Name(Id))+TEXT("     ")+Grade,Row);
            }
            Mid->AddSlot().AutoHeight().Padding(0,2)[Row];
        }
        Ruling(Mid,16.f);
        ''')
    edit('const auto Offer=G.Session.UpgradeQuote(Refit);const int Level=WFEconomy::Level(E,Refit);',
        '''const auto Offer=G.Session.UpgradeQuote(Refit);const int Level=WFEconomy::Level(E,Refit);
        const bool Fitted=JustInstalled==Refit&&!UpgradeQuote&&Level>0;
        if(Fitted||Level>=2){
            if(Fitted){
                Detail->AddSlot().AutoHeight()[Motion->Bind(Cue::Saved,WatchLabel(TEXT("已安装"),26,WFBenchColor::Good))];
                Ruling(Detail,13.f);
            }
            if(Refit==TEXT("hold"))Row298(Detail,TEXT("容量"),FString::Printf(TEXT("%d U"),WFEconomy::Capacity(E)));
            else if(Refit==TEXT("insulation"))Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f °C/s"),WFShipProfile::WarmRate(E,Level)));
            else Row298(Detail,TEXT("常规故障率"),FString::Printf(TEXT("%d%%"),WFCold::FaultChance(TEXT("none"),Level)));
            if(Fitted)Row298(Detail,TEXT("实付"),CR298(InstalledPrice),WFBenchColor::Text,true);
            if(Level<2)BenchAction(TEXT("refit:next"),TEXT("查看下一级"),[this](){CloseRefitQuote();},true,false);
            return;
        }''')
    edit('if(I(Window,"trades")>0){','if(I(Window,"sales")>0||I(Window,"soldCost")>0){')
    edit('if(!PaidOnly && I(Window,"realized")!=I(Window,"freightNet"))Row298(Mid,TEXT("已实现"),',
        '''const int Subtotals=int(I(Window,"freightNet")!=0)+int(I(Window,"sales")!=0||I(Window,"soldCost")!=0)
            +int(I(Window,"maintenance")!=0)+int(I(Window,"crewCost")!=0)+int(I(Window,"regionCost")!=0)+int(I(Window,"haulNet")!=0);
        if(!PaidOnly&&Subtotals>1)Row298(Mid,TEXT("经营净收益"),''')
    edit('if(!PaidOnly&&I(Window,"cashDelta")!=I(Window,"realized"))Row298(Right,TEXT("期间净变动"),',
        '''if(!PaidOnly&&I(Window,"cashDelta")!=I(Window,"realized")&&I(Window,"begin")<I(Window,"end"))
            Row298(Mid,TEXT("余额变动"),''')
    edit('if(I(Window,"investment")>0)Row298(Right,TEXT("改装投入"),','if(I(Window,"investment")>0)Row298(Mid,TEXT("改装投入"),')
    edit('if(I(Summary,"inventoryCost"))Row298(Right,TEXT("持货成本"),','if(I(Summary,"inventoryCost"))Row298(Mid,TEXT("持货成本"),')
    edit('if(I(Summary,"manufacturingCost")>0)Row298(Right,','if(I(Summary,"manufacturingCost")>0)Row298(Mid,')
    edit('Row298(Mid,TEXT("维修支出"),CR298(I(Window,"maintenance"))','Row298(Mid,TEXT("维修与备件"),CR298(-I(Window,"maintenance"))')
    edit('Row298(Mid,TEXT("船员支出"),CR298(I(Window,"crewCost"))','Row298(Mid,TEXT("船员支出"),CR298(-I(Window,"crewCost"))')
    edit('Line(Right,S(Bill,"id")+TEXT("  结算单"),22);',
        '''Line(Right,S(Bill,"id")+(JustPaid?TEXT("  结算单"):TEXT("  上趟结算")),22);''')
    edit('else if(!B(Pump,"ok")&&(Has(Pump,"price")||','else if(!B(Pump,"ok")&&S(Pump,"message")!=TEXT("随船泵芯已备齐")&&(Has(Pump,"price")||')
    edit('else if(!B(Offer,"ok"))Line(Detail,Has(Offer,"price")','else if(!B(Offer,"ok")&&S(Offer,"message")!=TEXT("随船抢修包已备齐"))Line(Detail,Has(Offer,"price")')
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=read(f)
    edit('DisplayToast=OrdinaryResume?FString():WFUI226::ShortText(WFUI225::Toast(G));',
        '''const bool Reflected=!RefitAck.IsEmpty()&&G.Message==RefitAck;
            DisplayToast=(OrdinaryResume||Reflected)?FString():WFUI226::ShortText(WFUI225::Toast(G));
            RefitAck.Reset();''')
    # Don't bill for reservations or serialised inventory moves. Empty
    # identifiers aren't receipts. Keep real charges and noncash book costs.
    edit('for(const auto& Entry:WFUILayout::ReadLedgerRows(G)){\n            if(Entry.Caption.IsEmpty())continue;',
        '''bool HasPayments=false;
        for(const auto& Entry:WFUILayout::ReadLedgerRows(G,96)){
            const bool CostLine=Entry.Cost.IsSet()&&In(Entry.Kind,{"processing_collect","relay_install","module_fit"});
            if(Entry.Caption.IsEmpty()||(!CostLine&&(!Entry.CashDelta.IsSet()||Entry.CashDelta.GetValue()==0)&&Entry.Kind!=TEXT("kit_install")))continue;
            HasPayments=true;''')
    edit('Body->AddSlot().AutoHeight().Padding(0,5)[Row];\n        }\n    }\n    void LedgerPanel',
        '''Body->AddSlot().AutoHeight().Padding(0,5)[Row];
        }
        if(!HasPayments)Line(Body,TEXT("暂无收支"),17);
    }
    void LedgerPanel''')
    write(f,s)
