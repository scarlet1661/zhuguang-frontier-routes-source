static FString SlideId372(const ZGStrata::Notes& samples){
    return FString::Printf(TEXT("批次  %03d / %03d"),samples.One.Batch,samples.Two.Batch);
}
static int Left372(const ZGStrata::Notes& samples,const WFData::Map& data){
    return ZGStrata::remaining372(samples,WFEconomy::ProspectTime(data),ZGStrata::micro372(N(data,"district_elapsed")));
}
FString Readout372(bool key,int first,int second)const{
    const auto d=Runtime->Game->Session.Data();
    const auto live=WFEconomy::Logbook(M(d,"economy"));
    if(live.One.Batch!=first||live.Two.Batch!=second||!live.Ready||live.Result)
        return TEXT("重新查看样品");
    const int remaining=Left372(live,d);
    if(remaining)return FString::Printf(TEXT("读片中    %d s"),remaining);
    return key?TEXT("1    取报告"):TEXT("报告可取");
}
void Progress372(TSharedRef<SVerticalBox> area,const ZGStrata::Notes& b,bool key=false){
    area->AddSlot().AutoHeight()[Dynamic([this,key,a=b.One.Batch,c=b.Two.Batch](){
        return Readout372(key,a,c);
    },23)];
}
void LeaveScope372(bool escape){
    auto& game=*Runtime->Game;
    const auto d=game.Session.Data();
    const auto b=WFEconomy::Logbook(M(d,"economy"));
    // Closing the scope is a useful checkpoint. It must never take a report.
    const FString retry=TEXT("保存失败 · E 重试 / Esc 离开");
    if(!(escape&&ReaderIssue==retry)&&game.Panel==TEXT("assay_scope")&&b.Ready&&!game.Session.ReadOnly&&!game.Session.Flush()){
        ReaderIssue=retry;
        Rebuild();
        return;
    }
    ReaderIssue.Empty();
    ReaderRevision=-1;
    Runtime->Execute(TEXT("close"));Rebuild();
}