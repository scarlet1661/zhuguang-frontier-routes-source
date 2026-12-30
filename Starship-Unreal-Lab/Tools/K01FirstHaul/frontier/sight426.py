"""T0088. Matched observation time for passing traffic on the public approaches."""
def install(change,read,unit):
    peer='struct FPeer {'
    owner='    TMap<FString,FPeer> Peers;'
    sent='            const FVector P=Scene.ShipSystemMetres;'
    arrival='        Peer.Fresh|=Peer.Frame!=Frame;Peer.Position=Vec(P,"pos");Peer.Rotation=Quat(P);Peer.Frame=Frame;Seen.Add(Id);'
    offset='        const FVector Offset=Self.UnrotateVector(ToUE(Frame->Frame,P.Filtered-Scene.ShipSystemMetres)*100.);'
    lamp='    Light(Kit.Glow,Body,At,Eye,Metres,Kit.Power,Fresh&&LampsOn?'
    change("GameRuntime.cpp",
        (peer,unit("traffic_clock426.inl")+peer+'\n    Passage426::Contact Passing426;'),
        (owner,owner+"""
    Passage426::Track Here426;
    FString Frame426;
    double Sent426=0.;"""),
        (sent,sent+"""
            // The gauge is local to each client. Only ask for elapsed milliseconds
            // on the public route; a login or an old host needs no conversion.
            Link->Sent426=Now;
            if(Link->Frame426!=Frame->Id)Link->Here426.Clear();
            Link->Frame426=Frame->Id;
            if(G.Flight.State.Dock.IsEmpty()&&Scene.MotionSpeedMps<=240.&&
               (P-Frame->Frame.Origin).SizeSquared()>FMath::Square(260.)){
                Link->Here426.Push(Now,P);
                Set(Body,"sightRev",1);
            }else Link->Here426.Clear();"""),
        (arrival,arrival+"""
        const double Age426=N(P,"seenMs426")*.001;
        if(Peer.Fresh||!Has(P,"seenMs426")||!Link->Here426.Count||
           Link->Frame426!=Frame||!(Age426>=0.&&Age426<=.42))
            Peer.Passing426.Clear();
        else Peer.Passing426.Other.Push(Link->Sent426-Age426,Peer.Position);"""),
        (offset,"""        const FVector Span426=P.Passing426.View(Link->Here426,Scene.ShipSystemMetres,
            P.Filtered-Scene.ShipSystemMetres,Now,Delta);
        const FVector Offset=Self.UnrotateVector(ToUE(Frame->Frame,Span426)*100.);"""),
        (lamp,"""    // Existing glass and hull depth, no through-wall marker or automatic hail.
    // Bring up the white running lens across the mid-range where the hull is
    // only a few pixels wide. Keep the close signal and the aft reply distinct.
    const float Pool426=float(FMath::Clamp((Metres-210.)/220.,0.,1.)*
        FMath::Clamp((2400.-Metres)/1000.,0.,1.)*Peer.Passing426.Blend);
    const float Watch426=FMath::Lerp(LampIdle,.72f,Pool426);
"""+lamp),
        ("FMath::Lerp(LampIdle,1.f,Stroke)","FMath::Lerp(Watch426,1.f,Stroke)"))

def align427(change):
    # Two polls and a nominal 60 ms round trip. Missing late samples must not
    # cause the common frame to dip back into the older filter on every poll.
    change('GameRuntime.cpp',('constexpr double Delay=.28;', 'constexpr double Delay=.32;'))

def align428(change,unit):
    old=unit('traffic_clock426.inl').strip().replace("Delay=.28;","Delay=.32;")
    new=held_source(old,unit('sight_hold428.inl').strip())
    change('GameRuntime.cpp',(old,new),
        ('''if(Peer.Fresh||!Has(P,"seenMs426")||!Link->Here426.Count||
           Link->Frame426!=Frame||!(Age426>=0.&&Age426<=.42))
            Peer.Passing426.Clear();
        else Peer.Passing426.Other.Push(Link->Sent426-Age426,Peer.Position);''',
         '''if(Peer.Fresh||!Link->Here426.Count||Link->Frame426!=Frame||N(P,"speed")>240.)
            Peer.Passing426.Clear();
        else if(Has(P,"seenMs426")&&Age426>=0.&&Age426<=.42)
            Peer.Passing426.Other.Push(Link->Sent426-Age426,Peer.Position);
        else if(Peer.Passing426.Other.Count){
            // A stale duplicate cannot advance the common time. Discard the
            // bracket if the ship moved without a valid age or the host is old.
            const auto& Last=Peer.Passing426.Other.Points[Peer.Passing426.Other.Count-1];
            if(Link->Sent426-Last.T>.74||(Last.X-Peer.Position).SizeSquared()>1.)
                Peer.Passing426.Clear();
        }'''))

def held_source(old,body):
    text=old[:old.index("    FVector Correction=")]+body+"\n};\n}"
    return text.replace('Delay=.32;', 'Delay=.40;').replace(
        "            if(Span>.48||(X-Last.X).SizeSquared()>FMath::Square(280.*Span+6.))Clear();",
        '''            // Keep two known reports across one short render stall, but never
            // bridge the first fix, a warp, a stale session or a change of zone.
            if(Span>.74||(Span>.48&&Count<2)||(X-Last.X).SizeSquared()>FMath::Square(280.*Span+6.))Clear();''')
