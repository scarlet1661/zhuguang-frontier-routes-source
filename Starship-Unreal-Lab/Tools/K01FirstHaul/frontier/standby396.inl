// The active bill wins over an aggregate from an earlier contribution.
FString Held396(const Map& relief){
    return Has(relief,"holdTurns")?FString::Printf(TEXT("留位至签单后第 %d 班末"),I(relief,"holdTurns")):FString(TEXT("留位剩余"));
}
bool Freight396(TSharedRef<SVerticalBox> side,const Map& relief,const FString& site=FString()){
    const auto f=M(relief,"freight");
    const auto& session=Runtime->Game->Session;
    if(!Has(f,"job")||S(f,"job")!=session.ContractId()||S(session.Data(),"lane_order")!=S(f,"job")||
       (!site.IsEmpty()&&site!=S(f,"port"))||!In(S(f,"phase"),{"late","released","missed"}))return false;
    const auto phase=S(f,"phase");
    const auto dest=WFEconomy::PortName(S(f,"port"));
    const int32 room=I(f,"possible");
    const bool late=phase==TEXT("late");
    Row298(side,late?TEXT("留位已过"):phase==TEXT("released")?TEXT("补班已让出"):TEXT("缺口已补齐"),
        TEXT("运费照旧"),WFBenchColor::Amber);
    Kicker(side,dest+TEXT("照常收货"),WFBenchColor::Text);
    if(late){
        if(room>0)Kicker(side,TEXT("最多补 ")+Units60(room)+TEXT("，入库时再核"),WFBenchColor::Secondary);
        else Kicker(side,TEXT("目前没有空位"),WFBenchColor::Secondary);
    }
    return true;
}
