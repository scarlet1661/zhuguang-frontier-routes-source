"""Once per view: the route strip, the captain's log and the boarding prompt."""
def apply(read,write,unit,patch,version):
    f='WayfarerNavigation580.inl'
    s=read(f)
    # Worst case on a standard 24 U ship is six relief-port orders and one
    # greenhouse order. Keep them on a single page at the design resolution.
    s=patch(s,'Padding(0,0,0,20)[WorkbenchColumn(Card)]','Padding(0,0,0,11)[WorkbenchColumn(Card)]')
    s=patch(s,'Padding(12,9,12,4)[Band];','Padding(12,4,12,3)[Band];')
    s=patch(s,'Ruling(TaskList,3.f);','Ruling(TaskList,2.f);')
    s=patch(s,'SNew(SBox).Padding(FMargin(14,10))[Row]','SNew(SBox).MinDesiredHeight(40).Padding(FMargin(13,3))[Row]')
    s=patch(s,'Padding(0,0,0,3)[ButtonRow];','Padding(0,0,0,1)[ButtonRow];')
    # Give each landing group a fixed top-aligned section.
    # Larger itineraries still scroll. The first visible task in a group
    # names its destination whenever the section heading has scrolled away.
    # Fixed-height task rows use the *same* offset as SScrollBox on this scale.
    s=patch(s,'        auto TaskList=SNew(SVerticalBox);','''        auto TaskList=SNew(SVerticalBox);
        const auto ListViewport=SNew(SScrollBox);
        TWeakPtr<SScrollBox> ViewportWeak=ListViewport;
        int FlowY=0;
        constexpr int OrderStep=41;
        constexpr int HeadStep=38;''')
    s=patch(s,'            TaskList->AddSlot().AutoHeight().Padding(12,4,12,3)[Band];\n            Ruling(TaskList,2.f);',
        '''            TaskList->AddSlot().AutoHeight()[SNew(SBox).HeightOverride(HeadStep).Padding(FMargin(13,5,13,2))[Band]];
            FlowY+=HeadStep;''')
    s=patch(s,'          for(const auto& V:Tasks){','''          bool LeadingRow=true;
          for(const auto& V:Tasks){''')
    s=patch(s,'            Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Indication,17,WFBenchColor::Secondary)];','''            if(!Place.IsEmpty()){
                auto Sticky=WatchLabel(Place==Target?FString(TEXT("送往此地")):WFEconomy::PortName(Place),16,WFBenchColor::Secondary);
                Sticky->SetVisibility(TAttribute<EVisibility>::CreateLambda([ViewportWeak,FlowY,LeadingRow](){
                    if(auto Pane=ViewportWeak.Pin()){
                        float Start=Pane->GetScrollOffset();
                        if(Start>(LeadingRow?FlowY-14.f:FlowY-OrderStep+10.f) && Start<=FlowY+10.f)return EVisibility::HitTestInvisible;
                    }
                    return EVisibility::Collapsed;
                }));
                Row->AddSlot().AutoWidth().Padding(6,0,14,0).VAlign(VAlign_Center)[Sticky];
            }
            FlowY+=OrderStep;LeadingRow=false;
            Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Indication,17,WFBenchColor::Secondary)];''')
    s=patch(s,'TaskList->AddSlot().AutoHeight().Padding(0,0,0,1)[ButtonRow];',
         'TaskList->AddSlot().AutoHeight()[SNew(SBox).HeightOverride(OrderStep).Padding(FMargin(0,0,0,1))[ButtonRow]];')
    s=patch(s,'Right->AddSlot().FillHeight(1)[SNew(SScrollBox)+SScrollBox::Slot()[TaskList]];',
         'ListViewport->AddSlot()[TaskList];Right->AddSlot().FillHeight(1)[ListViewport];')
    write(f,s)

    f='WayfarerClientHUD.cpp'
    s=read(f)
    i=s.index('        if(Panel==TEXT("journal")){')
    j=s.index('        if(!Panel.IsEmpty()){',i)
    s=s[:i]+unit('logbook.inl')+'\n'+s[j:]
    s=patch(s,'return !Runtime->Game->Paused&&!ToastText().IsEmpty()',
              'return Runtime->Game->Panel!=TEXT("journal")&&!Runtime->Game->Paused&&!ToastText().IsEmpty()')
    s=patch(s,'if(G.Cargo.Busy())return G.Cargo.Waiting?TEXT("装卸暂停 · 请留出通道"):TEXT("装卸中");',
        '''if(G.Cargo.Busy())return G.Cargo.Waiting?TEXT("请让出搬运通道"):
            G.Cargo.PendingUnits()==0?TEXT("搬运车归位中"):G.Cargo.TransferOutbound()?TEXT("卸货中"):TEXT("装货中");''')
    write(f,s)
