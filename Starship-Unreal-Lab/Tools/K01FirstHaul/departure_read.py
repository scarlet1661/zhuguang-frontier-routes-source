"""The same masthead between startup and the saved room. Keep the landing
view open and put the alternative load immediately below the default.
The row handlers, snapshots, billing and flight state still own all actions.
"""
def apply(read,write,unit,patch,version):
    def cut(s,start,stop,body):
        a=s.index(start)
        b=s.index(stop,a+len(start))
        return s[:a]+body.rstrip()+'\n'+s[b:]
    name='WayfarerRuntime.cpp'
    s=read(name)
    s=cut(s,'            auto line=[&](int Layer','            auto dot=[&]', '')
    s=cut(s,'            const FColor Cyan(167,204,225)','// Keep the near wheel','            const FColor Cyan(167,204,225);')
    write(name,s)
    name='WayfarerTitle316.inl'
    s=read(name)
    write(name,s[:s.index('// The five canvases')]+unit('departure_frame.inl'))
    name='WayfarerWorkbench298.inl'
    s=read(name)
    # Docked, in the seat, let the instruments identify the port and the
    # payload. External and remote service views do not have these screens.
    s=patch(s,'                if(UI.Docked)Stat(TEXT("停靠"),','''                const bool AtGlass=UI.Docked&&G.Seated&&!G.External&&
                    (!Runtime->VesselBinding||!Runtime->VesselBinding->IsC03());
                if(UI.Docked&&!AtGlass)Stat(TEXT("停靠"),''')
    s=patch(s,'if(!UI.Docked||!CanDeliverFromHelm())Stat(', 'if(!AtGlass&&(!UI.Docked||!CanDeliverFromHelm()))Stat(')
    s=patch(s,'                if(!UI.ContractDestination.IsEmpty())\n                    Stat(',
              '                if(!UI.ContractDestination.IsEmpty()&&(!AtGlass||UI.ContractDestination!=UI.Destination))\n                    Stat(')
    s=patch(s,'''                if(UI.Docked)Stat(TEXT("货舱"),[this](){return FString::Printf(TEXT("%d / %d U"),UI.Units,UI.Capacity);});
                else{''','''                if(UI.Docked&&!AtGlass)Stat(TEXT("货舱"),[this](){return FString::Printf(TEXT("%d / %d U"),UI.Units,UI.Capacity);});
                if(!UI.Docked){''')
    s=patch(s,'                Frame->AddSlot().HAlign(RaisedDock?', '''                if(AtGlass){
                    Frame->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom)
                        .Padding(0,0,0,39)[NavEdge(Plate,WFBenchColor::ELeaf::Strip,FMargin(7,10))];
                }else Frame->AddSlot().HAlign(RaisedDock?''')
    # Non-selected keys remain discoverable with their real bindings.
    s=patch(s,'        static const FSlateRoundedBoxBrush Soft(Ink298(TEXT("192c3880")),4.f,Ink298(TEXT("c6dce099")),1.f);',
             '        static const FSlateColorBrush Soft(FLinearColor::Transparent);')
    s=patch(s,'[SNew(STextBlock).Text(T(Key)).Font(Typeface).ColorAndOpacity(Lit?WFBenchColor::OnAmber:WFBenchColor::Text)]',
             '''[SNew(STextBlock).Text(T(Key)).Font(Typeface).ColorAndOpacity(Lit?WFBenchColor::OnAmber:WFBenchColor::Secondary)
             .ShadowOffset(Lit?FVector2D::ZeroVector:FVector2D(0,1)).ShadowColorAndOpacity(FLinearColor::Black)]''')
    s=patch(s,'.BorderImage(Lit?&Hot:&Soft)', '.BorderImage(Lit?static_cast<const FSlateBrush*>(&Hot):&Soft)')
    # First-trip choices are requests from actual places. Keep the two rates
    # next to one another through both previews, not after taking the order.
    s=cut(s,'void ComparePumps(', 'void BerthBoard(',unit('two_loads.inl'))
    s=patch(s,'            if(!AwayOrders)Offers.StableSort(','''            if(PairedLoads(Offers)){
                for(auto& Deal:Offers){
                    if(S(Deal,"id")==TEXT("relief"))Set(Deal,"pickupRank",-3);
                    if(S(Deal,"id")==TEXT("greenhouse"))Set(Deal,"pickupRank",-2);
                }
            }
            if(!AwayOrders)Offers.StableSort(''')
    s=patch(s,'        for(const auto& Offer:Offers){\n            const FString Id=S(Offer,"id");',
             '''        const bool Twinned=Browsing&&PairedLoads(Offers);
        for(const auto& Offer:Offers){
            const FString Id=S(Offer,"id");''')
    s=patch(s,'            if(AwayOrders)Content=SNew(SBox)', '''            if(Twinned&&(Id==TEXT("relief")||Id==TEXT("greenhouse")))Content=BothPorts(Offer,Selected,Offers);
            if(AwayOrders)Content=SNew(SBox)''')
    s=patch(s,'        if(Browsing&&!CargoAtMarket(Mid,Q))ComparePumps(Mid,Offers,Q);',
             '        if(Browsing)CargoAtMarket(Mid,Q);')
    s=patch(s,'        const bool Context=PortStory(Detail,Preview);',
              '''        const bool PairedOffer=Twinned&&(Preview==TEXT("relief")||Preview==TEXT("greenhouse"));
        const bool Context=PairedOffer||PortStory(Detail,Preview);
        if(PairedOffer){
            if(Preview==TEXT("relief"))Line(Detail,TEXT("净水、营养食品、常温医疗包，各 4 U。"),18);
            else Line(Detail,TEXT("收货方    麦穗农业合作社"),18);
        }''')
    s=patch(s,'Row298(Detail,TEXT("航线风险"),WFSecurity::Grade(Risk));',
             'Row298(Detail,TEXT("航线风险"),I(Risk,"tier")==1?FString(TEXT("常规")):WFSecurity::Grade(Risk));')
    s=patch(s,'const FString UnitT=Header?TEXT("货量")','FString UnitT=Header?TEXT("货量")')
    s=patch(s,'        if(Need>0)Readout=FString::Printf(TEXT("缺 %d U"),Need);',
            '        if(Need>0)UnitT=FString::Printf(TEXT("%d U\\n缺 %d U"),I(Item,"units"),Need);')
    s=patch(s,'[WatchLabel(UnitT,Header?16:23,Soft,!Header)]','[WatchLabel(UnitT,Header||Need>0?16:23,Need>0?WFBenchColor::Loss:Soft,!Header&&Need<=0)]')
    s=patch(s,'WatchLabel(Readout,16,Signal)','WatchLabel(Readout,16,Need>0?Soft:Signal)')
    # The special narration is for the starter set only. If the contract is
    # changed, preserve the original story instead of a stale list of goods.
    s=patch(s,'if(S(Offer,"id")==TEXT("relief")&&S(Offer,"destination")==TEXT("relay"))Mask|=1;',
              'if(S(Offer,"id")==TEXT("relief")&&I(Offer,"units")==12&&S(Offer,"destination")==TEXT("relay"))Mask|=1;')
    # An older, in-flight save has a valid freight contract but no shift
    # ledger. Show the receiver and real signed status, not an opening quote.
    s=patch(s,'            return WFEconomy::PortWatch(Live,Selected,S(M(Live,"flight"),"dock"),true);',
            '''            if(Selected==TEXT("relief")&&!Has(M(Live,"economy"),"dispatch")){
                const auto& C=Runtime->Game->Cargo;
                return C.PendingUnits()>0 ? FString(TEXT("远望站观测组已签收，物资待入库。")):
                    FString(TEXT("补给已交给远望站观测组。"));
            }
            return WFEconomy::PortWatch(Live,Selected,S(M(Live,"flight"),"dock"),true);''')
    # One amber row and an outlined reservation is enough. A settling
    # pallet is guided, but does not get mint ink before the latch is closed.
    write(name,s)
    name='WayfarerHoldPlan298.h'
    s=patch(read(name),'else if(Due)Message=Transit?TEXT("转运中"):TEXT("预留");','else if(Due&&Transit)Message=TEXT("转运中");')
    s=patch(s,'const FString Readout=Incoming?FString::Printf(TEXT("预留 %d U"),Due):',
               'const FString Readout=Incoming?(Transit?FString::Printf(TEXT("%d U"),Due):FString::Printf(TEXT("预留 %d U"),Due)):')
    write(name,s)
