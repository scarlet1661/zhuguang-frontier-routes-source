"""T0064. One rule for prospective cores, existing tray cards and confirmed storage."""
def install(change, read, unit):
    change('ClientHUD.cpp',('bool PrivateRoomOffline();\n    WFData::Map PreviousDesk();',
        'bool PrivateRoomOffline();\n    bool SharedFreightEnabled();\n    WFData::Map PreviousDesk();'))
    mark='void FieldDesk298('
    chart='    Row298(Mid,TEXT("砾环  /  勘采窗口"),FString::Printf(TEXT("%02d   ·   %s"),face+1,*id),WFBenchColor::Text);'
    card='            column->AddSlot().AutoHeight().Padding(3,5,1,0)[WatchLabel(cue,16,q.waiting()?WFBenchColor::Amber:WFBenchColor::Secondary)];'
    change('Workbench298.inl',
        (mark,unit('sample_rule371.inl')+'\n'+unit('sample_ui371.inl')+'\n'+mark),
        (chart,unit('sample_row371.inl').rstrip()),
        (card,card+"""
            if(pairs371){
                const int verdict371=prospect371(j);
                column->AddSlot().AutoHeight().Padding(3,1,1,0)[WatchLabel(ReadBox371(verdict371,held371),16,
                    verdict371==ZGStrata::Ok?WFBenchColor::Good:WFBenchColor::Secondary)];
            }"""),
        ('''            if(n&&pick.Rock==b.One.Rock)Kicker(right,TEXT("请换岩体"));
            else if(!FS::fresh(b,pick))Kicker(right,TEXT("已交样，可开采"));''',
         '''            const int why371=BoxRule371(b,pick,now,false);
            if(why371!=FS::Ok)Kicker(right,ReadBox371(why371,n),WFBenchColor::Amber);'''),
        ('if(l.Line)BenchAction(TEXT("bore:archive"),TEXT("留作科研样本…"),',
         'if(l.Line)BenchAction(TEXT("bore:archive"),code371==ZGStrata::Ok?TEXT("留作科研样本…"):TEXT("查看样品匣"),'))
    mark='        if(!Sub.IsEmpty())Line(Card,Sub,21);'
    change('Navigation580.inl',(mark,'''        if(Target==TEXT("belt_mine")&&Target==S(D,"dockedId"))
            Sub=BeltPreview371(AssaySelected,AssayTrace);
'''+mark))
