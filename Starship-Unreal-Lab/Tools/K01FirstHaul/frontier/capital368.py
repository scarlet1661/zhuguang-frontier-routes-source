"""Quote the signed volume of this ship on each fork. No forecast turnover is booked."""
def install(change,read,unit):
    change('ClientHUD.cpp',
        ('int Total=0,Overtime=0;', 'int Total=0,Overtime=0,Delivered=0;'),
        ('Projection p;\n    for(int offset=1;offset<=16;', 'Projection p;const int prior368=b.Shipped;\n    for(int offset=1;offset<=16;'),
        ('p.Valid=true;return p;\n}\n}', 'p.Delivered=b.Shipped-prior368;p.Valid=true;return p;\n}\n}'))
    change('Workbench298.inl',
        ('if(!own366&&route367.Valid){', 'int base368=-1;\n            if(!own366&&route367.Valid){'),
        ('const int gain367=', 'base368=regular367.Delivered;\n                    const int gain367='),
        ('Row298(Right,TEXT("周转金"),GroupCR(b.Float)+TEXT(" CR"));\n                    if(b.Float<Ch::Injection)',
        '''if(base368>=0){
                        const int balance368=b.Float-Ch::Injection;
                        Row298(Right,TEXT("扣后周转金"),GroupCR(balance368)+TEXT(" CR"),balance368?WFBenchColor::Text:WFBenchColor::Amber);
                        if(!b.Stop||b.Mode==Ch::InTransit)
                            Row298(Right,TEXT("16 班预计签收"),FString::Printf(TEXT("%d → %d U"),base368,route367.Delivered),
                                base368>route367.Delivered?WFBenchColor::Amber:WFBenchColor::Text);
                    }else Row298(Right,TEXT("周转金"),GroupCR(b.Float)+TEXT(" CR"));
                    if(b.Float<Ch::Injection)'''))
