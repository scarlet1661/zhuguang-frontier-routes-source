// What the supply boat brings at the end of this shift, empty as a rule. The lot comes off Farwatch's own shelf and
// goes into the mine's working stores. No pilot can buy from those, so it cannot be carried off again.
static Map lot(const Map& E){
    const int turn=I(M(E,"district"),"shift");
    if(turn<=0||turn%ZGRescue::Every!=0)return Make();
    const auto x=snapshot(E);
    if(!ZGRescue::due(x))return Make();
    const auto shelf=M(M(E,"stocks"),"relay");
    const int parts=FMath::Min3(ZGRescue::Parts,I(shelf,"parts"),ZGRegion::space(x,ZGRegion::MineParts));
    const int food=FMath::Min3(ZGRescue::Food,I(shelf,"food"),ZGRegion::space(x,ZGRegion::MineFood));
    return parts+food>0?Make({{"rules",1},{"from","relay"},{"to","mine_surface"},{"parts",parts},{"food",food}}):Make();
}
static bool land(const Map& E,const Map& cargo){
    if(!cargo->Values.Num()||!Equal(V(cargo).Data,V(lot(E)).Data))return false;
    auto shelf=M(M(E,"stocks"),"relay"),store=M(E,"mining"),book=M(E,"district");
    const int parts=I(cargo,"parts"),food=I(cargo,"food");
    Set(shelf,"parts",I(shelf,"parts")-parts);Set(store,"supplies",I(store,"supplies")+parts);
    Set(shelf,"food",I(shelf,"food")-food);Set(store,"food",I(store,"food")+food);
    if(!Has(book,"rescue"))Set(book,"rescue",Make({{"lots",0},{"parts",0},{"food",0},{"last",0}}));
    auto log=M(book,"rescue");
    Dispatch::charge(log,"lots",1);Dispatch::charge(log,"parts",parts);Dispatch::charge(log,"food",food);
    Set(log,"last",I(book,"shift"));
    Set(book,"rules",2);         // a reader that does not know the lot takes the save for a newer one
    return true;
}
