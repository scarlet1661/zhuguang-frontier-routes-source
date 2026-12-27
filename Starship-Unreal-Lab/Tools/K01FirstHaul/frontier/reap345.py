"""A single view of shelf space drives the greenhouse and its next-haul cue."""
def install(change, read, unit):
    anchor="// Digest the named inter-port service on its own market turn. Automatic aid"
    prior='''        auto unload=M(M(E,"district"),"transfer");
        int arriving=S(unload,"port")==TEXT("meadow")&&S(unload,"good")==TEXT("food")?I(unload,"qty")-I(unload,"posted"):0;
        const int available=FMath::Max(0,30-I(s,"food")-arriving);
        // A greenhouse run consumes a serviced filter, yields up to ten
        // units of food and needs enough clearance for one tote.
        int output=available<4?0:FMath::Min(10,available);
        if(!I(s,"parts"))output=0;'''
    former='''        if(I(R,"food")>=26)return TEXT("收成仓快满了，运走食品才能多收一茬。");
        if(!I(R,"parts"))return FString::Printf(TEXT("收成余 %d U，温室下一茬缺工程配件。"),I(R,"food"));
        if(I(G,"crop")>0)return FString::Printf(TEXT("三号温室本轮收成 %d U，食品在库 %d U。"),I(G,"crop"),I(R,"food"));
        return FString::Printf(TEXT("麦穗站食品在库 %d U。"),I(R,"food"));'''
    change('Economy.cpp',(anchor,unit('crop345.inl')+'\n'+anchor),
        (prior,'        const int output=NurseryWindow(E).Produce;'),
        ('    const auto G=Dispatch::garden(E);\n',''),
        ('    const auto R=Dispatch::farm(E);\n',''),
        (former,'''        if(!Has(E,"dispatch"))return FString::Printf(TEXT("麦穗站食品在库 %d U。"),I(Dispatch::farm(E),"food"));
        return Dispatch::NurseryAdvice(E);'''))
    old='''    if(AtBoard&&HomeDesk==TEXT("meadow")&&Has(E,"dispatch")&&S(M(E,"frontier"),"phase")==TEXT("recovered"))
        Caption=WFEconomy::PortWatch(D,TEXT("greenhouse"),HomeDesk,false);'''
    new='''    if(AtBoard&&HomeDesk==TEXT("meadow")&&Has(E,"dispatch")&&S(M(E,"frontier"),"phase")==TEXT("recovered")){
        Box->AddSlot().AutoHeight().Padding(0,11,0,8)[NurseryLine345()];
        return true;
    }'''
    other='void OtherDocks(TSharedRef<SVerticalBox> body,const Map& E,const FString& Good){'
    helper='''TSharedRef<STextBlock> NurseryLine345(){
        auto words=Dynamic([this](){
            const auto data=Runtime->Game->Session.Data();
            return WFEconomy::PortWatch(data,TEXT("greenhouse"),TEXT("meadow"),false);
        },18);
        words->SetAutoWrapText(true);
        return words;
    }
'''
    loc='''    if(wire)OtherDocks(item,e,id);'''
    place='''    if(wire&&In(id,{"food","parts"})&&Has(e,"dispatch")&&
        Runtime->Game->Session.Dock()==TEXT("meadow")&&S(M(e,"frontier"),"phase")==TEXT("recovered"))
        item->AddSlot().AutoHeight().Padding(7,5,7,2)[NurseryLine345()];'''
    change("Workbench298.inl",(old,new),(other,helper+other),(loc,place+'\n'+loc))
