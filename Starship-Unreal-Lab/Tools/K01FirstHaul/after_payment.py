"""Quote at the shelf, confirm once, settle expenses in their actual accounting period."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    def change(a,b):
        nonlocal s
        s=patch(s,a,b)
    change('FString Refusal,SupplyError,PumpSupplyError,RelayError;',
           'FString Refusal,SpareResult,RelayError;\n    Map SpareQuote;\n    bool SpareIsPump=false;')
    change('SupplyError.Empty();PumpSupplyError.Empty();','ClearShelf();')
    change('if(Next!=Bench){ExpandedSections.Remove','if(Next!=Bench){ClearShelf();JustInstalled.Reset();ExpandedSections.Remove')
    change('TradePanel.Clear();UpgradeQuote.Reset();YardQuoteOpen=false;ExpandedSections.Empty();',
           'ClearShelf();JustInstalled.Reset();TradePanel.Clear();UpgradeQuote.Reset();YardQuoteOpen=false;ExpandedSections.Empty();')
    change('else if(Bench==EBench::Dock&&DockSection==TEXT("yard")&&Shipyard463.Quoted())',
           'else if(Bench==EBench::Dock&&DockSection==TEXT("supply")&&SpareQuote){ClearShelf();Rebuild();}\n            else if(Bench==EBench::Dock&&DockSection==TEXT("yard")&&Shipyard463.Quoted())')
    a=s.index('    void Supply332(');b=s.index('    void Refit299(',a)
    change(s[a:b],unit('parts_order.inl')+'\n')
    change('CurrentIndustrial?TEXT("首趟工业运输"):TEXT("本期账本")',
           'CurrentIndustrial?TEXT("首趟工业运输"):B(Summary,"hasSettlement")?TEXT("上次结算后"):TEXT("首笔结算前")')
    # Group changes to money by the period stored in the ledger. Parts taken
    # from stock count as capital or a cost, never a second withdrawal.
    a=s.index('        const bool PaidOnly=JustPaid')
    b=s.index('        if(I(Window,"sales")>0',a)
    change(s[a:b],r'''        const auto Last=M(Summary,"latest"),Bill=M(D,"receipt");
        const bool HasBill=B(Summary,"hasSettlement")&&Has(Bill,"gross")&&S(Bill,"id")==S(Last,"id");
        const int Cash=I(Window,"cashDelta"),Income=I(Window,"freightNet");
        const auto Entries=A(M(D,"economy"),"ledger");
        int FitCash=0;
        for(int J=I(Window,"begin");J<=I(Window,"end")&&Entries.IsValidIndex(J);++J){
            const auto Item=Entries[J]->AsObject();
            if(In(S(Item,"kind"),{"upgrade","ship_fit","module_fit","shipyard_collect"}))FitCash+=I(Item,"delta");
        }
        int Posted=0,Categories=0;
        auto Post=[&](const TCHAR* Name,int Amount){
            if(!Amount)return;
            ++Categories;Posted+=Amount;
            Row298(Mid,Name,CR298(Amount),WFBenchColor::Text,true);
        };
        const bool OnReceipt=JustPaid&&HasBill&&Income==I(Bill,"net");
        if(OnReceipt){
            if(B(Last,"known"))Line(Mid,S(Last,"name"),22);
            if(Income){Posted+=Income;++Categories;}
        }else Post(TEXT("委托实收"),Income);
        Post(TEXT("售货"),I(Window,"sales"));
        Post(TEXT("采购"),-I(Window,"purchases"));
        Post(TEXT("维修与备件"),-I(Window,"maintenance"));
        Post(TEXT("船员支出"),-I(Window,"crewCost"));
        Post(TEXT("代运收支"),I(Window,"haulNet"));
        Post(TEXT("改装付款"),FitCash);
        Post(TEXT("其他收支"),Cash-Posted);
        if(Categories>1){
            Ruling(Mid,10.f);
            Row298(Mid,TEXT("净收支"),CR298(Cash),WFBenchColor::Text,true);
        }else if(!Categories&&!JustPaid)Line(Mid,TEXT("尚无收支"),18);
        if(I(Window,"sales")||I(Window,"soldCost")||I(Window,"regionCost")||I(Summary,"inventoryCost")
            ||I(Summary,"manufacturingCost")||I(Window,"investment")+FitCash>0)Ruling(Mid,12.f);
''')
    a=s.index('        if(I(Window,"maintenance"))',a)
    b=s.index('        if(I(Summary,"inventoryCost"))',a)
    change(s[a:b],r'''        if(I(Window,"regionCost")>0)Row298(Mid,TEXT("地区建设用料"),CR298(I(Window,"regionCost")));
        if(I(Window,"investment")+FitCash>0)Row298(Mid,TEXT("改装用料"),CR298(I(Window,"investment")+FitCash));
''')
    change('const auto Bill=M(D,"receipt");\n        if(B(Summary,"hasSettlement")&&Has(Bill,"gross")&&S(Bill,"id")==S(M(Summary,"latest"),"id")){',
           'if(HasBill){')
    change('S(Bill,"id")+(JustPaid?TEXT("  结算单"):TEXT("  上趟结算"))','S(Bill,"id")+TEXT("  结算单")')
    change('if(!JustPaid||I(Window,"freightNet")!=I(Bill,"net"))Row298(Right,TEXT("实收"),','Row298(Right,TEXT("实收"),')
    write(f,s)
    # Use both real Slate clicks also in the existing save-lock and stale-quote probes.
    for f,sku,sess in [('WayfarerSupply332Audit.inl','kit','Session'),('WayfarerPump399Audit.inl','pump','S0')]:
        code=read(f)
        button='Click(TEXT("supply:buy-'+sku+'"))'
        if code.count(button)!=(3 if sku=='kit' else 2):raise ValueError(f)
        # First attempt gets the lock, retry keeps the same quote. Selecting again
        # must never commit, even if a full second kit is available.
        prefix='const auto SavedState=Json(Session.Data());' if sku=='kit' else 'const auto Before=Json(S0.Data());FString Disk,After;'
        begin=code.index('#if PLATFORM_WINDOWS\n',code.index('Price1=I(Q,"price");')) if sku=='kit' else code.index(prefix)
        choose='auto PickShelf=[&](){const auto Snap=Json('+sess+'.Data());return Click(TEXT("supply:pick-'+sku+'"))&&Snap==Json('+sess+'.Data());};'
        require='if(!PickShelf())return Fail(TEXT("kit preview is read only"));' if sku=='kit' else 'OK=PickShelf()&&OK;'
        code=code[:begin]+choose+require+'\n        '+code[begin:]
        if sku=='kit':code=patch(code,'if(!'+button+'||I(Inventory(),"repair_kits")!=2','if(!([&](){const auto Snap=Json(Session.Data());return Click(TEXT("supply:pick-kit"))&&Snap==Json(Session.Data());})()||!'+button+'||I(Inventory(),"repair_kits")!=2')
        write(f,code)
