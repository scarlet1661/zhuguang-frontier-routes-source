static FString ReadBox371(int why,int n){
    switch(why){
    case ZGStrata::Ok:return n?TEXT("可作对照"):TEXT("可留主样");
    case ZGStrata::Different:return TEXT("与主样同岩");
    case ZGStrata::NewFace:return TEXT("此层已交样");
    case ZGStrata::Full:return TEXT("样品匣已满");
    case ZGStrata::Material:return TEXT("缺有效岩芯");
    case FCollect371::Used:return TEXT("本层已取芯");
    case FCollect371::Shared:return TEXT("联机不可留样");
    case FCollect371::ReadOnly:return TEXT("只读");
    case FCollect371::WaitForCart:return TEXT("等搬运车归位");
    case FCollect371::Service:return TEXT("先收回矿料");
    default:return TEXT("暂不可留样");
    }
}
int BoxRule371(const ZGStrata::Notes& notes,const ZGStrata::Core& core,int at,bool spent){
    auto& g=*Runtime->Game;
    if(g.Session.ReadOnly)return FCollect371::ReadOnly;
    if(WFLane::SharedFreightEnabled())return FCollect371::Shared;
    const auto data=g.Session.Data();
    const auto e=M(data,"economy");
    const auto lot=WFEconomy::ProspectLot(e);
    if(!g.Session.FreeFlight()||g.Session.Dock()!=TEXT("belt_mine")||
       g.Cargo.UsesCustomRig()||!Has(e,"district")||Has(data,"lane_pending")||Has(data,"lane_order")||
       !In(S(data,"stage"),{"available","settled"})||B(M(data,"voyage"),"legacy")||
       I(M(e,"district"),"shift")!=ZGAssay::turn(at)||
       at<lot.Clock||at<I(M(e,"survey_tray"),"changed"))return ZGStrata::Busy;
    const int why=FCollect371::Test(notes,core,at,I(data,"credits"),spent);
    if(why!=ZGStrata::Ok)return why;
    if(g.Cargo.Busy())return FCollect371::WaitForCart;
    if(lot.Phase==ZGAssay::Smelter)return FCollect371::Service;
    return ZGStrata::Ok;
}
FString BeltPreview371(int selected,int line){
    auto& game=*Runtime->Game;
    const auto data=game.Session.Data(),econ=M(data,"economy");
    const auto book=WFEconomy::Logbook(econ);
    const auto lot=WFEconomy::ProspectLot(econ);
    const int n=ZGStrata::count(book),now=WFEconomy::ProspectTime(data);
    if(n==2)return ReadBox371(ZGStrata::Full,n);
    if(lot.Phase!=ZGAssay::Idle&&lot.Phase!=ZGAssay::Smelter&&
        !(lot.Phase==ZGAssay::Sample&&lot.Line))return {};
    int rock=selected;
    for(int j=0;j<4&&rock<0;++j)if(WFEconomy::CoreCard(econ,j).waiting())rock=j;
    rock=FMath::Clamp(rock,0,3);
    const auto card=WFEconomy::CoreCard(econ,rock);
    const auto pick=FCollect371::Candidate(lot,card,rock,line,now,I(M(econ,"survey_tray"),"issued"));
    const bool spent=lot.Last[rock]>=ZGAssay::lease(now)&&!card.waiting();
    const int why=BoxRule371(book,pick,now,spent);
    return FString(UTF8_TO_TCHAR(ZGAssay::Sites[rock].Id))+TEXT("   ·   ")+ReadBox371(why,n);
}