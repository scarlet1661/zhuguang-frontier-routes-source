// The sound engine is a presentation consumer. No changes to cargo, navigation or saves.
// One non-spatial 2-channel procedural source per playable world. Only the game
// thread samples objects. The render thread owns filters, envelopes and delay lines.
#include "Components/AudioComponent.h"
#include "Sound/SoundWaveProcedural.h"
#include "Misc/ScopeLock.h"
namespace WFInteriorSound {
enum Pulse : uint32 { Release=1, Capture=2, Latch=4, Drop=8, Park=16, Boost=32, Brakes=64, Relock=128,
    Align=256, Step=512, Chair=1024, Winch=2048, Stop=4096 };
struct Target {
    float Brake=0, Load=0;
    float Power=0, Fan=0, Ramp=0, Flow=0, Turbine=0, Wheel=0, Jack=0, Dock=0, Near=0, Pan=0, Glint=0, Gate=0;
};
struct Filter {
    float Value=0;
    float follow(float x,float a){Value+=a*(x-Value);return Value;}
};
struct Mode {
    float b=0,c=0,u=0,v=0;
    void tune(float f,float decay){
        const float a=FMath::Exp(-1.f/(48000.f*decay));
        b=2.f*a*FMath::Cos(2.f*PI*f/48000.f);c=a*a;
    }
    float span(float drive){
        const float next=drive+b*u-c*v;v=u;u=next;
        return next;
    }
};
struct Voice {
    float p=0;
    float wave(float hz){
        p+=hz*(1.f/48000.f);if(p>1.f)p-=1.f;
        const float y=p*2.f-1.f;
        const float s=4.f*y*(1.f-FMath::Abs(y));
        return s*(.775f+.225f*FMath::Abs(s));
    }
};
struct Strike {
    float s=0,t=0;
    void fire(float strength){s=strength;t=0;}
    float tick(float rate){t+=1.f/48000.f;s*=rate;return s;}
};
struct Field {
    FCriticalSection Lock;
    Target Next,Cur;
    uint32 Triggers=0,Seed=0xb661a73u;
    int32 DelayIndex=0;
    float Left[4096]={},Right[4096]={};
    Voice Phase[24]; Filter F[14];
    // Low modes here belong to the shell. An impulse excites them only once on
    // contact. The tyre motor is heard through the hold, not through this bus.
    Mode Skin[10];
    Strike Pad,Drag,Dog,Fluid;
    int SoleDelay=0,DogDelay=0;
    float Toe=0,Heel=0,DogForce=0;
    bool LeftFoot=false;
    Mode Ring[8];Strike Bolt,Seat,Rush,Contact,Cabin,Decel;
    float Stagger=0,Secondary=0,Kind=0;
    Field(){
        Ring[0].tune(71,.12f);Ring[1].tune(164,.093f);Ring[2].tune(389,.043f);
        Ring[3].tune(813,.058f);Ring[4].tune(1445,.021f);Ring[5].tune(2280,.026f);
        Ring[6].tune(108,.065f);Ring[7].tune(321,.055f);
        Skin[0].tune(56.4f,.226f); Skin[1].tune(97.8f,.147f);
        Skin[2].tune(171.3f,.084f); Skin[3].tune(262.f,.093f);
        Skin[4].tune(462.f,.045f); Skin[5].tune(1393.f,.041f);
        Skin[6].tune(89.f,.056f); Skin[7].tune(197.f,.039f);
        Skin[8].tune(339.f,.030f); Skin[9].tune(827.f,.018f);
    }
    float noise(){
        Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
        return float(Seed>>8)*(2.f/16777216.f)-1.f;
    }
    void push(const Target& X,uint32 PulseBits){
        FScopeLock Guard(&Lock);
        Next=X;
        if(X.Power>0.f)Triggers|=PulseBits;
        else Triggers=0;
    }
    void sound(USoundWaveProcedural* Sound,int32 Samples){
        Target To;uint32 Fire;
        {FScopeLock Guard(&Lock);To=Next;Fire=Triggers;Triggers=0;}
        if(Fire&(Release|Capture)){
            const bool Hit=(Fire&Capture)!=0;
            Contact.fire(Hit?.78f:.52f);Seat.fire(Hit?.33f:.24f);
            // Front and rear shoes bite separately as the coupling takes weight.
            Dog.fire(Hit?.96f:.66f);
            DogDelay=Hit?8776:5165;DogForce=Hit?.66f:.42f;
            Fluid.fire(Hit?.28f:.54f);
            Stagger=Hit?.175f:.117f;Secondary=Hit?.66f:.48f;Kind=Hit?1.f:-1.f;
        }
        if(Fire&(Latch|Drop|Park|Winch)){
            Bolt.fire((Fire&Drop)?.8f:(Fire&Park)?.45f:(Fire&Winch)?.39f:.63f);
            Secondary=(Fire&Park)?.25f:.4f;Stagger=(Fire&Drop)?.12f:.064f;
        }
        if(Fire&(Step|Chair)){
            const bool Walk=(Fire&Step)!=0;
            LeftFoot=Walk&&!LeftFoot;
            Heel=(Walk?.71f:1.08f)*(1.f+.10f*noise());
            Toe=Heel*(Walk?.39f:.69f);
            Cabin.fire(Heel*.62f);
            Pad.fire(Heel);
            Drag.fire(Heel*.6f);
            SoleDelay=Walk?int(3700+610*noise()):5740;
        }
        if(Fire&Boost)Rush.fire(1.f);
        if(Fire&(Brakes|Stop))Decel.fire(Fire&Stop?.48f:.91f);
        if(Fire&Relock)Seat.fire(.27f);
        if(Fire&Align)Seat.fire(.17f);
        TArray<int16,TInlineAllocator<4096>> Audio;
        Audio.SetNumUninitialized(Samples);
        const int Frames=Samples/2;
        for(int i=0;i<Frames;i++){
            auto slip=[](float& a,float goal,float k){a+=k*(goal-a);};
            slip(Cur.Power,To.Power,.00083f);
            slip(Cur.Load,To.Load,.00019f);
            slip(Cur.Brake,To.Brake,.000255f);
            slip(Cur.Fan,To.Fan,.00044f);slip(Cur.Ramp,To.Ramp,.000095f);
            slip(Cur.Flow,To.Flow,.00013f);slip(Cur.Turbine,To.Turbine,.00016f);
            slip(Cur.Wheel,To.Wheel,.00038f);slip(Cur.Jack,To.Jack,.00049f);slip(Cur.Dock,To.Dock,.00019f);
            slip(Cur.Near,To.Near,.00033f);slip(Cur.Pan,To.Pan,.00037f);
            slip(Cur.Glint,To.Glint,.00018f);slip(Cur.Gate,To.Gate,.00028f);
            const float A=noise(),B=noise(),C=noise();
            const float Wander=F[0].follow(A,.0009f);
            const float Vent=F[1].follow(B,.096f)-F[2].follow(B,.015f);
            const float Vent2=F[3].follow(C,.097f)-F[4].follow(C,.014f);
            const float Wash=F[5].follow(A,.025f);
            const float Bass=F[6].follow(Wash,.011f);
            const float Grind=F[7].follow(B,.22f)-F[8].follow(B,.05f);
            const float Rotary=Cur.Wheel, Jack=Cur.Jack, Fan=Cur.Fan, Ramp=Cur.Ramp, Flow=Cur.Flow;
            // Asynchronous blower, bearing eccentricity and hull-borne motor whine.
            const float Lobe=Phase[0].wave(1.17f+Rotary*7.f);
            const float Trim=Phase[1].wave(.17f+.14f*Wander);
            const float Base=Fan*(.008f*Phase[2].wave(92.88f+.21f*Trim)+.0036f*Phase[3].wave(184.92f+.7f*Wander));
            const float Rot=73.f+Rotary*(85.f-10.f*Cur.Load)+2.1f*Lobe+1.9f*Wander;
            const float Tool=Rotary*(.044f*Phase[4].wave(Rot)+.016f*Phase[5].wave(Rot*2.936f)+.112f*Grind+.31f*Wash
                    +.016f*Cur.Load*Phase[23].wave(.512f*Rot))*(.96f+.09f*Lobe)
                +Jack*(.030f*Phase[6].wave(196+Jack*131-22*Cur.Load+3*Lobe)+.010f*Phase[7].wave(516+Jack*137)+.145f*Vent);
            const float Spin=Cur.Turbine, Whine=45.3f+Spin*36.f+3.4f*Ramp+.48f*Trim;
            const float Engine=(.015f*Fan+.046f*Spin+.044f*Flow)*Phase[8].wave(Whine)+Spin*.029f*Phase[9].wave(Whine*1.992f)
                +(.115f*Fan+.55f*Spin+.72f*Flow)*Bass+(.159f*Spin+.24f*Flow)*Wash
                +Ramp*(.017f*Phase[10].wave(149+Ramp*186+Trim*2)+.012f*Phase[11].wave(150+Ramp*188))
                +Flow*.013f*Phase[12].wave(269+4*Trim+Wander);
            // Delayed second mechanical bite. Damped, inharmonic panel modes, no UI beeps.
            if(Stagger>0.f){Stagger-=1.f/48000.f;if(Stagger<=0.f){Bolt.fire(Secondary);Secondary=0;}}
            const float Thud=Bolt.tick(.9978f)*A, Mount=Contact.tick(.99888f)*B, Shoe=Cabin.tick(.99815f)*C;
            const float Q=Rush.tick(.999918f), Brake=Decel.tick(.999937f);
            const float ClampNoise=Seat.tick(.99977f);
            const float Force=.000051f*Mount+.000028f*Thud*Cur.Near+.000028f*Shoe;
            const float Low=.52f*Ring[0].span(Force)+.73f*Ring[1].span(Force*2.6f)+.8f*Ring[2].span(Force*3.65f)
                +Ring[6].span(Shoe*.000095f)+.25f*Ring[7].span(Shoe*.00017f);
            const float High=Ring[3].span(Thud*.00046f)+Ring[4].span(Thud*.00072f)+.64f*Ring[5].span(Thud*.00094f);
            const float Servo=Cur.Near*(Tool+High+.088f*Thud);
            const float Air=ClampNoise*(.4f*Vent+.066f*Phase[13].wave(273+Kind*ClampNoise*192));
            const float Pulse=Q*(Bass*1.35f+.43f*Wash+.105f*Phase[14].wave(41+64*Q))+
                  Brake*(.7f*Wash+.22f*Vent2+.078f*Phase[15].wave(55+89*Brake));
            // A pressure bleed and track vibration coupled to observed door velocity.
            const float Roll=Cur.Gate*(.038f*Phase[17].wave(52.9f+Cur.Gate*26.7f)+
                .013f*Phase[18].wave(134.f+Cur.Gate*78.f)+.64f*Wash+.13f*Grind);
            if(SoleDelay>0&&--SoleDelay==0)Pad.fire(Toe);
            if(DogDelay>0&&--DogDelay==0)Dog.fire(DogForce);
            const float PadHit=Pad.t<=0.f?Pad.s:0.f;
            const float PadBed=Pad.tick(.9972f);
            const float Scuff=Drag.tick(.99959f);
            const float RingOut=Dog.t<=0.f?Dog.s:0.f;
            const float DogBed=Dog.tick(.99887f);
            const float Coupling=Skin[0].span(.00076f*RingOut)+Skin[1].span(.00107f*RingOut)
                +Skin[2].span(.00133f*RingOut)+Skin[3].span(.0011f*RingOut)
                +Skin[4].span(.00129f*RingOut)+Skin[5].span(.00291f*RingOut)
                +DogBed*(.31f*Grind+.62f*Wash)+Fluid.tick(.99990f)*(.29f*Vent+.09f*Grind);
            const float Tread=Skin[6].span(.00079f*PadHit)+Skin[7].span(.00112f*PadHit)
                +Skin[8].span(.00091f*PadHit)+Skin[9].span(.00083f*PadHit)
                +PadBed*(.36f*Wash+.10f*Grind)+Scuff*(.083f*Vent2+.042f*Grind);
            // Reverse thrust excites a lower shell band; the tone and flutter
            // are proportional to the measured slowdown rather than flight time.
            const float Oppose=Cur.Brake, Beat=Phase[21].wave(3.f+3.7f*Oppose);
            const float Counter=Oppose*(.049f*Phase[19].wave(55.f+21.f*Oppose+2.f*Trim)
                    +.025f*Phase[20].wave(111.f+43.8f*Oppose)+.32f*Bass+.011f*Phase[22].wave(314.f-84.f*Oppose))*(.91f+.12f*Beat);
            const float Body=Base+Engine+Pulse+Low+Air+Roll+Coupling+Counter+.09f*Mount+.051f*Shoe+
                Cur.Dock*(.027f*Phase[16].wave(114+32*Cur.Dock)+.17f*Grind);
            const float Side=(.035f*Fan+.056f*Spin+.051f*Flow+.065f*Cur.Glint+.074f*Cur.Gate);
            const float FootPan=LeftFoot?.12f:-.12f;
            const float OutL=Body+(1.f+FootPan)*Tread+(1.f-Cur.Pan)*Servo+Side*Vent;
            const float OutR=Body+(1.f-FootPan)*Tread+(1.f+Cur.Pan)*Servo+Side*Vent2;
            // Short early returns are intentionally unequal on the two sides of the ship.
            int D=DelayIndex;
            float l=OutL+.15f*Left[(D+4096-487)&4095]+.09f*Right[(D+4096-1163)&4095];
            float r=OutR+.15f*Right[(D+4096-565)&4095]+.09f*Left[(D+4096-1321)&4095];
            Left[D]=l;Right[D]=r;DelayIndex=(D+1)&4095;
            l-=F[9].follow(l,.0034f);r-=F[10].follow(r,.0034f);
            auto pcm=[this](float x){
                const float v=x*Cur.Power*1.13f;
                return int16(30100.f*v/FMath::Sqrt(1.f+v*v));
            };
            Audio[i*2]=pcm(l);Audio[i*2+1]=pcm(r);
        }
        Sound->QueueAudio(reinterpret_cast<const uint8*>(Audio.GetData()),Frames*4);
    }
};
struct Listener {
    TSharedPtr<Field,ESPMode::ThreadSafe> Mixer;
    TWeakObjectPtr<UAudioComponent> Channel;
    WFTransitPresentation::FCursor Edge;
    FVector3f Truck=FVector3f::ZeroVector,Foot=FVector3f::ZeroVector,LastFork=FVector3f::ZeroVector;
    float Turn=0,Yaw=0;
    float Deck=0,Door=0,Slide=0,Stride=0,Speed=0,WheelRPM=0,Press=0,BrakeHold=0,BoostHold=0;
    bool Armed=false,Home=false,Moving=false,Carrying=false,Cart=false,Sit=false,Outer=false;
    int Units=0;
    FGuid Session;
    FString LastPort;float LastGate=0;
    void create(AWayfarerGameRuntime& Rig){
        Mixer=MakeShared<Field,ESPMode::ThreadSafe>();
        auto* Audio=NewObject<UAudioComponent>(&Rig);
        Audio->SetAutoActivate(false);Audio->bAllowSpatialization=false;Audio->bIsUISound=true;
        Audio->bAutoDestroy=false;
        auto* Feed=NewObject<USoundWaveProcedural>(Audio);
        Feed->SetSampleRate(48000);Feed->NumChannels=2;Feed->Duration=INDEFINITELY_LOOPING_DURATION;
        Feed->bLooping=false;
        Feed->OnSoundWaveProceduralUnderflow.BindLambda([Bus=Mixer](USoundWaveProcedural* Source,int32 N){
            Bus->sound(Source,N);
        });
        Audio->SetSound(Feed);
        Rig.AddInstanceComponent(Audio);Audio->RegisterComponent();Audio->Play();Channel=Audio;
    }
    void advance(AWayfarerGameRuntime& Rig,float Delta){
        auto& G=*Rig.Game;
        const auto& C=G.Cargo; const auto& F=G.Flight;
        const auto Motion=G.TransitPresentation();
        const auto EdgeCue=Edge.Poll(Motion);
        const bool Run=G.Started&&!G.Blocked(), Moored=!F.State.Dock.IsEmpty();
        const bool Active=Run&&Armed&&Session==Motion.Epoch&&Delta>0&&Delta<.35f;
        const bool SameView=Sit==G.Seated&&Outer==G.External;
        const float dt=FMath::Clamp(Delta,.001f,.15f);
        const int Pending=C.PendingUnits();
        const bool Busy=C.Busy(),Bearing=Busy&&C.CarrierVisible&&C.HasCarrier()&&
            (!C.TransferOutbound()||C.UnloadPhase()==FWayfarerCargo::EUnloadPhase::LoadedTrip);
        Target X;uint32 One=0;
        if(Active){
            if(!Moored&&Home&&F.Cruise)One|=Release;
            if(Moored&&!Home&&Moving)One|=Capture;
            if(!Busy&&Cart)One|=Park;
            if(Busy&&!Cart)One|=Winch;
            if(Busy&&Cart&&Units>Pending)One|=Drop;
            if(Bearing&&!Carrying)One|=Latch;
            if(G.Seated&&!Sit&&!Outer)One|=Chair;
            if(!G.Seated&&!G.External&&SameView){
                const FVector3f D=G.Feet-Foot;
                const float StrideDelta=FMath::Sqrt(D.X*D.X+D.Z*D.Z);
                if(StrideDelta<.8f&&StrideDelta>dt*.32f){
                    Stride+=StrideDelta;
                    if(Stride>=.98f){Stride-=.98f;One|=Step;}
                }
            }else Stride=.56f;
            using KindOfCue=WFTransitPresentation::ECue;
            switch(EdgeCue){
                case KindOfCue::ChargeStarted:One|=Align;break;
                case KindOfCue::CruiseStarted:One|=Boost;break;
                case KindOfCue::ExitStarted:One|=Brakes;break;
                case KindOfCue::ExitCompleted:One|=Relock;break;
                case KindOfCue::Interrupted:One|=Stop;break;
                default:break;
            }
        }
        X.Power=Run?1.f:0.f;X.Fan=G.External?.32f:(G.Seated?.89f:1.05f);
        float V=0,Hyd=0;
        if(Active&&Cart&&Busy&&C.RoverVisible&&!C.Waiting){
            const float shift=(Truck-C.RoverPosition).Size();
            V=shift<2.f?FMath::Clamp(shift/(dt*4.4f),0.f,1.f):0.f;
            const float TurnSpeed=FMath::Abs(C.ReceiveYaw-Turn)/dt;
            if(TurnSpeed<210.f)V=FMath::Max(V,FMath::Min(TurnSpeed*.0037f,.61f));
            Hyd=FMath::Clamp((FMath::Abs(Slide-C.Retract)*.5f+FMath::Abs(Door-C.GateHeight)*.38f+
                FMath::Abs(Deck-C.LiftHeight)*.75f)/dt,0.f,1.f);
            if(Bearing&&Carrying){
                const float stroke=(C.ToolTarget-C.RoverPosition-LastFork).Size();
                if(stroke<.50f) Hyd=FMath::Max(Hyd,FMath::Clamp(stroke/(2.6f*dt),0.f,.825f));
            }
        }
        WheelRPM=FMath::FInterpTo(WheelRPM,V,dt,12);
        Press=FMath::FInterpTo(Press,Hyd,dt,14);
        X.Wheel=WheelRPM;X.Jack=Press;X.Load=Bearing?1.f:0.f;
        FVector Ear(0,0,150);FRotator Look=FRotator::ZeroRotator;
        if(Rig.Player)if(auto* PC=Cast<APlayerController>(Rig.Player->GetController()))PC->GetPlayerViewPoint(Ear,Look);
        const auto P=C.RoverPosition;
        FVector Path=FVector(P.Z*100,P.X*100,P.Y*100+69.f)-Ear;
        const float Range=Path.Size()*.01f;
        X.Pan=.53f*FVector::DotProduct(FRotationMatrix(Look).GetUnitAxis(EAxis::Y),Path.GetSafeNormal());
        X.Near=G.External?.58f:FMath::Clamp(1.28f/(1.f+Range*.096f),.26f,1.1f);
        const float SpeedNow=FMath::Abs(F.Speed), LocalSpeed=FMath::Min(180.f,SpeedNow);
        if(!Moored&&Run&&!F.SaveFailed){
            const bool Excited=Motion.Animate && Motion.QuantumPhase==TEXT("cruise");
            const bool Charge=Motion.Animate && Motion.Phase==TEXT("charge");
            const bool Exit=Motion.Animate && Motion.Phase==TEXT("exit");
            float Acc=Active&&SpeedNow<40000&&Speed<40000?(SpeedNow-Speed)/dt:0.f;
            BoostHold=FMath::FInterpTo(BoostHold,FMath::Clamp(Acc*.045f,0.f,1.f),dt,4);
            BrakeHold=FMath::FInterpTo(BrakeHold,FMath::Clamp(-Acc*.047f,0.f,1.f),dt,3);
            const float Throttle=FMath::Max(F.MainDriveOrder,BoostHold);
            X.Flow=Excited?.83f:Exit?.66f*(1.f-Motion.PhaseProgress):0.f;
            X.Ramp=Charge?(.24f+.76f*Motion.PhaseProgress):Excited?.36f:Exit?.47f*(1.-Motion.PhaseProgress):0.f;
            X.Turbine=(.12f+.30f*LocalSpeed/180.f+.53f*Throttle+.31f*BrakeHold+.18f*F.ManeuverOrder.Size())*(G.External?1.16f:.87f);
            if(Excited)X.Turbine*=.37f;
            if(F.Docking){
                const float Spin=Active?FMath::Abs(FMath::FindDeltaAngleRadians(Yaw,float(F.State.Yaw)))/dt:0.f;
                X.Dock=.14f+.52f*FMath::Min(1.f,LocalSpeed/28.f)+.30f*FMath::Min(1.f,Spin/.65f);
            }
            X.Glint=BrakeHold*.58f;
            X.Brake=Excited||Exit?0.f:BrakeHold*FMath::Clamp(SpeedNow/58.f,.08f,1.f);
        }else{BoostHold=BrakeHold=0;}
        if(Rig.Stations){
            const auto& Site=Rig.Stations->FlightSpace().LocalContext;
            const float DoorPhase=Rig.Stations->FrontGate(Site);
            const float Open=DoorPhase*DoorPhase*(3.f-2.f*DoorPhase);
            if(Active&&Site==LastPort&&!Site.IsEmpty()&&FMath::Abs(Open-LastGate)<.35f){
                // Mute distant gates. A passenger doesn't hear sound across space.
                const float RangeCM=FVector::Distance(G.NavigationPosition(),AWayfarerWorld::Port(Site));
                X.Gate=FMath::Clamp(FMath::Abs(Open-LastGate)/dt,0.f,1.f)*(1.f-FMath::SmoothStep(95.f,1380.f,RangeCM));
            }
            LastPort=Site;LastGate=Open;
        }
        if(Run||Mixer){
            if(!Mixer)create(Rig);
            Mixer->push(X,One);
        }
        Armed=Run;Session=Motion.Epoch;Truck=C.RoverPosition;Deck=C.LiftHeight;Door=C.GateHeight;Slide=C.Retract;
        Units=Pending;Foot=G.Feet;Cart=Busy;Carrying=Bearing;Home=Moored;Speed=SpeedNow;Sit=G.Seated;Outer=G.External;
        Moving=F.Docking||F.Cruise;
        Yaw=F.State.Yaw;LastFork=C.ToolTarget-C.RoverPosition;Turn=C.ReceiveYaw;
    }
};
static TMap<AWayfarerGameRuntime*,Listener> Cabins;
void Tick(AWayfarerGameRuntime& Rig,float Seconds){
    if(!Rig.Game || !Rig.GetWorld() || !Rig.GetWorld()->AllowAudioPlayback() || IsRunningCommandlet())return;
    Cabins.FindOrAdd(&Rig).advance(Rig,Seconds);
}
void ReleaseListener(AWayfarerGameRuntime& Rig){
    if(auto* L=Cabins.Find(&Rig))if(auto* Source=L->Channel.Get())Source->Stop();
    Cabins.Remove(&Rig);
}
}
