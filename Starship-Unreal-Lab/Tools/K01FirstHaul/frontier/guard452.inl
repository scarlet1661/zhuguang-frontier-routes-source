// At the closed throat, leave time for X even when the pilot has not yet
// pushed sideways. This is a warning envelope, never a reason to change course.
double Shut(const FWayfarerFlight& F)
{
    if(F.Destination!=TEXT("haven")||F.State.SceneContext!=F.Destination)return UE_BIG_NUMBER;
    const FVector3f P=F.State.Position-FWayfarerFlight::Port(F.Destination);
    const auto& K=Keys104(F);
    FString Label;
    if(WFLane::Permit104(Label)==2&&!WFLane::Renew369())return UE_BIG_NUMBER;
    if(K.Guard452&&K.Waits104)return 0.;
    const double Pier=K.Pier453>=0.f?double(K.Pier453):double(UE_BIG_NUMBER);
    const FVector3f V=F.Forward()*F.Speed+K.Drift104;
    const float Side=P.Z<0.f?1.f:-1.f,In=Side*V.Z,Gap=FMath::Abs(P.Z)-WFHandover104::Sill;
    if(Gap<=0.f||In<=.1f)return Pier;
    const float Time=Gap/In,Reach=FMath::Min(2.f,Time);
    const FVector3f Aim=P+V*Time;
    const float ApronTime=(FMath::Abs(P.Z)-(Side>0.f?90.f:39.f))/In;
    if(ApronTime>0.f&&(P.X>=18.f||V.X>.01f)){
        const FVector3f At=P+V*ApronTime;
        if(At.X>=18.f-12.f*Reach&&At.X<=145.f+12.f*Reach&&At.Y>=-20.f-20.f*Reach&&At.Y<=36.f+20.f*Reach)
            return FMath::Min(Pier,double(FMath::Min(Time,ApronTime))*F.Speed);
    }
    return FMath::Abs(Aim.X)<=34.f+12.f*Reach&&FMath::Abs(Aim.Y)<=36.f+20.f*Reach?FMath::Min(Pier,double(Time)*F.Speed):Pier;
}

// The protected throat and the adjacent loading apron are volumes. A ray
// can enter through a side even if it missed the front face entirely.
namespace WFGate452 {
struct FZone
{
    FVector3f Low,High;
    bool Apron;
    bool Crosses(FVector3f P,FVector3f V) const
    {
        float Start=0.f,End=std::numeric_limits<float>::max();
        for(int I=0;I<3;++I){
            if(FMath::Abs(V[I])<1.e-6f){
                if(P[I]<Low[I]||P[I]>High[I]||(Apron&&P[I]>=High[I]))return false;
                continue;
            }
            const float A=(Low[I]-P[I])/V[I],B=(High[I]-P[I])/V[I];
            Start=FMath::Max(Start,FMath::Min(A,B));
            End=FMath::Min(End,FMath::Max(A,B));
            if(End<Start)return false;
        }
        return End>0.f&&(!Apron||End>Start);
    }
    float Inward(const FVector3f& P,int I) const
    {
        return P[I]<Low[I]?1.f:P[I]>High[I]||(Apron&&P[I]==High[I])?-1.f:0.f;
    }
    float Space(const FVector3f& P,int I) const
    {
        return FMath::Max(0.f,FMath::Max(Low[I]-P[I],P[I]-High[I])-.05f);
    }
};
}

// A closing permit cannot be assumed to survive the next step. Prefer the
// nominal stop line. If it is too late, do not let a new side/climb order
// put the ship on the wrong side of a wall. Preserve both tangential axes.
FVector3f FHelm104::Doorstep104(FVector3f Before,FVector3f Step,float Delta,FVector3f& Jets,FVector3f PreviousJets)
{
    const int32 Easing=Keys.Guard452;
    Keys.Guard452=0;
    Keys.Pier453=-1.f;
    if(Destination!=TEXT("haven")||State.SceneContext!=Destination)return Step;
    const FVector3f P=State.Position-Port(Destination);
    FString Label;
    const bool Cleared=WFLane::Permit104(Label)==2;
    const auto Clear=[&](){if(Waits104){Waits104=false;Notice.Reset();}};
    if((Cleared&&!WFLane::Renew369())||Enters104(P)){Clear();return Step;}
    const float Own=WFDrive112::Own(F);
    const FVector3f Drive(Own*.6f,Own,Own);
    const float Sill=WFHandover104::Sill;
    const WFGate452::FZone Gate{{-34.f,-36.f,-Sill},{34.f,36.f,Sill},false};
    const WFGate452::FZone Apron{{18.f,-20.f,-90.f},{145.f,36.f,39.f},true};
    bool Held=false;
    bool Cut=false;
    auto Limit=[&](const WFGate452::FZone& Zone,float Reserve=0.f){
        const FVector3f Requested=Step/Delta;
        // Do not alternate between throttle and brake when the predicted
        // escape just grazes a corner. If the nose is already braking and
        // both side axes are inside, keep the brake envelope until clear.
        const bool Committed=(Easing&4)&&Zone.Inward(P,0)==0.f&&Zone.Inward(P,1)==0.f
            &&Zone.Inward(P,2)*Requested.Z>0.f;
        if(!Committed&&!Zone.Crosses(P,Requested))return;
        Cut=true;
        int Axis=-1;
        float When=-1.f;
        bool Feasible=false;
        for(int I=2;I>=0;--I){
            const float S=Zone.Inward(P,I);
            if(S*Requested[I]<=0.f)continue;
            const float Room=Zone.Space(P,I),Closing=FMath::Max(S*Before[I],0.f);
            // The safety margin rounds to zero before the last fractional
            // step. Finish an existing normal stop on this axis instead of
            // transferring that last centimetre to the tangential controls.
            const bool Finish=(Easing&(1<<I))&&Closing<=Drive[I]*Delta;
            const bool Can=Finish||Room>=WFDrive112::Metres(Closing,Drive[I]);
            const float Time=Room/(S*Requested[I]);
            // If the nose cannot stop, even a very short lateral margin beats a nose-on impact.
            if(Axis<0||Axis==2||(Can&&!Feasible)||(Can==Feasible&&Time>When)){
                Axis=I;When=Time;Feasible=Can;
            }
            if(I==2&&Can)break;
        }
        if(Axis<0)return;
        const float S=Zone.Inward(P,Axis),Room=Zone.Space(P,Axis);
        const float DV=Drive[Axis]*Delta,A=WFDrive112::Share*Drive[Axis];
        // Reserve this frame's travel as well as v*v/(2*a). The second
        // bound is the last resort after clearance is withdrawn too late.
        const float Target=FMath::Sqrt(A*A*Delta*Delta+2.f*A*Room)-A*Delta;
        const float Cap=FMath::Min((Room+Reserve)/Delta,FMath::Max(Target,S*Before[Axis]-DV));
        const float In=S*Requested[Axis];
        float Allow=Cap;
        if(Axis!=2&&Jets[Axis]*S>0.f)Allow=FMath::Min(Allow,FMath::Max(0.f,Before[Axis]*S)+DV);
        if(In<=Allow)return;
        const float Trim=FMath::Min(In-Allow,FMath::Max(0.f,S*Jets[Axis]));
        Jets[Axis]-=S*Trim;
        const float Excess=In-Allow-Trim;
        if(Excess>1.e-5f){
            FVector3f Main=Velocity104();
            if(S*Main[Axis]>0.f)Main[Axis]=S*FMath::Clamp(Allow-Jets[Axis]*S,0.f,S*Main[Axis]);
            Course104(Main);
            ManualThrottle=FMath::Min(ManualThrottle,Speed);
        }
        Step[Axis]=S*Allow*Delta;
        Keys.Guard452|=1<<Axis;
        if(In>Cap)Held=true;
    };
    // The virtual lane can be free on one side of the throat and still run
    // straight into the real port. Ask the very same swept ship query used
    // by the last collision check. Never grant clearance on its behalf.
    // Use signed range along the pilot's drive, including the way out.
    // The roof and rear truss continue past the permit plane.
    const FVector3f Along=Step/Delta-Jets;
    const float Side=Along.Z>0.f?1.f:-1.f;
    const float Depth=-P.Z*Side,ClosingZ=FMath::Abs(Along.Z);
    const float Need=WFDrive112::Metres(FMath::Max(0.f,ClosingZ),Own)/WFDrive112::Share;
    const float Horizon=Need+FMath::Max(0.f,ClosingZ)*1.5f+155.f;
    const bool ForwardSweep=Depth>-360.f&&Depth<=Horizon&&ClosingZ>.01f;
    if(SurfaceHullClearance&&(ForwardSweep||(!Jets.IsNearlyZero()&&FMath::Abs(P.Z)<360.f))&&
       ((Easing&4)||(FMath::Abs(P.X)<240.f&&FMath::Abs(P.Y)<260.f))){
        const auto Free=[&](FVector3f From,FVector3f To){
            auto A=State,B=State;
            A.Position+=From;B.Position+=To;
            return SurfaceHullClearance(A,B);
        };
        const FVector3f Course=ForwardSweep?Along/ClosingZ:FVector3f::ZeroVector;
        const float Span=Depth+360.f;
        const FVector3f End=Course*Span;
        const bool MainFree=!ForwardSweep||Free(FVector3f::ZeroVector,End);
        float Coast=MainFree?FMath::Min(Need+ClosingZ*Delta,Span):0.f;
        const bool Leaving=(Jets.X*P.X>0.f||Jets.Y*P.Y>0.f);
        if(!MainFree&&((Easing&4)||!Leaving||!Free(FVector3f::ZeroVector,End+Jets*(Span/ClosingZ)))){
            // Stop at the sill or short of a projecting structure. Bracket
            // the first obstruction only if the sill itself is unreachable.
            const bool AtMouth=Depth>Sill&&FMath::Abs(P.X)<=34.f&&FMath::Abs(P.Y)<=36.f;
            float Room=AtMouth?Depth-Sill:Span,Reserve=0.f;
            if(!Free(FVector3f::ZeroVector,Course*Room)){
                float Good=0.f,Bad=Room;
                for(int N=0;N<11&&Bad-Good>.25f;++N){
                    const float Test=.5f*(Good+Bad);
                    if(Free(FVector3f::ZeroVector,Course*Test))Good=Test;else Bad=Test;
                }
                // Good is a safe lower bound, but the last bracket jitters
                // by centimetres. Use up to one metre of the three metre
                // stand-off to finish braking. Never borrow from the sill.
                Room=FMath::Max(0.f,Good-3.f);
                Reserve=FMath::Min(1.f,Good*.5f);
            }
            Coast=FMath::Min(Room,Need+ClosingZ*Delta);
            Keys.Pier453=Room;
            const float Face=P.Z+Side*FMath::Max(Room,.001f);
            Limit({{-18000.f,-18000.f,Side>0.f?Face:-18000.f},
                   {18000.f,18000.f,Side>0.f?18000.f:Face},false},Reserve);
        }
        if(!Jets.IsNearlyZero()){
            // A ship braking towards a wall can still climb into its eaves.
            // Sweep the lateral stopping distance here and at the stopping
            // point, including the diagonal edge joining those two sections.
            FVector3f Margin=FVector3f::ZeroVector;
            for(int I=0;I<2;++I){
                if(FMath::IsNearlyZero(Jets[I]))continue;
                const float J=(Easing&(1<<I))?FMath::Min(FMath::Abs(Jets[I]),FMath::Abs(PreviousJets[I])+Drive[I]*Delta):FMath::Abs(Jets[I]);
                Margin[I]=FMath::Sign(Jets[I])*(J*Delta+WFDrive112::Metres(J,Drive[I]*.8f)+.1f);
            }
            const FVector3f Travel=Course*Coast;
            auto ClearStrip=[&](FVector3f M){
                if(!Free(FVector3f::ZeroVector,M))return false;
                if(Coast>0.f&&(!Free(Travel,Travel+M)||!Free(FVector3f::ZeroVector,Travel+M)))return false;
                return !ForwardSweep||!MainFree||Depth-Sill>=Need||Free(M,End+M);
            };
            if(!Margin.IsNearlyZero()&&!ClearStrip(Margin)){
                for(int I=0;I<2;++I){
                    if(FMath::IsNearlyZero(Margin[I]))continue;
                    FVector3f One=FVector3f::ZeroVector;One[I]=Margin[I];
                    if(Margin!=One&&ClearStrip(One)&&!ClearStrip(Margin-One))continue;
                    const float Sign=FMath::Sign(Jets[I]);
                    const float J=Sign*FMath::Clamp(Sign*PreviousJets[I]-Drive[I]*Delta,0.f,FMath::Abs(Jets[I]));
                    Step[I]+=(J-Jets[I])*Delta;Jets[I]=J;
                    Keys.Guard452|=1<<I;
                    Held=true;
                }
            }
        }
    }
    Limit(Gate);
    Limit(Apron);
    // Releasing a held key past the far corner must not restore the full
    // jet in one frame. An explicit turn away remains immediately available.
    for(int I=0;I<2;++I){
        if((!(Easing&(1<<I))&&!Cut)||(Keys.Guard452&(1<<I))||Jets[I]*PreviousJets[I]<0.f)continue;
        const float Max=FMath::Abs(PreviousJets[I])+Drive[I]*Delta;
        if(FMath::Abs(Jets[I])>Max){
            const float Next=Jets[I]>0.f?Max:-Max;
            Step[I]+=(Next-Jets[I])*Delta;Jets[I]=Next;
            Keys.Guard452|=1<<I;
        }
    }
    if(Held){Waits104=true;Notice=Cleared?FString(TEXT("等待续签进港许可")):Label;}
    else Clear();
    return Step;
}
