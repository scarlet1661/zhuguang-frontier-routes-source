// The operating account at the mill owns the share. A quote reserves neither
// shelf space nor a future bid. All numbers come from the private port view.
int32 Paper394=0;
void Offer394(TSharedRef<SVerticalBox> side,const Map& plan,int32 amount,const FString& goods){
    const auto mint=WFBenchColor::Good,amber=WFBenchColor::Amber,dim=WFBenchColor::Secondary;
    const int keep=I(plan,"keep"),sold=I(plan,"sell");
    if(!plan||keep<0||sold<0||keep+sold!=amount){
        LeadAmount(side,TEXT("预计分得 · ")+goods,FString::FromInt(amount),TEXT("U"),WFBenchColor::Text,39);
        Kicker(side,TEXT("仓位不足时，余货按出货时的收购价卖出"),amber);
        return;
    }
    const bool own=I(plan,"room")!=I(plan,"free");
    Topic(side,goods+TEXT("   ")+Units60(amount),30);
    Row298(side,own?TEXT("上料后空位"):TEXT("目的港空位"),Units60(I(plan,"room")),dim);
    auto amounts=SNew(SHorizontalBox);
    amounts->AddSlot().FillWidth(1)[WatchLabel(TEXT("预计自留   ")+Units60(keep),21,mint)];
    amounts->AddSlot().AutoWidth()[WatchLabel(TEXT("可能代售   ")+Units60(sold),21,sold?amber:dim)];
    side->AddSlot().AutoHeight().Padding(0,5,0,8)[amounts];
    auto bar=SNew(SHorizontalBox);
    if(keep)bar->AddSlot().FillWidth(float(keep)).Padding(0,0,sold?3:0,0)[GaugeRail(0,6,mint)];
    if(sold)bar->AddSlot().FillWidth(float(sold))[GaugeRail(0,6,amber)];
    side->AddSlot().AutoHeight().Padding(0,0,0,9)[bar];
    Kicker(side,TEXT("满仓后按出货时的港口收购价代售"),dim);
}
void Papers394(TSharedRef<SVerticalBox> sheet,TSharedRef<SVerticalBox> side,const Map& board){
    const auto ink=WFBenchColor::Text,mint=WFBenchColor::Good,dim=WFBenchColor::Secondary,amber=WFBenchColor::Amber;
    const auto papers=A(M(board,"relief"),"statements");
    if(!papers.Num()){
        Paper394=0;
        Topic(sheet,TEXT("暂无分货单"));
        Kicker(sheet,TEXT("补班出货后，在这里核对自留和代售。"));
        BenchAction(TEXT("paper:mill"),TEXT("查看共建"),[this](){QuaySheet=5;Rebuild();},true,true);
        return;
    }
    int32 pick=0;
    for(int32 j=0;j<papers.Num();++j)if(I(papers[j]->AsObject(),"lot")==Paper394){pick=j;break;}
    const auto bill=papers[pick]->AsObject();
    const int32 lot=I(bill,"lot"),earned=I(bill,"earned"),kept=I(bill,"kept"),sold=I(bill,"sold");
    const FString site=S(bill,"port"),name=WFEconomy::PortName(site),product=Item60(site==TEXT("haven")?TEXT("parts"):TEXT("ore"));
    const auto lines=A(bill,"lines");
    const auto plan=M(bill,"estimate"),legacy=M(bill,"legacy");
    auto paging=SNew(SHorizontalBox);
    paging->AddSlot().FillWidth(1.f).VAlign(VAlign_Center)[WatchLabel(
        FString::Printf(TEXT("%s   /   分货单 %04d"),*name,lot),26,ink)];
    if(papers.Num()>1){
        paging->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,14,0)[
            WatchLabel(FString::Printf(TEXT("最近   %d / %d"),pick+1,papers.Num()),17,dim)];
        for(int d:{1,-1}){
            const int j=pick+d,next=papers.IsValidIndex(j)?I(papers[j]->AsObject(),"lot"):0;
            paging->AddSlot().AutoWidth().Padding(5,0,0,0)[BenchButton(
                d>0?TEXT("paper:older"):TEXT("paper:newer"),d>0?TEXT("上一单"):TEXT("下一单"),
                [this,next](){Paper394=next;Rebuild();},next>0)];
        }
    }
    sheet->AddSlot().AutoHeight().Padding(0,3,0,14)[paging];
    Kicker(sheet,FString::Printf(TEXT("%s  ·  %s   %d U    /    %s"),S(bill,"kind")==TEXT("stock")?TEXT("自有原料"):TEXT("运单送料"),
        site==TEXT("haven")?TEXT("矿料"):TEXT("备件"),I(bill,"used"),S(bill,"phase")==TEXT("done")?TEXT("已结清"):TEXT("分批出货")));
    Topic(sheet,TEXT("分得")+product+TEXT("   ")+Units60(earned),33);
    auto split=SNew(SHorizontalBox);
    for(int i=0;i<earned;++i)
        split->AddSlot().FillWidth(1.f).Padding(0,0,4,0)[GaugeRail(0,13,i<kept?mint:amber)];
    sheet->AddSlot().AutoHeight().Padding(0,14,0,9)[split];
    auto key=SNew(SHorizontalBox);
    key->AddSlot().FillWidth(1.f)[WatchLabel(TEXT("自留   ")+Units60(kept),23,mint)];
    key->AddSlot().AutoWidth()[WatchLabel(TEXT("代售   ")+Units60(sold),23,sold?amber:dim)];
    sheet->AddSlot().AutoHeight().Padding(0,0,0,9)[key];
    Ruling(sheet,9);
    if(lines.Num())Kicker(sheet,TEXT("分配明细"));
    for(const auto& ref:lines){
        const auto entry=ref->AsObject();
        const int n=I(entry,"sold"),own=I(entry,"kept");
        auto line=SNew(SHorizontalBox);
        line->AddSlot().AutoWidth().Padding(0,0,23,0)[WatchLabel(FString::Printf(TEXT("#%04d"),I(entry,"number")),19,dim,true)];
        line->AddSlot().FillWidth(1.f)[WatchLabel(own?TEXT("自留  ")+Units60(own):FString(TEXT("满仓")),19,own?mint:dim)];
        if(n){
            line->AddSlot().AutoWidth().Padding(0,0,22,0)[WatchLabel(
                FString::Printf(TEXT("代售  %d U  ×  %d CR/U"),n,I(entry,"bid")),19,ink)];
            line->AddSlot().AutoWidth()[WatchLabel(GroupCR(I(entry,"paid"),true)+TEXT(" CR"),20,amber,true)];
        }
        sheet->AddSlot().AutoHeight().Padding(0,5)[line];
    }
    if(legacy){
        Kicker(sheet,TEXT("旧账仅留合计，无逐笔单价"));
        Row298(sheet,TEXT("旧账代售  ")+Units60(I(legacy,"sold")),CR298(I(legacy,"paid")),dim);
    }
    LeadAmount(side,TEXT("代售入账"),GroupCR(I(bill,"paid"),sold>0),TEXT("CR"),sold?mint:ink,43);
    Kicker(side,name+TEXT("货栈"));
    if(sold)Kicker(side,TEXT("出货时仓位不足，余货已由港口收购"),amber);
    if(plan){
        Ruling(side,12);
        Topic(side,TEXT("投入时预计"),23,dim);
        Row298(side,TEXT("自留"),Units60(I(plan,"keep")));
        Row298(side,TEXT("代售"),Units60(I(plan,"sell")));
        if(S(bill,"phase")!=TEXT("done"))Kicker(side,TEXT("预计数含未出货部分"),dim);
    }
    BenchAction(TEXT("paper:mill"),TEXT("返回共建"),[this,site](){Site60=site;QuaySheet=5;Rebuild();},true,true);
}
