// The command can begin in input dispatch or inside Slate's widget tick.
// Let one complete frame draw between the checkpoint and the receipt.
// Pending work is ephemeral: no replay after leaving the seat or changing orders.
FString WorkAct320,WorkQuote320,WorkFlight320;
uint64 WorkFrame320=0;
double WorkAt320=0;
TWeakObjectPtr<AWayfarerGameRuntime> WorkOwner320;
bool InFlight320=false;

bool StartWork320(const FString& Id){
    if(Id!=TEXT("act:load")&&Id!=TEXT("act:deliver"))return false;
    if(InFlight320||!WorkAct320.IsEmpty())return true;
    if(!BenchAvailable()||Bench!=EBench::Work||ExtraServices||RepairSection||Runtime->PursuitPractice.IsSet())return false;
    auto& G=*Runtime->Game;
    const auto Step320=Id.Mid(4);
    const auto& WorkState320=G.Session.Data();
    // Normal offline dock jobs only; leave lane, recovery and other callers
    // on their existing synchronous paths.
    if(!G.Seated||G.External||!G.RemoteServices()||G.Session.ReadOnly||G.Session.HasPilot()||
       G.ExitSaveFailed||G.Flight.SaveFailed||G.Flight.State.StellarTransfer||
       G.Flight.State.InterstellarTransfer||Has(WorkState320,"lane_pending")||Has(WorkState320,"lane_order")||
       !G.ActionAccessible(Step320,G.Panel)||!G.Session.Allowed(Step320))return false;
    if(!G.CheckpointNavigation()){
        G.Session.RepairEvents.Failed(TEXT("player"),Step320,FString(),TEXT("navigation_checkpoint"));
        G.Message=TEXT("航行保存失败，本次操作未生效。");
        Rebuild();
        return true;
    }
    WorkOwner320=Runtime.Get();
    WorkAct320=Id;
    WorkQuote320=G.Session.QuoteContext();
    WorkFlight320=WFData::Json(FWayfarerSession::FlightData(G.Flight.State));
    WorkFrame320=GFrameCounter;
    WorkAt320=FPlatformTime::Seconds();
    return true;
}
void FinishWork320(){
    if(WorkAct320.IsEmpty()||GFrameCounter-WorkFrame320<2)return;
    const FString Request320=MoveTemp(WorkAct320);
    WorkAct320.Reset();
    const FString Basis320=MoveTemp(WorkQuote320);
    const FString Flight320=MoveTemp(WorkFlight320);
    if(!Runtime.IsValid()||WorkOwner320.Get()!=Runtime.Get()||!Runtime->Game)return;
    auto& G=*Runtime->Game;
    const FString Step320=Request320.Mid(4);
    if(!G.Seated||G.External||G.Cargo.Busy()||Runtime->PursuitPractice.IsSet())return;
    // QuoteContext excludes only quay_time and district_elapsed. Re-check the
    // actual state and ship, and use the current clocks for the real commit.
    if(!G.RemoteServices()||G.Session.ReadOnly||G.ExitSaveFailed||G.Flight.SaveFailed||
       !G.ActionAccessible(Step320,G.Panel)||!G.Session.Allowed(Step320)||
       !Basis320.Equals(G.Session.QuoteContext(),ESearchCase::CaseSensitive)||
       !Flight320.Equals(WFData::Json(FWayfarerSession::FlightData(G.Flight.State)),ESearchCase::CaseSensitive)||
       FPlatformTime::Seconds()-WorkAt320>1.){
        G.Message=TEXT("作业未开始，请重试。");
        Rebuild();return;
    }
    TGuardValue<bool> Sending320(InFlight320,true);
    DrillCommand388=Request320;
    WFDock320::AfterCheckpoint(G,Step320);
    Runtime->RefreshInput();
    Rebuild();
    DrillCommand388.Empty();
}
