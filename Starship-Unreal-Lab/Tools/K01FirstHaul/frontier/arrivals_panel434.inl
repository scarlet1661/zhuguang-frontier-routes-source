// Arrival detail is opened explicitly. Keep the existing cash and inventory views
// separate: a payment, an expected load and an accepted pallet are not equivalent.
ZGHistory363::Archive Log434;
TArray<int> Older434;
bool Mine434=true;
void Filter434(bool joint,bool own){
    Mine434=own;
    Older434.Reset();
    Folio=joint?TEXT("joint434"):TEXT("book434");
    Rebuild();
}
void IntakeLink434(TSharedRef<SVerticalBox> box,bool joint){
    box->AddSlot().AutoHeight().Padding(0,8,0,0)[BenchButton(
        joint?TEXT("joint:receipts"):TEXT("ledger:receipts"),TEXT("入库回单"),
        [this,joint](){Filter434(joint,!joint);},true,false,false,false,EBenchControl::Tab,18)];
}
void IntakeView434(TSharedRef<SVerticalBox> mid,TSharedRef<SVerticalBox> side,bool joint,const Map& data){
    const FString port=joint?S(data,"port"):Runtime->Game->Session.Dock();
    const int upper=Older434.IsEmpty()?0:Older434.Last();
    const bool allowLocal=!port.IsEmpty();
    const bool own=Mine434||!allowLocal;
    Topic(mid,joint?TEXT("联营货栈  /  入库回单"):TEXT("航行账本  /  入库回单"),25);
    auto tabs=SNew(SHorizontalBox);
    mid->AddSlot().AutoHeight().Padding(0,0,0,5)[tabs];
    tabs->AddSlot().FillWidth(1).Padding(0,0,7,0)[BenchButton(TEXT("intake:mine"),
        joint?TEXT("我交给本港的货"):TEXT("我的交货"),[this,joint](){Filter434(joint,true);},true,own,false,false,EBenchControl::Tab,18)];
    tabs->AddSlot().FillWidth(1)[BenchButton(TEXT("intake:local"),TEXT("本港全部"),
        [this,joint](){Filter434(joint,false);},allowLocal,!own,false,false,EBenchControl::Tab,18)];
    side->AddSlot().AutoHeight()[BenchButton(TEXT("intake:return"),joint?TEXT("返回货栈"):TEXT("返回账本"),
        [this,joint](){FoldDesk();Older434.Reset();if(joint)WFLane::Intake434(-1,false);Rebuild();})];
    const auto count=[](int n){return FString::FromInt(n)+TEXT(" U");};
    const auto cargo=[](const FString& code)->FString{
        if(code==TEXT("watch"))return TEXT("观测补给");
        if(code==TEXT("parts"))return TEXT("备件");
        if(code==TEXT("outfit"))return TEXT("补给");
        if(code==TEXT("works"))return TEXT("工业物资");
        if(code==TEXT("chilled"))return TEXT("冷藏货");
        if(code==TEXT("optical"))return TEXT("精密件");
        if(code==TEXT("harvest"))return TEXT("收成");
        return WFEconomy::GoodName(code);
    };
    int shown=0,earlier=0;
    auto line=[&](const FString& who,const FString& label,const FString& ticket,int shift,
                  int n,int total,int from,int to,int split,bool filled,bool personal){
        const auto hue=personal?WFBenchColor::Good:WFBenchColor::Text;
        Ruling(mid,6.f);
        Row298(mid,who+TEXT("   ")+label,TEXT("+")+count(n),hue);
        FString detail=shift<0?TEXT("旧回单 · 无库位记录"):FString::Printf(TEXT("库存 %d → %d U"),from,to);
        if(split>0)detail+=(joint?FString::Printf(TEXT(" · 工坊 %d U"),split):FString::Printf(TEXT(" · 直交 %d U"),split));
        else if(filled)detail+=TEXT(" · 补齐用料");
        FString lot=ticket;
        if(total>n)lot+=FString::Printf(TEXT("  共 %d U"),total);
        Row298(mid,lot,detail,filled?WFBenchColor::Good:WFBenchColor::Secondary);
        if(!shown++){
            Ruling(side,12.f);
            Kicker(side,TEXT("本页最近一笔"));
            Topic(side,label,24);
            Row298(side,TEXT("交接号"),ticket);
            if(shift>=0)Row298(side,TEXT("入库班次"),FString::FromInt(shift));
            Row298(side,TEXT("本票已收"),count(total),hue);
            if(split>0)Row298(side,TEXT("本次上架"),count(to-from));
            if(filled)Kicker(side,TEXT("此笔补齐一班用量"),WFBenchColor::Good);
        }
    };
    if(joint){
        WFLane::Intake434(upper,own);
        const auto result=M(data,"arrivals");
        if(!Has(result,"entries")||I(result,"before")!=upper||B(result,"mine")!=own){
            Kicker(mid,TEXT("核对回单中"));return;
        }
        for(const auto& v:A(result,"entries")){
            const auto r=v->AsObject();
            const bool mine=B(r,"mine");
            FString who=mine?TEXT("本船"):TEXT("同行");
            if(S(r,"kind")==TEXT("sale"))who+=TEXT(" · 现货");
            line(who,cargo(S(r,"good")),FString::Printf(TEXT("R%d"),I(r,"ticket")),
                 B(r,"legacy")?-1:I(r,"shift"),I(r,"qty"),I(r,"total"),I(r,"before"),I(r,"after"),
                 I(r,"workshop"),B(r,"filled"),mine);
        }
        earlier=I(result,"earlier");
    }else{
        Log434.Intake.Open=true;
        if(!WFEconomy::Statement363(data,Log434)){
            Kicker(mid,TEXT("回单未能核实"),WFBenchColor::Amber);return;
        }
        const auto& log=Log434.Intake;
        int cursor=upper?FMath::Min(log.List.Num(),upper-1):log.List.Num();
        while(cursor>0){
            const auto& v=log.List[--cursor];
            const bool mine=v.Who==ZGIntake434::Pilot;
            if(own?!mine:v.Site!=port)continue;
            if(shown==3){earlier=cursor+2;break;}
            const auto& r=v.Receipt;
            const auto who=mine?TEXT("本船"):v.Who==ZGIntake434::Company?TEXT("企业"):TEXT("班船");
            auto label=cargo(v.Item);
            if(own)label=WFEconomy::PortName(v.Site)+TEXT("  ")+label;
            line(who,label,v.Ticket,v.Turn,r.Received,log.Totals.FindRef(v.Ticket),
                 r.Before,r.After,r.Received-(r.After-r.Before),r.Filled,mine);
        }
    }
    if(!shown)Kicker(mid,TEXT("暂无入库回单"));
    if(earlier||upper){
        auto pages=SNew(SHorizontalBox);
        mid->AddSlot().AutoHeight().Padding(0,9,0,0)[pages];
        pages->AddSlot().FillWidth(1).Padding(0,0,6,0)[BenchButton(TEXT("intake:new"),TEXT("较新"),
            [this](){if(Older434.Num())Older434.Pop();Rebuild();},upper>0)];
        pages->AddSlot().FillWidth(1)[BenchButton(TEXT("intake:old"),TEXT("更早"),
            [this,earlier](){if(earlier)Older434.Add(earlier);Rebuild();},earlier>0)];
    }
}
