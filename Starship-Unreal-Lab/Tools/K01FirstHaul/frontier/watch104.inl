// ZG-DESK-104. Two separate records for the review build: who flies, and what the port allows.
// They change independently, so neither is ever derived from the other. Never saved, never shown.
struct FWatch104 {
    bool Known=false,Auto=false;
    int32 Right=-1,Turns=0;
    float Speed=0.f;
    FString Target;
    FVector3f At=FVector3f::ZeroVector;
    List Helm,Berth;
};
static FWatch104 Seen104;
static void Note104(List& Book,const Map& Line){Book.Add(V(Line).Data);if(Book.Num()>64)Book.RemoveAt(0);}
void Watch104(const FWayfarerGameplay& G){
    const auto& F=G.Flight;
    auto& W=Seen104;
    const bool Auto=F.Cruise||F.Docking;
    const double Now=FPlatformTime::Seconds();
    if(W.Known&&Auto!=W.Auto&&F.State.Dock.IsEmpty()){
        const auto P=F.State.Position-FWayfarerFlight::Port(F.State.SceneContext.IsEmpty()?F.Destination:F.State.SceneContext);
        Note104(W.Helm,Make({{"turn",++W.Turns},{"by",Auto?"auto":"hand"},{"at",Now},{"frame",F.State.SceneContext},{"route",bool(F.State.StellarTransfer)},
            {"position",Array({P.X,P.Y,P.Z})},{"step",(F.State.Position-W.At).Size()},{"speedBefore",W.Speed},{"speedAfter",F.Speed},
            {"targetBefore",W.Target},{"targetAfter",F.Destination},{"stop",F.StopReason}}));
    }
    W.Known=true;W.Auto=Auto;W.Speed=F.Speed;W.Target=F.Destination;W.At=F.State.Position;
    FString Label;
    const int32 Right=FiledHome281()||Unheard104()?Permit104(Label):-1;
    if(Right==W.Right)return;
    W.Right=Right;
    Note104(W.Berth,Make({{"right",Right==2?"final":Right==1?"joining":Right==0?"wait":"none"},{"at",Now},{"why",Label},{"ahead",Queue104()},
        {"validFor",FiledHome281()?FMath::Max(0.,Link->HomeValid281-Now):0.},{"reservedFor",FiledHome281()?FMath::Max(0.,Link->Final104+13.5-Now):0.}}));
}
Map Handover104(){return Make({{"helm",Seen104.Helm},{"berth",Seen104.Berth}});}
