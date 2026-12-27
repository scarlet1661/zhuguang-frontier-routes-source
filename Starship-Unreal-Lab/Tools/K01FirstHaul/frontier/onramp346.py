"""Only change the visible choices on the prospecting page, not stock or fees."""
def install(change, read, unit):
    change("Workbench298.inl",
        ('            Line(Right,TEXT("可借探针"),18);',
         '            Line(Right,cash==0?TEXT("借用探针   0 CR"):TEXT("可借探针"),18);'),
        ('        action(SA::BoreFirst+trace-1,FString::Printf(TEXT("取芯  %d s  ·  仅一次"),b.Drill),true,SpotConfirmed==rock&&FaceConfirmed==face);return;',
         '''        // Don't leak an undiscovered vein's grade via its hire quote.
        // Minimum hire in face(): one hardness level, at least two units.
        constexpr int minimumHire=75+17+2*10;
        if(!WFEconomy::Equipped(E,ZGBus::Collector)&&cash<FMath::Max(minimumHire,reading.Price))
            Row298(Right,TEXT("借用探针"),TEXT("0 CR"),WFBenchColor::Good,true);
        action(SA::BoreFirst+trace-1,FString::Printf(TEXT("取芯  %d s  ·  仅一次"),b.Drill),true,SpotConfirmed==rock&&FaceConfirmed==face);return;'''),
        ('        Row298(Right,aboard?TEXT("自采  /  现价"):TEXT("扣租金  /  现价"),CR298(SA::net(preview,place,at)-(aboard?0:b.Fee)),WFBenchColor::Text,true);',
         '''        const bool rentShort=!aboard&&cash<b.Fee;
        if(rentShort)Row298(Right,TEXT("租机还缺"),CR298(b.Fee-cash),WFBenchColor::Secondary,true);
        else Row298(Right,aboard?TEXT("自采  /  现价"):TEXT("扣租金  /  现价"),CR298(SA::net(preview,place,at)-(aboard?0:b.Fee)),WFBenchColor::Text,true);'''),
        ('        if(!aboard&&cash<b.Fee)note(Right,FString::Printf(TEXT("租机还缺 %d CR"),b.Fee-cash));\n',''),
        ('        action(op,TEXT("分成开采    自留 65%"),space,true);',
         '            action(op,rentShort&&space?TEXT("分成开采    免租 · 自留 65%"):TEXT("分成开采    自留 65%"),space,true);'),
        ('        action(AssayPick?SA::LeaseSelective:SA::Hire,TEXT("租机自采  ·  ")+CR298(b.Fee),space&&cash>=b.Fee);',
         '            if(!rentShort)action(AssayPick?SA::LeaseSelective:SA::Hire,TEXT("租机自采  ·  ")+CR298(b.Fee),space);'),
        ('        action(SA::Wash,TEXT("自行分选"));',
         '        action(SA::Wash,cash<l.Units*12?TEXT("自行分选   ·   0 CR"):TEXT("自行分选"));'))
