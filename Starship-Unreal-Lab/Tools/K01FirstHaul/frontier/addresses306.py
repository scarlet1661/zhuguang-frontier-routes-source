"""One physical address per slot. Keep trade quantities and freight positions independent."""

def install(change,read,unit):
    hud=read("WayfarerClientHUD.cpp")
    view=read("WayfarerWorkbench298.inl")
    def section(text,start,stop,within):
        base=text.index(start,text.index(within))
        return text[base:text.index(stop,base+len(start))]
    change("ClientHUD.cpp",
        (section(hud,'    void TraceSlot(','    float Span()const','struct FHaulLens252 final'),
         '    '+unit('bay_address306.inl')),
        ('Lens->TraceSlot(g,out,top+1);\n        return top+2;',
         'Lens->TraceSlot(g,out,top+1);\n        return top+5;'),
        # The thin edge of an offer never reads as a latched unit.
        ('''line(a,h*.5f,b,h*.5f,(in||out)?fire:(shipped?salt:lead),(in||shipped||hold)?.95f:.34f,h*.66f);''',
         '''if(in){
                    line(a,h*.5f,b,h*.5f,lead,.36f,h*.64f);
                    line(a,h*.22f,b,h*.22f,fire,.97f,2.5f);
                }else line(a,h*.5f,b,h*.5f,out?fire:(shipped?salt:lead),(shipped||hold)?.95f:.34f,h*.66f);'''))
    # A canceled quotation must not immediately draw the same imaginary
    # pallets again. Picking a good, a quantity or an offer resumes preview.
    before='TradePanel.Clear();Rebuild();'
    hide='TradePanel.Clear();if(FreightLens252)FreightLens252->PostTrade=true;Rebuild();'
    key='if(Bench==EBench::Dock&&DockSection==TEXT("market")&&(TradePanel.Quote||!TradePanel.Feedback.IsEmpty())){'
    cancel='TEXT("取消报价"),[this](){'
    scope='TSharedRef<SWidget> FreightDeck249('
    change("Workbench298.inl",
        (key+before,key+hide),(cancel+before,cancel+hide),
        ('        FVector2f origin;\n        bool upper;','        bool upper;'),
        ('        const auto h=cargo.Homes[j];\n        const int aboard=','        const int aboard='),
        ('0,0,\n            FVector2f(h.Z,h.X),tray.Upper});','0,0,tray.Upper});'),
        (section(view,'    // Same orthographic ray as revealed.py.','    const auto targetFor=',scope),
         '''    // Selectors read in stamped order like F3. .to is computed above,
    // in the vessel's real allocation order, before this display-only sort.
    trays.Sort([](const FTray249& a,const FTray249& b){return a.slot<b.slot;});
'''),
        ('    lens->Touched.Reset();','''    lens->Touched.Reset();
    lens->AddressFont306=Style(16);
    lens->Addresses306.Reset();
    for(const auto& a:trays)
        lens->Addresses306.Add(FHaulLens252::FAddress306{a.slot,a.n,selling?-a.delta:a.delta,a.upper});'''),
        ('const int after=tray.aboard+(selling?-1:1)*tray.delta;',
         'const bool moving306=busy&&cargo.BayMoving(i);'),
        (section(view,'        head->AddSlot().FillWidth(1).VAlign(VAlign_Center)','        spec->AddSlot().AutoHeight().Padding(0,6,0,0)',scope),
         '''        const FLinearColor tint306=changing?WFBenchColor::Amber:
            tray.aboard?WFBenchColor::Good:WFBenchColor::Secondary;
        head->AddSlot().AutoWidth().VAlign(VAlign_Center)
            [WatchLabel(caption,16,tint306)];
        if(tray.delta||moving306){
            const auto diff306=tray.delta?FString::Printf(TEXT("%+d"),selling?-tray.delta:tray.delta):FString(TEXT("在途"));
            head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8,0,0,0)
                [WatchLabel(diff306,16,tint306,tray.delta!=0)];
        }
        head->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(7,0,0,0)
            [WatchLabel(FString::Printf(TEXT("%d/%d"),tray.aboard,tray.n),17,
                tray.aboard?WFBenchColor::Text:WFBenchColor::Secondary,true)];
        spec->AddSlot().AutoHeight()[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
            .StretchDirection(EStretchDirection::DownOnly)[SNew(SBox).MinDesiredWidth(trays.Num()>4?139.f:173.f)[head]]];
'''))
