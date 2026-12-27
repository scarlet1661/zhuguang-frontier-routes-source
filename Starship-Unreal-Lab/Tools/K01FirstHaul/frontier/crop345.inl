// Port 3 uses actual posted stock. Signed food reserves floor space. A
// signed filter can't power a cycle until the rack has received it.
struct FBenchCrop345 {
    int FreeFood;
    int Produce;
    int PendingFood;
    int PendingParts;
};
static FBenchCrop345 NurseryWindow(const Map& E){
    const auto stock=farm(E), slip=M(M(E,"district"),"transfer");
    const int due=S(slip,"port")==TEXT("meadow")?
        FMath::Max(0,I(slip,"qty")-I(slip,"posted")):0;
    const int reserved=S(slip,"good")==TEXT("food")?due:0;
    const int incoming=S(slip,"good")==TEXT("parts")?due:0;
    const int room=FMath::Max(0,30-I(stock,"food")-reserved);
    const int units=room>=4&&I(stock,"parts")>0?FMath::Min(10,room):0;
    return {room,units,reserved,incoming};
}
// Report this instant. Consumption happens before the next harvest and
// pending freight can arrive meanwhile. Never promise a future yield.
static FString NurseryAdvice(const Map& E){
    const auto window=NurseryWindow(E);
    const auto store=farm(E);
    const bool dry=I(store,"parts")==0;
    if(window.FreeFood<4){
        const int clear=4-window.FreeFood;
        if(dry&&!window.PendingParts)
            return FString::Printf(TEXT("麦穗  ·  运走食品 %d U，再补工程配件 1 U"),clear);
        if(window.PendingFood)
            return FString::Printf(TEXT("麦穗  ·  在途占 %d U，需运走食品 %d U"),window.PendingFood,clear);
        return FString::Printf(TEXT("麦穗  ·  不足一筐，需运走食品 %d U"),clear);
    }
    if(dry){
        if(window.PendingParts)return FString::Printf(TEXT("麦穗  ·  工程配件 %d U 待入库"),window.PendingParts);
        return TEXT("麦穗  ·  缺滤材，需工程配件 1 U");
    }
    if(window.Produce<10)
        return FString::Printf(TEXT("麦穗  ·  能装 %d U，运走食品 %d U 可收足一茬"),window.Produce,10-window.Produce);
    return FString::Printf(TEXT("麦穗  ·  食品 %d U，温室暂无急需"),I(store,"food"));
}
