// On F3 the navigation checkpoint and the cargo receipt are separate durable
// writes. Keep both, with one boundary between them. A queued click contains no
// transaction data and cannot be replayed on a different job or player.
FString WorkAct319,WorkOrder319,WorkPort319,WorkStage319;
uint64 WorkFrame319=0;
double WorkAt319=0;
TWeakObjectPtr<AWayfarerGameRuntime> WorkOwner319;
bool InFlight319=false;

bool StartWork319(const FString& Id){
    if(Id!=TEXT("act:load")&&Id!=TEXT("act:deliver"))return false;
    if(InFlight319||!WorkAct319.IsEmpty())return true;
    if(!BenchAvailable()||Bench!=EBench::Work||ExtraServices||RepairSection)return false;
    auto& G=*Runtime->Game;
    const auto Step319=Id.Mid(4);
    const auto& WorkState319=G.Session.Data();
    // Normal offline dock jobs only; leave lane, recovery and other callers
    // on their existing synchronous paths.
    if(!G.Seated||G.External||!G.RemoteServices()||G.Session.ReadOnly||G.Session.HasPilot()||
       G.ExitSaveFailed||G.Flight.SaveFailed||G.Flight.State.StellarTransfer||
       G.Flight.State.InterstellarTransfer||Has(WorkState319,"lane_pending")||Has(WorkState319,"lane_order")||
       !G.ActionAccessible(Step319,G.Panel)||!G.Session.Allowed(Step319))return false;
    if(!G.CheckpointNavigation()){
        G.Session.RepairEvents.Failed(TEXT("player"),Step319,FString(),TEXT("navigation_checkpoint"));
        G.Message=TEXT("航行保存失败，本次操作未生效。");
        Rebuild();
        return true;
    }
    WorkOwner319=Runtime.Get();
    WorkAct319=Id;
    WorkOrder319=G.Session.ContractId();
    WorkStage319=G.Session.Stage();
    WorkPort319=G.Session.Dock();
    WorkFrame319=GFrameCounter;
    WorkAt319=FPlatformTime::Seconds();
    return true;
}
void FinishWork319(){
    if(WorkAct319.IsEmpty()||WorkFrame319==GFrameCounter)return;
    const FString Request319=MoveTemp(WorkAct319);
    WorkAct319.Reset();
    if(!Runtime.IsValid()||WorkOwner319.Get()!=Runtime.Get()||!Runtime->Game)return;
    auto& G=*Runtime->Game;
    if(!G.Seated||G.External||!G.RemoteServices()||G.Session.ReadOnly||G.Cargo.Busy()||
       WorkOrder319!=G.Session.ContractId()||WorkStage319!=G.Session.Stage()||
       WorkPort319!=G.Session.Dock()||G.Flight.State.Dock!=WorkPort319||
       G.ExitSaveFailed||G.Flight.SaveFailed||!G.Session.Allowed(Request319.Mid(4)))return;
    if(FPlatformTime::Seconds()-WorkAt319>1.){
        G.Message=TEXT("作业未开始，请重试。");
        Rebuild();return;
    }
    TGuardValue<bool> Sending319(InFlight319,true);
    DrillCommand388=Request319;
    // Same action, same access checks and same save error handling. The
    // checkout is still locked and compared if the viewpoint changed.
    WFDock319::OnNextFrame([this,&Request319](){Runtime->Execute(Request319);});
    Rebuild();
    DrillCommand388.Empty();
}
