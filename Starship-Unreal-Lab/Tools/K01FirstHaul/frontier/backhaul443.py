"""Keep all five orders on screen at 720p. Preview unused space in the offer column."""

def install(change,read):
    name='Workbench298.inl'
    s=read('Wayfarer'+name)
    start=s.index('    auto line=SNew(SHorizontalBox);',s.index('void ReturnCoLoad('))
    label=s.index('    line->AddSlot().AutoWidth().VAlign(VAlign_Center)[BenchButton(action,',start)
    old=s.index('        if(!ReturnOrder.IsEmpty()&&Trade.Buying&&((Good==TEXT("ore")')
    end=s.index('\n        }',old)+len('\n        }')
    assert 'Remembered' in s[old:end] and 'Left<0' in s[old:end]
    column='''    Ruling(Box,12.f);
    auto line=SNew(SHorizontalBox);
    line->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(what,22,WFBenchColor::Text)];
'''
    amounts='''    Box->AddSlot().AutoHeight().Padding(0,5,0,1)[line];
    Row298(Box,TEXT("预估差价"),amount,option.Low<0?WFBenchColor::Amber:WFBenchColor::Good,true);
    if(option.Span)Box->AddSlot().AutoHeight()[WatchLabel(TEXT("启明港 · ")+Heard115(option.Span),17,WFBenchColor::Secondary)];'''
    space='''                const auto Spare443=FString::Printf(TEXT("%d U"),UI.Free-Trade.Quantity);
                const bool ForOrder443=!ReturnOrder.IsEmpty()&&Trade.Buying&&
                    ((Good==TEXT("ore")&&In(G.Session.Dock(),{"relay","mine_surface"}))||
                     (Good==TEXT("food")&&G.Session.Dock()==TEXT("agri_surface")));
                const auto Remembered443=ForOrder443?G.Session.OrderOffer(ReturnOrder):Map();
                if(Remembered443&&B(Remembered443,"acceptable")&&
                    S(Remembered443,"destination")==TEXT("haven")&&WFEconomy::Destination(D)==TEXT("haven")){
                    const auto Left=I(Remembered443,"freeAfter")-Trade.Quantity;
                    const auto Title=FString::Printf(TEXT("余舱 %s · 再接%s"),*Spare443,*S(Remembered443,"name"));
                    Row298(Details,Title,Left>=0?FString::Printf(TEXT("余 %d U"),Left):FString::Printf(TEXT("缺 %d U"),-Left),
                           Left<0?WFBenchColor::Loss:WFBenchColor::Text);
                }else Row298(Details,TEXT("余舱"),Spare443);'''
    anchor='    if(Browsing && !AwayOrders && G.Session.Dock()==TEXT("meadow") && Preview!=TEXT("meadow_return") && Preview!=TEXT("greenhouse"))'
    change(name,
        (s[start:label],column),
        ('    Box->AddSlot().AutoHeight().Padding(0,6,0,0)[line];',amounts),
        ('    if(Browsing)ReturnCoLoad(Mid,Q);\n',''),
        (anchor,'    if(LocalSheet)ReturnCoLoad(Detail,Q);\n'+anchor),
        (s[old:end],''),
        ('                Row298(Details,TEXT("余舱"),FString::Printf(TEXT("%d U"),UI.Free-Trade.Quantity));',space))
