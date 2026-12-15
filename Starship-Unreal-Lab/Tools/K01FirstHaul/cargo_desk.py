"""Use the real cargo feed and hold plan as the two columns of a single dispatch page."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=patch(s,'auto Pad=Primary?FMargin(20,12):Row?', '''const bool Launch=Id==TEXT("travel")&&Bench==EBench::Work;
        auto Pad=(Launch||Primary)?FMargin(20,12):Row?''')
    s=patch(s,'Row298(Right,Role,Name,WFBenchColor::Text,true);','Row298(Right,Role,Name);')
    s=patch(s,'void Work298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){','''bool CargoDesk298() const{
        return Bench==EBench::Work && UI.Docked && !Runtime->Game->Cargo.UsesCustomRig() &&
            IsValid(Runtime->Cargo.Get());
    }
    void Work298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){''')
    begin=s.index('                for(bool Repair:{false,true}){')
    end=s.index('            Work298(Mid,Right);',begin)
    s=s[:begin]+'''                if(!CanReadBerthBoard()||!SameBerthBill())ReadingBerthBoard=false;
                auto Tools=SNew(SHorizontalBox);
                auto SectionButton=[&](TSharedRef<SWidget> Widget){
                    if(CargoDesk298())
                        Tools->AddSlot().AutoWidth().Padding(0,0,18,0)[SNew(SBox).WidthOverride(130)[Widget]];
                    else Left->AddSlot().AutoHeight().Padding(0,3)[Widget];
                };
                const auto SectionRole=CargoDesk298()?EBenchControl::Tab:EBenchControl::Row;
                for(bool Repair:{false,true}){
                    if(!UI.Docked&&!Repair)continue;
                    FString Name=Repair?TEXT("维修"):TEXT("装卸");
                    SectionButton(BenchButton(Name,Name,[this,Repair](){RepairSection=Repair;ReadingBerthBoard=false;Rebuild();},
                        true,(!ReadingBerthBoard&&RepairSection==Repair)||!UI.Docked,false,false,SectionRole));
                }
                if(CanReadBerthBoard()&&(RepairSection||ReadingBerthBoard)){
                    if(!CargoDesk298())Ruling(Left,12.f);
                    SectionButton(BenchButton(TEXT("quay:next"),TEXT("下一趟"),[this](){BrowseReceivers();},
                        true,ReadingBerthBoard,false,false,SectionRole));
                }
                if(CargoDesk298()){
                    Tools->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center)[WatchLabel(TEXT("红隼"),19,WFBenchColor::Secondary)];
                    Mid->AddSlot().AutoHeight().Padding(0,0,0,13)[Tools];
                }
            '''.rstrip(' ')+s[end:]
    s=patch(s,'''            Columns->AddSlot().FillWidth(.158f)[WorkbenchColumn(Left,WFBenchColor::ELeaf::Nav)];
            Columns->AddSlot().FillWidth(.48f)[WorkbenchColumn(Mid,WFBenchColor::ELeaf::Manifest)];
            Columns->AddSlot().FillWidth(.362f)[WorkbenchColumn(DetailColumn,WFBenchColor::ELeaf::Dispatch)];''','''            if(!CargoDesk298())
                Columns->AddSlot().FillWidth(.158f)[WorkbenchColumn(Left,WFBenchColor::ELeaf::Nav)];
            Columns->AddSlot().FillWidth(CargoDesk298()?.54f:.48f)[WorkbenchColumn(Mid,WFBenchColor::ELeaf::Manifest)];
            Columns->AddSlot().FillWidth(CargoDesk298()?.46f:.362f)[WorkbenchColumn(DetailColumn,WFBenchColor::ELeaf::Dispatch)];''')
    begin=s.index('        if(ReadingBerthBoard&&CanReadBerthBoard()&&SameBerthBill()){')
    next_=s.index('    const auto Ticket=G.Session.Data();',begin)
    end=s.index('    const auto PortTrade=[&]',next_)
    address=s[next_:end]
    s=s[:begin]+address+'''        const bool Browse=ReadingBerthBoard&&CanReadBerthBoard()&&SameBerthBill();
        const bool LiveDesk=CargoDesk298()&&!Browse;
        if(Browse){
            BerthBoard(Mid);
        }else{
            BayView298(Mid);
            if(HasPortBoard())BenchAction(TEXT("work:offers"),TEXT("本港委托"),[this](){ShowLocalOffers();},true,true);
            auto Diagram=SNew(SWayfarerHoldPlan).Runtime(Runtime.Get()).Font(Font).Motion(Motion);
            if(LiveDesk)
                Right->AddSlot().AutoHeight().Padding(0,3,0,10)[SNew(SBox).HeightOverride(410.f)[Diagram]];
            else Mid->AddSlot().FillHeight(1).VAlign(VAlign_Center)[Diagram];
            auto Manifest=LiveDesk?Right:Mid;
            Manifest->AddSlot().AutoHeight()[Dynamic([this](){
                const auto& C=Runtime->Game->Cargo;int Units=0;
                for(int Slot=0;Slot<5;++Slot)Units+=C.BayUnitsOnBoard(Slot);
                return FString::Printf(TEXT("在船   %d / %d U"),Units,UI.Capacity);},22)];
            if(LiveDesk)Ruling(Right,13.f);
        }
        auto Quay=LiveDesk?Mid:Right;
    '''.rstrip(' ')+s[end:]
    s=patch(s,'if(Cargo.Busy())Right->AddSlot().AutoHeight().Padding(0,8)[StateLabel];','''if(Cargo.Busy()){
        Quay->AddSlot().AutoHeight().Padding(0,8)[StateLabel];
    }''')
    s=patch(s,'ParcelGauge(Right,!(ReadingBerthBoard&&CanReadBerthBoard()&&SameBerthBill()));','ParcelGauge(Quay,!Browse);')
    s=patch(s,'Row298(Right,TEXT("已入库"),FString::Printf(TEXT("%d U"),Cargo.ReceivedThisBatch()));','Row298(Quay,TEXT("已入库"),FString::Printf(TEXT("%d U"),Cargo.ReceivedThisBatch()));')
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=patch(read(f),'SNew(SBox).HeightOverride(348).Visibility(EVisibility::HitTestInvisible)[Contents]',
            'SNew(SBox).HeightOverride(CargoDesk298()?389.f:348.f).Visibility(EVisibility::SelfHitTestInvisible)[Contents]')
    write(f,s)
