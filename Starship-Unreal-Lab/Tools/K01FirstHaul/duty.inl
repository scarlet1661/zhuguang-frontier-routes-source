void UWayfarerNearStations::SetDispatch(int Turn,int Active,int Out,int In,double Time){
    if(!FMath::IsFinite(Time) || Active==In || Active==Out || In==Out ||
        FMath::Abs(Active)>1 || FMath::Abs(Out)>1 || FMath::Abs(In)>1)return;
    if(Active!=BayIndex){
        if(auto* R=Groups.Find(TEXT("relay"));R && R->FeederBase>=0 && R->LastBay!=Active)Release(*R);
    }
    BayIndex=Active;Watch=Turn;ShuttleBay=Out;TenderBay=In;
    WharfSeconds=Time;
}
void UWayfarerNearStations::YardMotion(FGroup& G){
    if(G.LastWatch==WharfSeconds || G.FeederBase<0 || G.LastBay!=BayIndex)return;
    WFQuay::FCall b;
    b.Turn=Watch;b.Bay=BayIndex;b.Inbound=TenderBay;b.Outbound=ShuttleBay;
    const auto centre=AWayfarerWorld::Port(TEXT("relay"))-WFBerth::slipOrigin(BayIndex);
    for(int i=0;i<2;i++){
        const auto f=WFQuay::Ferry(b,i,WharfSeconds);
        const auto n=G.FeederBase+3+4*i;
        const auto foot=centre+WFBerth::slipOrigin(f.Bay);
        for(int j=0;j<2;j++)
            if(auto* leaf=G.Insulation[n+j].Get())
                leaf->SetRelativeLocation(foot+FVector(0.,(j?1.:-1.)*WFQuay::LeafStrokeCM*f.Open,0.));
        if(auto* ship=G.Insulation[n+2].Get())
            ship->SetRelativeLocation(foot+FVector(f.D,f.Y,f.Z)*100.);
        if(auto* crane=G.Insulation[n+3].Get())
            crane->SetRelativeLocation(foot+FVector(-3000.+2600.*f.Crane,0.,1560.));
        if(i){G.OpeningB=f.Open;G.TenderOrder=int32(f.State);G.ChainY=f.D;}
        else{G.OpeningA=f.Open;G.ShuttleOrder=int32(f.State);G.RailX=f.D;}
    }
    G.LastWatch=WharfSeconds;
}
