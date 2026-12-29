// A borrowed helm is a short-lived control stream. No edits to either save.
static FString Phase420(){return Link?S(Link->Seat420.View,"phase"):FString();}
static bool Team420(){return Link&&In(Phase420(),{"pilot","crew"});}
bool Passenger420(){return Team420()&&!B(Link->Seat420.View,"captain");}
static bool Delegated420(){return Link&&(Phase420()==TEXT("pilot")||Link->Seat420.Op==TEXT("give"));}
bool Guard420(){return Passenger420()||Delegated420();}
Map Cabin420(){return Link?Link->Seat420.View:Map();}
bool Deck420(){return Link&&Link->Seat420.Panel;}
bool Busy420(){return Link&&(!Link->Seat420.Op.IsEmpty()||Link->Seat420.Reset);}
int32 Revision420(){return Link?Link->Seat420.Rev:0;}

static void StopMotion420(FWayfarerGameplay& G){
    G.Flight.Stop();G.Flight.ManeuverOrder=FVector2f::ZeroVector;
}

static void Lost420(){
    if(!Link)return;
    auto& T=Link->Seat420;
    if(!T.View&&T.Op.IsEmpty()&&!T.Posted)return;
    if(Delegated420()&&Owner.IsValid()&&Owner->Game)StopMotion420(*Owner->Game);
    const int32 NextRev=T.Rev+1;
    // First report after a lost reply releases the previous lease, even if a grant arrived late.
    T={};T.Reset=true;T.Rev=NextRev;
}

void Order420(const FString& Op,const FString& Ticket){
    if(!HasQuay()||Link->Stopped||!Owner.IsValid()||!Owner->Game)return;
    auto& G=*Owner->Game;auto& T=Link->Seat420;
    if(Op==TEXT("panel")){
        T.Panel=!T.Panel;++T.Rev;
        if(!T.Panel&&In(Phase420(),{"alone","unsupported"}))T.View.Reset();
        Link->Next=0.;return;
    }
    if(Busy420()||!FreshQuay()||Ticket.Len()!=24||!T.View)return;
    if(Op!=TEXT("request")&&S(T.View,"ticket")!=Ticket)return;
    if(Op==TEXT("give")&&(G.Flight.State.Dock.Len()||G.Flight.SaveFailed||G.Flight.Docking||
            !G.Seated||G.Flight.State.StellarTransfer||G.Flight.State.InterstellarTransfer))return;
    if(B(T.View,"captain")&&(Op==TEXT("give")||Delegated420()))StopMotion420(G);
    T.Op=Op;T.Token=Ticket;T.Sent=false;T.Axes.Reset();T.Armed=false;
    ++T.Rev;Link->Next=0.;
}

bool Brake420(){
    if(!Guard420())return false;
    const auto D=Cabin420();
    if(!Busy420())Order420(Passenger420()?(Phase420()==TEXT("pilot")?TEXT("return"):TEXT("leave")):TEXT("take"),S(D,"ticket"));
    else if(!Passenger420()&&Link->Seat420.Op==TEXT("give"))Lost420();
    return true;
}

static void Report420(const Map& Body,const FWayfarerGameplay& G,double Now){
    if(!HasQuay())return;
    auto& T=Link->Seat420;
    if(!T.Reset&&!T.Panel&&T.Op.IsEmpty()&&(!T.View||In(Phase420(),{"alone","unsupported"})))return;
    const auto Pose=M(Body,"pose");
    const auto Disk=G.Session.Data();
    auto Id=WFFleet::Active(M(Disk,"economy"));
    if(Id.IsEmpty())Id=S(Pose,"vessel");
    if(Id.IsEmpty())Id=TEXT("kestrel_k01");
    const bool Free=!T.Reset&&S(Pose,"frame")==TEXT("haven")&&G.Seated&&!G.External&&
        !G.Session.ReadOnly&&!G.Cargo.Busy()&&!G.Session.WaitingForWarehouse()&&!G.Flight.SaveFailed&&
        !G.ExitSaveFailed&&!G.Flight.State.StellarTransfer&&!Has(Disk,"lane_pending")&&
        !Link->Intent&&!Link->OrderRequest&&!Has(Body,"landed")&&!Has(Body,"cart");
    const auto P=G.NavigationPosition();
    auto F=Make({{"ready",Free},{"ship",Id},{"eye",Array({P.X,P.Y,P.Z})},
        {"act",T.Op},{"ticket",T.Op.IsEmpty()?S(T.View,"ticket"):T.Token}});
    if(Free&&T.Op.IsEmpty()&&Passenger420()&&Phase420()==TEXT("pilot")&&T.Armed&&Now-T.Sample<.3)
        Set(F,"controls",T.Axes);
    Set(Body,"helmSeat",F);T.Posted=true;T.Sent=!T.Op.IsEmpty();T.Out=Now;
    if(Passenger420()||T.Op==TEXT("request"))Set(M(Body,"work"),"busy",true);
}

static bool EqualOffers420(const Map& Old,const Map& Current){
    auto X=A(Old,"offers"),Y=A(Current,"offers");
    if(X.Num()!=Y.Num())return false;
    for(int32 J=0;J<X.Num();++J)
        if(!X[J]||!Y[J]||X[J]->Type!=EJson::Object||Y[J]->Type!=EJson::Object||
            S(X[J]->AsObject(),"ticket")!=S(Y[J]->AsObject(),"ticket"))return false;
    return true;
}

static void Received420(const Map& Data,double Now){
    auto& T=Link->Seat420;
    if(!T.Posted)return;
    if(Now-T.Out>1.6){Lost420();return;}
    T.Posted=false;
    const auto V=M(Data,"helmSeat");const auto Next=S(V,"phase");
    if(!In(Next,{"alone","open","request","crew","pilot"})){
        if(Team420())Lost420();
        else {T.At=Now;T.Reset=false;if(!T.View||Phase420()!=TEXT("unsupported")){T.View=Make({{"phase","unsupported"}});++T.Rev;}}
        return;
    }
    const auto Prev=Phase420();
    const bool Old=Delegated420()&&!Passenger420();
    const bool Change=Prev!=Next||S(T.View,"ticket")!=S(V,"ticket");
    if(Change||T.Sent||T.Reset||!EqualOffers420(T.View,V))++T.Rev;
    if(T.Sent){T.Op.Empty();T.Token.Empty();T.Sent=false;}
    T.Reset=false;T.ReceivedFrom=T.Out;
    T.View=V;T.At=Now;
    if(Change){
        T.Axes.Reset();T.Armed=false;T.Pose=false;T.Remote=false;
        if(Old&&Next!=TEXT("pilot")&&Owner.IsValid()&&Owner->Game)StopMotion420(*Owner->Game);
        if(Next==TEXT("request")||Next==TEXT("crew"))T.Panel=true;
        if(Next==TEXT("pilot")||(Next==TEXT("alone")&&In(Prev,{"crew","pilot","request","open"})))T.Panel=false;
        if(Next==TEXT("alone")&&In(Prev,{"pilot","crew"})&&Owner.IsValid()&&Owner->Game)
            Owner->Game->Message=TEXT("同船已结束");
    }
    if(Next==TEXT("alone")&&!T.Panel)T.View.Reset();
    if(Passenger420()){
        const auto Eye=A(V,"eye"),Q=A(V,"q");
        if(Eye.Num()!=3||Q.Num()!=4){Lost420();return;}
        for(const auto& X:Eye)if(!Number(X)||FMath::Abs(X->AsNumber())>1.e9){Lost420();return;}
        for(const auto& X:Q)if(!Number(X)||FMath::Abs(X->AsNumber())>1.001){Lost420();return;}
        T.Target=FVector(Eye[0]->AsNumber(),Eye[1]->AsNumber(),Eye[2]->AsNumber());
        T.Attitude=FQuat(Q[0]->AsNumber(),Q[1]->AsNumber(),Q[2]->AsNumber(),Q[3]->AsNumber());
        if(!T.Attitude.IsNormalized()){Lost420();return;}
        if(!T.Pose){T.Eye=T.Target;T.Look=T.Attitude;T.Pose=true;}
    }
}

// Never apply the guest's axes to their own flight. Only the owner's normal
// simulation consumes them and it remains solely responsible for persistence.
static void Axes420(FWayfarerGameplay& G,FVector3f& Move,float& Up,float& Side,float& Roll){
    if(!Link)return;
    auto& T=Link->Seat420;
    const double Now=FPlatformTime::Seconds();
    if(T.View&&Now-T.At>1.9){Lost420();return;}
    if(!Guard420())return;
    const auto Zero=[&](){Move=FVector3f::ZeroVector;Up=Side=Roll=0.f;};
    if(Passenger420()){
        T.Sample=Now;
        if(!Busy420()&&Phase420()==TEXT("pilot")&&G.Seated&&!G.Blocked()&&G.Panel.IsEmpty()&&!T.Panel){
            if(Move.IsNearlyZero()&&Up==0&&Side==0&&Roll==0)T.Armed=true;
            auto Axis=[](float X){return X>0.f?1:X<0.f?-1:0;};
            T.Axes=Array({Axis(Move.X),Axis(Move.Y),Axis(Move.Z),Axis(Up),Axis(Side),Axis(Roll)});
        }else {T.Armed=false;T.Axes.Reset();}
        Zero();return;
    }
    Zero();
    const auto Ax=A(T.View,"controls");
    bool Live=!Busy420()&&Ax.Num()==6&&G.Seated&&G.Flight.State.Dock.IsEmpty()&&Now-T.ReceivedFrom<.51&&
        !G.Blocked()&&!G.Flight.SaveFailed&&!G.Flight.State.StellarTransfer;
    for(const auto& X:Ax)if(!Integer(X)||FMath::Abs(X->AsNumber())>1.)Live=false;
    if(Live){
        auto Axis=[&](int32 K){return float(Ax[K]->AsNumber());};
        Move=FVector3f(Axis(0),Axis(1),Axis(2));Up=Axis(3);Side=Axis(4);Roll=Axis(5);
    }else if(T.Remote)StopMotion420(G);
    T.Remote=Live;
}

static void Scene420(AWayfarerGameRuntime& R,float Seconds){
    if(!Passenger420()||!R.Stations)return;
    auto& T=Link->Seat420;
    if(!T.Pose)return;
    const double Mix=1.-FMath::Exp(-19.*FMath::Clamp(double(Seconds),0.,.25));
    T.Eye=FMath::Lerp(T.Eye,T.Target,Mix);
    T.Look=FQuat::Slerp(T.Look,T.Attitude,Mix);
    R.Stations->SetFlightPose(T.Eye,T.Look);
}
