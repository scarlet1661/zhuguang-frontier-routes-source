// The region stands still: what the supply boat brings to this store, and when.
static FString rescue(const State& x,int bin){
    const int units=bin==ZGRegion::MineParts?ZGRescue::Parts:bin==ZGRegion::MineFood?ZGRescue::Food:0;
    if(!units||!ZGRescue::stopped(x))return {};
    const int left=ZGRescue::wait(x.Shift),lot=smaller(units,space(x,bin));
    if(lot<1)return {};
    return left==1?FString::Printf(TEXT("远望站预计下一班送来 %d U"),lot):FString::Printf(TEXT("远望站预计支援 %d U，%d 班后到"),lot,left);
}
