static bool FreshQuay();
int32 Entry281(FVector3f,FString&);
static bool Pass300(int32 Flow,double Now){
    if(!Owner.IsValid()||!Owner->Game)return false;
    const auto& G=*Owner->Game;
    const auto& F=G.Flight;
    if(Flow==1){
        if(!F.State.Dock.IsEmpty()||F.State.SceneContext!=TEXT("haven")||F.State.StellarTransfer||
           F.Destination!=TEXT("haven")||!(F.Cruise||F.Docking))return false;
        FString Label;
        return Entry281(F.State.Position-FWayfarerFlight::Port(TEXT("haven")),Label)==2;
    }
    if(Flow!=2)return false;
    if(F.State.Dock==TEXT("haven")){
        const auto& E=Link->Exit;
        return E.Id!=0&&E.Grant.Len()==16&&E.ValidTo>=Now&&E.Serial==I(G.Session.Data(),"serial")
            &&E.Destination==F.Destination;
    }
    // Never infer leave permission from another pilot using our home gate.
    return Link->Clearing300&&F.OriginPort==TEXT("haven")&&F.State.SceneContext==TEXT("haven")&&!F.State.StellarTransfer;
}
void AnimatePiers297(AWayfarerWorld& Station,float Seconds){
    if(!Link||!Link->Piers297||!Owner.IsValid()){
        WFStowPiers67(Station);
        return;
    }
    const double Now=FPlatformTime::Seconds();
    const bool Live=FreshQuay()&&Now>=Link->FlowAt297&&Now-Link->FlowAt297<=1.6;
    const int32 Home=Link->Home297;
    for(int32 i=0;i<2;++i){
        const int32 Door=i+(i>=Home?1:0);
        const int32 Flow=Link->Flow297[Door];
        const bool Called=!Link->Stopped&&Flow!=0&&Now-Link->FlowAt297<=2.;
        float& Travel=Link->Slide297[i];
        const float Target=Called?1.f:0.f;
        if(Travel<0.f)Travel=Target;
        else Travel=FMath::FInterpConstantTo(Travel,Target,FMath::Clamp(Seconds,0.f,.1f),Called?.85f:.55f);
        WFPresentSisterAt66(Station,TEXT("haven"),i+1,Travel,Called);
        if(Live)WFPresentPier67(Station,Door+1,Flow,false,false,Travel,true,Seconds);
    }
    if(!Live){WFDarkenPiers67(Station);return;}
    const int32 Flow=Link->Flow297[Home];
    WFPresentPier67(Station,Home+1,Flow,true,Pass300(Flow,Now),Station.FrontGate(TEXT("haven")),true,Seconds);
}
