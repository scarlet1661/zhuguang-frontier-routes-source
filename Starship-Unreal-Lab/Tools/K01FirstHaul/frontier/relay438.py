"""T0042. Read the physical observatory bins after unloading. The account remains authoritative."""
def install(change, read, unit):
    anchor='bool PortStory(TSharedRef<SVerticalBox> Box,const FString& Selected,bool AtLift=false,const FString& NewPlace=FString()){'
    header='        const auto OrderState=G.Session.Data();\n        const auto LastReceipt=M(OrderState,"receipt");'
    detail='        PortStory(Right,S(OrderState,"order_key"),true);'
    change('Workbench298.inl',
           (anchor,unit('relay438.inl')+anchor),
           (header,header+'''
        const bool receiver438=LiveDesk&&!SplitBill&&LiveRack438().Valid;
        if(receiver438)WatchRack438(Mid);'''),
           (detail,'        if(!receiver438)PortStory(Right,S(OrderState,"order_key"),true);'))
