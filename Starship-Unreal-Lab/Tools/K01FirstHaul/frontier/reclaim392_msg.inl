// The receipt is personal. Do not publish a remote station's live inventory.
namespace ZGReclaim392 {
inline FString paper(const Paper& item){
    return FString::Printf(TEXT("%03d / %03d"),item.Left,item.Right);
}
inline FString delay(int why){
    FString out;
    if(why&Parts)out=TEXT("缺备件");
    if(why&Meals)out+=out.IsEmpty()?TEXT("缺食品"):TEXT("、缺食品");
    if(why&Warehouse)out+=out.IsEmpty()?TEXT("矿仓余位不足"):TEXT("、仓位不足");
    return out;
}
inline FString last(const Run& r){
    if(r.Through==r.Opened)return TEXT("等首班开工");
    if(r.Skipped==r.Through)return FString::Printf(TEXT("第 %d 班 · %s"),r.Through,*delay(r.Why));
    return FString::Printf(TEXT("第 %d 班 · 入矿仓 +1 U"),r.Through);
}
inline FString notice(const ZGHistory363::Archive& log392,const ZGStrata::Notes& notes392){
    const auto& r=log392.Recovery392;
    if(!r.Paid||!r.matches(notes392,log392.Papers392.Num()))return {};
    const auto id392=paper(log392.Papers392[r.Paid-1]);
    const auto result392=notes392.Support?FString::Printf(TEXT("余 %d 次"),notes392.Support):FString(TEXT("已收齐 4 U"));
    return FString::Printf(TEXT("石脊回收  %s    %s    %s"),*id392,*last(r),*result392);
}
}
