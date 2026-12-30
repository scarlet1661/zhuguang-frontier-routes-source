// Isolation twin only. Read actual actor origins after camera, cutoffs and pooling.
// No identity, payload or controls. This measurement does not reposition the ship.
    if(Link&&Owner.IsValid()&&Owner->Game){
        const auto& Game427=*Owner->Game;
        const auto Scene427=WFFlightSpace::Read(Game427);
        const auto* Port427=WFStellar::Find(Scene427.FrameId);
        int32 Actors427=0;
        for(const auto& Unit427:Link->Peers){
            const auto& Peer427=Unit427.Value;
            if(!Port427||!Peer427.Actor.IsValid()||Peer427.Actor->IsHidden())continue;
            ++Actors427;
            const FVector World427=Peer427.Actor->GetActorLocation();
            const FVector Aim427=Game427.NavigationRotation().RotateVector(World427*.01);
            const FVector Span427=ToSystem(Port427->Frame,Aim427);
            Set(R,"difference427",Array({Span427.X,Span427.Y,Span427.Z}));
            Set(R,"mix427",Peer427.Passing426.Blend);
            Set(R,"time427",FPlatformTime::Seconds());
            if(auto* PC427=Owner->GetWorld()->GetFirstPlayerController()){
                FVector2D Point427;
                if(PC427->ProjectWorldLocationToScreen(World427,Point427))
                    Set(R,"projection427",Array({Point427.X,Point427.Y}));
            }
        }
        Set(R,"bodies427",Actors427);
    }
