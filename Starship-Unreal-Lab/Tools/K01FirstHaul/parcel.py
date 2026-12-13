"""Present a real, optional quote with the return freight. The player's
agreement and all charges still go through the existing market and ledger."""
def install(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    a='void ComparePumps('
    s=patch(s,a,unit('parcel.inl')+'\n'+a)
    a='if(Browsing)ComparePumps(Mid,Offers,Q);'
    s=patch(s,a,a+'\n    if(Browsing)ReturnCoLoad(Mid,Q);')
    a='if(Selected==TEXT("relief")&&!AtLift){'
    s=patch(s,a,'''if(Selected==TEXT("relief")&&AtLift&&G.Session.Dock()==TEXT("relay"))
        Caption=TEXT("收货方   中继阵列值班组");
    if(Selected==TEXT("bulk")&&!AtLift)
        Caption=TEXT("结构件、维修组件、管路组件、线缆盘和工程耗材。");
    '''+a)
    a='if(Good==TEXT("medicine"))Line(Details,TEXT("冷藏运输 · 2–8 °C"),16);'
    s=patch(s,a,a+'''
        if(!ReturnOrder.IsEmpty()&&Good==TEXT("ore")&&G.Session.Dock()==TEXT("relay")){
            const auto Remembered=G.Session.OrderOffer(ReturnOrder);
            if(B(Remembered,"acceptable")){
                const auto Left=I(Remembered,"freeAfter")-Trade.Quantity;
                Line(Details,Left>=0?FString::Printf(TEXT("再接「%s」后还剩 %d U。"),*S(Remembered,"name"),Left):
                     FString::Printf(TEXT("再接「%s」会少 %d U 舱位。"),*S(Remembered,"name"),-Left),17);
            }
        }''')
    write(f,s)
