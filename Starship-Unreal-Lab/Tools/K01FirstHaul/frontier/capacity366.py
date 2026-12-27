"""One production-history pass during a verified ledger replay. No extra save records."""
def install(change,read,unit):
    head=unit('capacity366.h')+unit('history363.h').replace('struct Archive {','struct Archive {\n'+unit('capacity366_archive.inl'))
    change('Economy.cpp',(unit('history363.h'),head),
        ('if(!ZGRegion::advance(x,requested,a)||!Partner::tick(E,x,a))return false;',unit('capacity366_watch.inl').strip()),
        ('const auto after363=Partner::read(Replay);',unit('capacity366_bind.inl').strip()))
    change('ClientHUD.cpp',(unit('history363.h'),head))
    wb=read('WayfarerWorkbench298.inl')
    a=wb.index('        if(!built)act(Mid,Ch::Expand')
    b=wb.index('        if(!built)Kicker(Mid,TEXT("需原料与空仓"));',a)+len('        if(!built)Kicker(Mid,TEXT("需原料与空仓"));')
    into='''        Mid->AddSlot().AutoHeight()[BenchButton(TEXT("co:plant366"),built?TEXT("查看开工记录"):TEXT("扩建试算    640 CR"),
            [this](){FoldDesk();Plant366=-1;Page366=0;CharterPage=4;CharterReply.Empty();Rebuild();})];'''
    tab='[this,k](){FoldDesk();CharterPage=k;CharterReply.Empty();Rebuild();}'
    before='const auto live362=ZGLimits362::inspect(x362,b);'
    change('Workbench298.inl',(wb[a:b],into),
        ('int Vessel363=0,Route363=0,Trip363=-1;','int Vessel363=0,Route363=0,Trip363=-1;\n    int Plant366=-1,Page366=0;'),
        ('k<(b.Serial?4:3);','k<(b.Serial?5:3);'),
        ('k==2?TEXT("航次账"):TEXT("分船账"),','k==2?TEXT("航次账"):k==3?TEXT("分船账"):TEXT("产线"),'),
        (tab,tab.replace('CharterPage=k;','CharterPage=k;Plant366=-1;Page366=0;')),
        (before,unit('capacity366_panel.inl')+'        '+before),
        ('Row298(Right,TEXT("累计增产"),','Row298(Right,TEXT("各站合计增产"),'))
