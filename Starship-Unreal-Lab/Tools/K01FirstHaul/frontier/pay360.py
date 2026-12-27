"""Show the real reserve, its settlement and current purchasing authority."""
def install(change,read,unit):
    key='void WatchKey298(TSharedRef<SVerticalBox> box,int op,const FString& label,bool available){'
    crew='void Crew299(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){'
    call='[this,Id](){Command(TEXT("crew:")+Id);}'
    body=read('WayfarerWorkbench298.inl').split(crew,1)[1].split('bool CargoDesk298()',1)[0]
    assert body.count(call)==2
    altered=body.replace(call,'[this,Id,stamp360](){if(StillHere360(stamp360))Command(TEXT("crew:")+Id);}')
    altered=altered.replace('Row298(Detail,TEXT("每航程工资"),CR298(WFEngineer::Wage),WFBenchColor::Text,true);',
       '''const auto stamp360=RosterStamp360(D);
        const int gap360=WFEngineer::Wage-I(D,"credits");
        if(Hired&&!I(C,"escrow")&&gap360>0)
            Row298(Detail,TEXT("离港工资还差"),CR298(gap360),WFBenchColor::Amber,true);
        else Row298(Detail,I(C,"escrow")?TEXT("靠港结清"):TEXT("离港预留"),CR298(WFEngineer::Wage),WFBenchColor::Text,true);''')
    altered=altered.replace('Row298(Mid,TEXT("本航程已预留"),CR298(I(C,"escrow")),WFBenchColor::Text,true);','WageRow360(Mid,D);')
    altered=altered.replace('Act(TEXT("dismiss"),TEXT("解约"));',
        '''if(!WFEconomy::DutyPost(M(D,"economy")).IsEmpty())Line(BenchActions.ToSharedRef(),TEXT("撤回值班任务后可解约"),17);
        Act(TEXT("dismiss"),TEXT("解约"));''')
    assert '本航程已预留' not in altered and 'WageRow360(Mid,D)' in altered and 'stamp360=RosterStamp360(D)' in altered
    change('Workbench298.inl',(body,altered),(key,unit('pay360.inl')+key),
       ('const int rev=I(M(M(game.Session.Data(),"economy"),"watch"),"rev");',
        'const auto stamp=RosterStamp360(game.Session.Data());\nconst int rev=I(M(M(game.Session.Data(),"economy"),"watch"),"rev");'),
       ('[this,op,rev](){','[this,op,rev,stamp](){\nif(!StillHere360(stamp))return;'),
       ('if(Bench==EBench::Work)Topic(box,TEXT("轮机员"),25);','if(Bench==EBench::Work){Topic(box,TEXT("轮机员"),25);WageRow360(box,d);}'),
       ('Post(TEXT("船员支出"),-I(Window,"crewCost"));','Post(TEXT("工资预留"),-I(Window,"crewCost"));'))
    depart='if(!Flight.State.Dock.IsEmpty() && Flight.State.Dock!=TEXT("relay") && Flight.Destination==TEXT("relay")'
    change('Gameplay.cpp',(depart,'''if(!Flight.State.Dock.IsEmpty()&&Flight.CanTravel&&!Flight.ReadOnly&&Aboard()&&!Cargo.Busy()
       &&Flight.Destination!=Flight.State.Dock&&WFEngineer::Employed(Session.Data())){
        const int gap=WFEngineer::Wage-I(Session.Data(),"credits");
        if(gap>0){Message=FString::Printf(TEXT("轮机员工资还差 %d CR"),gap);return false;}
    }
    '''+depart))
    change('GameplayEngineer.cpp',
       ('if(Command==TEXT("dismiss"))return !WFDriveDamage::CrewAssigned(D)',
        'if(Command==TEXT("dismiss"))return !EngineerSaveFailed&&WFEconomy::DutyPost(M(D,"economy")).IsEmpty()&&!WFDriveDamage::CrewAssigned(D)'),
       (r'+FString::Printf(TEXT("\n每航程80 CR · 本航程已预留 %d CR\n材料：%s · 单次故障额度 %d CR"),I(C,"escrow"),B(C,"parts")?TEXT("已授权"):TEXT("未授权"),I(C,"budget"))',
        r'''+(I(C,"escrow")?FString::Printf(TEXT("\n第 %d 程 · 已预留 %d CR，靠港结清"),I(C,"leg"),I(C,"escrow")):FString::Printf(TEXT("\n离港预留工资 %d CR"),WFEngineer::Wage))+(B(C,"parts")?TEXT("\n泵芯已授权"):TEXT("\n泵芯未授权"))'''))
    policy='auto C=Crew(D);auto E=Row(C,"crew_policy",0);'
    change('Engineer.cpp',(policy,'''if(!Parts)Budget=0;
    auto C=Crew(D);auto J=M(C,"job");
    if(!Parts&&B(C,"parts")&&B(C,"assist")&&!B(J,"held")
        &&In(S(J,"action"),{"spare","replace"})&&S(J,"phase")!=TEXT("complete")){
        Set(J,"progress",0.);Set(J,"phase","permission");
    }
    auto E=Row(C,"crew_policy",0);'''))
