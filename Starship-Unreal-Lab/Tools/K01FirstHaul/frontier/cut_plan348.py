"""Both cuts use the shop's actual ore offers. State still changes only on acceptance."""
def install(change, read, unit):
    change("Workbench298.inl",
        ('    bool Room=false,CanOrder=false;', '    int Discarded=0;\n    bool Room=false,CanOrder=false;'),
        ('        q.Advance=-cut.Delta;q.ShareBP=sample.ShareBP;',
         '        q.Advance=-cut.Delta;q.ShareBP=sample.ShareBP;q.Discarded=sample.Discarded;'),
        ('        Line(Right,TEXT("开采方案"),26);',
         '''        auto cutTitle=SNew(SHorizontalBox);
        cutTitle->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(TEXT("开采方案"),26,WFBenchColor::Text)];
        cutTitle->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(FString::Printf(TEXT("可用 %d U"),free),19,WFBenchColor::Text)];
        Right->AddSlot().AutoHeight()[cutTitle];'''),
        ('        const auto split=offer(AssayPick?SA::Selective:SA::Share);',
         '''        const auto whole=offer(SA::Share);
        const auto picked=offer(SA::Selective);
        const auto& split=AssayPick?picked:whole;'''),
        ('        if(!split.Units||!hire.Units||!ship.Units)', '        if(!whole.Units||!picked.Units||!hire.Units||!ship.Units)'),
        ('''        Row298(Right,FString::Printf(TEXT("原矿  %.1f%%   ·   %d s"),double(split.Metal)/split.Units/100.,split.Seconds),
            FString::Printf(TEXT("%d / %d U"),split.Units,free),split.Room?WFBenchColor::Text:WFBenchColor::Loss,true);
''',unit('sample_cut348.inl')))
