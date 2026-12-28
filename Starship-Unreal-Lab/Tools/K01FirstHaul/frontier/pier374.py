"""T0071. The primary navigation input keeps its position as live offers change."""
def install(change,read,unit):
    corner='Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(32,86)[BenchButton(TEXT("travel"),UI.TravelCaption+TEXT("   C"),[this](){Depart298();})];'
    anchor='Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(34,22)[Controls];'
    meter='Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(32,84,0,0)'
    change('Workbench298.inl',
        (anchor,anchor+"""
    // Reserve one layout lane for both controls. Never paint or hit-test
    // a time estimate over the navigation control below the flight row.
    auto PortActions374=SNew(SVerticalBox);
    Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0,86,32,0)[PortActions374];
    if(!Pursuit404&&!UI.Docked&&!G.External&&!UI.Auto){
        PortActions374->AddSlot().AutoHeight().HAlign(HAlign_Right)
            [BenchButton(TEXT("travel"),UI.TravelCaption+TEXT("   C"),[this](){Depart298();})];
    }"""),
        (meter,'PortActions374->AddSlot().AutoHeight().HAlign(HAlign_Right).Padding(0,8,0,0)'),
        ('}else if(!Pursuit404&&!UI.Auto){\n                '+corner+'\n            }','}'))
