def install(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    a='// A spare-space offer'
    s=patch(s,a,unit('manifest_link.inl')+'\n'+a)
    a='if(Browsing)ComparePumps(Mid,Offers,Q);'
    s=patch(s,a,'if(Browsing&&!CargoAtMarket(Mid,Q))ComparePumps(Mid,Offers,Q);')
    a='// The quote already owns totals and stock;'
    s=patch(s,a,'if(Trade.Phase==Phase::Receipt&&G.Cargo.Busy())MarketTransfer(Details);\n    '+a)
    a='if(!Promised)Row298(Right,TEXT("收货地"),WFEconomy::PortName(S(Bound,"destination")));'
    s=patch(s,a,'''const int MineralUnits=I(M(M(M(OrderState,"economy"),"hold"),"ore"),"units");
        if(MineralUnits>0)
            Row298(Right,TEXT("自营矿料"),FString::Printf(TEXT("%d U"),MineralUnits));
        '''+a)
    a='PortStory(Right,S(OrderState,"order_key"),true);'
    s=patch(s,a,a+'''
        const int OwnOre=I(M(M(M(OrderState,"economy"),"hold"),"ore"),"units");
        if(OwnOre>0&&G.Session.Dock()==TEXT("haven"))
            Line(Right,FString::Printf(TEXT("自营矿料 %d U 留在船上，按市价另售。"),OwnOre),17);''')
    write(f,s)
