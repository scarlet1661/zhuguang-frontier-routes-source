    const auto box371=WFEconomy::Logbook(E);
    const int held371=ZGStrata::count(box371);
    const auto prospect371=[&](int i){
        const auto pick371=FCollect371::Candidate(l,cards[i],i,AssayTrace,at,I(bank,"issued"));
        return BoxRule371(box371,pick371,at,(spent&(1<<i))!=0);
    };
    const bool see371=atBelt&&browsing;
    const int code371=see371?prospect371(rock):int(ZGStrata::Busy);
    const bool pairs371=see371&&held371==1;
    if(see371){
        const FString status371=pairs371?FString::Printf(TEXT("主样   %s"),UTF8_TO_TCHAR(ZGAssay::Sites[box371.One.Rock].Id)):ReadBox371(code371,held371);
        Row298(Mid,status371,FString::Printf(TEXT("%s   ·   第 %02d 层"),*id,face+1),
               pairs371?WFBenchColor::Text:code371==ZGStrata::Ok?WFBenchColor::Good:WFBenchColor::Amber);
    }else Row298(Mid,TEXT("砾环  /  勘采窗口"),FString::Printf(TEXT("%02d   ·   %s"),face+1,*id),WFBenchColor::Text);