"""Flight deck typography and port pages. The original command handlers,
audit buttons, write failures and economy remain authoritative."""
def apply(read,write,unit,patch,version):
    def replace_span(s,beg,end,new):
        a=s.index(beg)
        b=s.index(end,a+len(beg))
        return s[:a]+new+s[b:]
    name='WayfarerRuntime.cpp'
    s=read(name)
    s=patch(s,'Wheel.ImageSize=FVector2f(1536,1024)','Wheel.ImageSize=FVector2f(1872,1404)')
    s=patch(s,'Span(Width,.6555f*Width)','Span(Width,.75f*Width)')
    s=patch(s,'(716.f+38.f*Coast)','(686.f+33.f*Coast)')
    s=patch(s,'(1007,337)','(994,348)')
    write(name,s)
    name='WayfarerTitle316.inl'
    s=read(name).split('void DrawTitle(')[0]
    s=patch(s,'FSlateBrush VisorArt[5];','')
    write(name,s+unit('visor_folio.inl'))
    write('WayfarerWorkbenchColors.h',unit('flightdesk.h'))
    name='WayfarerWorkbench298.inl'
    s=read(name)
    s=patch(s,'    TSharedRef<SWidget> SelectedContent(',unit('edge_keys.inl')+'\n    TSharedRef<SWidget> SelectedContent(')
    s=patch(s,'if(IsTab)Accent->SetHeightOverride(4.f);else Accent->SetWidthOverride(4.f);',
            'if(IsTab)Accent->SetHeightOverride(2.f);else Accent->SetWidthOverride(2.5f);')
    s=patch(s,'auto Content=SNew(SBox).Padding(FMargin(14,9))[SNew(STextBlock).Text(T(Caption)).Font(Style(FontSize)).ColorAndOpacity(Ink)];',
            'auto Content=DeskButtonFace(Id,Caption,Role,Selected,Primary,FontSize,Ink);')
    s=replace_span(s,'        return SNew(SBorder).BorderImage(Theme->Brush(TEXT("panel_solid"))).BorderBackgroundColor(Ink298(TEXT("c9caca")))',
        '    // Normal ship service board.','''        return NavEdge(Content,WFBenchColor::ELeaf::Strip,FMargin(12,15));
    }
    TSharedRef<SWidget> WorkbenchColumn(TSharedRef<SWidget> Content,WFBenchColor::ELeaf Section=WFBenchColor::ELeaf::Manifest){
        return NavEdge(Content,Section,FMargin(Section==WFBenchColor::ELeaf::Nav?24.f:30.f,25.f));
    }
''')
    s=patch(s,'        auto Tabs=SNew(SHorizontalBox);\n        for(EBench Id:', '''        if(!ExtraServices&&Bench!=EBench::Helm)
            Frame->AddSlot()[SNew(WFBenchColor::SPlate).Section(WFBenchColor::ELeaf::Desk)];
        else if(Bench==EBench::Helm&&!ExtraServices)
            Frame->AddSlot().VAlign(VAlign_Top)[SNew(SBox).HeightOverride(152.f)
                [SNew(WFBenchColor::SPlate).Section(WFBenchColor::ELeaf::Top)]];
        auto Tabs=SNew(SHorizontalBox);
        for(EBench Id:''')
    s=patch(s,'Padding(32,24)[Tabs]', 'Padding(34,22)[Tabs]')
    s=patch(s,'Padding(32,24)[Controls]', 'Padding(34,22)[Controls]')
    a=s.index('            auto Controls=SNew(SHorizontalBox);')
    b=s.index('Padding(34,22)[Controls]',a)
    assert s[a:b].count(';})];')==5
    s=s[:a]+s[a:b].replace(';})];',';},true,false,false,false,EBenchControl::Glance)];')+s[b:]
    s=patch(s,'Value=Dynamic(Read,26);','Value=Dynamic(Read,22);')
    s=patch(s,'Line(Col,Caption,16);','Col->AddSlot().AutoHeight().Padding(0,2,0,4)[WatchLabel(Caption,16,WFBenchColor::Secondary)];')
    s=patch(s,'RaisedDock?100:UI.Docked','RaisedDock?89:UI.Docked')
    s=replace_span(s,'            Columns->AddSlot().FillWidth(.16f)',
                   '        }\n        auto Why=Dynamic(','''            Columns->AddSlot().FillWidth(.158f)[WorkbenchColumn(Left,WFBenchColor::ELeaf::Nav)];
            Columns->AddSlot().FillWidth(.48f)[WorkbenchColumn(Mid,WFBenchColor::ELeaf::Manifest)];
            Columns->AddSlot().FillWidth(.362f)[WorkbenchColumn(DetailColumn,WFBenchColor::ELeaf::Dispatch)];
            Frame->AddSlot().Padding(35,95,35,32)[Columns];
''')
    s=patch(s,'Line(Left,Dock?WFEconomy::PortName(G.Flight.State.Dock):TEXT("作业"),28);',
        '''Left->AddSlot().AutoHeight().Padding(8,4,0,8)[WatchLabel(Dock?WFEconomy::PortName(G.Flight.State.Dock):TEXT("作业"),26,WFBenchColor::Text)];''')
    s=patch(s,'Ruling(Left,12.f);\n            if(Dock)', 'Ruling(Left,18.f);\n            if(Dock)')
    s=patch(s,'FMargin(14,Header?5:8)','FMargin(16,Header?7:10)')
    s=patch(s,'const auto Size=Place.Len()>16?24:30;', 'const auto Size=Place.Len()>16?24:32;')
    s=patch(s,'[GaugeRail(31.f,3.f,Place==TEXT("meadow")?WFBenchColor::Good:WFBenchColor::Amber)];',
                 '[GaugeRail(43.f,2.f,Place==TEXT("meadow")?WFBenchColor::Good:WFBenchColor::Amber)];')
    s=patch(s,'HeightOverride(Wide?266.f:196.f)', 'HeightOverride(Wide?276.f:198.f)')
    s=patch(s,'[SNew(SImage).Image(PortPhoto(Place))]','''[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
            [SNew(SBox).WidthOverride(1152.f).HeightOverride(384.f)[SNew(SImage).Image(PortPhoto(Place))]]]
        +SOverlay::Slot()[SNew(WFBenchColor::SPlate).Section(WFBenchColor::ELeaf::Aperture)]''')
    s=patch(s,'auto Slip=SNew(SVerticalBox);\n    Ruling(Slip,13.f);','''auto Slip=SNew(SVerticalBox);
    Ruling(Slip,15.f);''')
    s=patch(s,'    Detail->AddSlot().AutoHeight()[Total];','''    Detail->AddSlot().AutoHeight().Padding(0,1,0,6)[Total];''')
    s=patch(s,'CR298(Value),32,Ink,true)','CR298(Value),35,Ink,true)')
    s=patch(s,'    auto Footer=SNew(SVerticalBox);\n    Footer->AddSlot().AutoHeight().Padding(0,5,0,4)[WatchLabel(TEXT("另一趟常温货")',
            '''    auto Footer=SNew(SVerticalBox);
    Ruling(Footer,8.f);
    Footer->AddSlot().AutoHeight().Padding(0,5,0,4)[WatchLabel(TEXT("另一趟常温货")''')
    s=patch(s,'TEXT("无扣款净额"):TEXT("本批无扣款净额")','TEXT("预计净收入"):TEXT("本批预计净收入")')
    write(name,s)
    name='WayfarerClientHUD.cpp'
    s=read(name)
    s=patch(s,'[SNew(SBorder).BorderImage(Theme->Brush(TEXT("panel"))).Padding(16)[Status]]]',
         '[NavEdge(Status,WFBenchColor::ELeaf::Action,FMargin(20,13))]]')
    s=patch(s,'[SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(12,6))[SAssignNew(FooterBox,SBox)[KeyBar()]]]',
         '[NavEdge(SAssignNew(FooterBox,SBox)[KeyBar()],WFBenchColor::ELeaf::Strip,FMargin(14,10))]')
    s=patch(s,'[SNew(SBorder).BorderImage(Theme->Brush(TEXT("keycap"))).Padding(FMargin(7,3))[Plain(Key,18)]]',
         '[KeycapFolio(Key)]')
    s=patch(s,'Notification=Dynamic([this](){return ToastText();},17);','Notification=Dynamic([this](){return ToastText();},18);')
    write(name,s)
