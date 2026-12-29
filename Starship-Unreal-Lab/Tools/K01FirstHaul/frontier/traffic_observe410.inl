// T0080. Test client only. Counters are taken after the real pose and mesh
// work, once per tick. No keys, actor names, transforms or handles leave UE.
struct FPass410 {
    struct FMark {
        uint32 Actor=0;
        int32 Old=-1,Changed=-999,DetailAt=-999;
        bool Fine=false;
        FVector Spot{},Smooth{};
    };
    TMap<FString,FMark> marks;
    uint64 last=0;
    int32 count=0,gaps=0,empty=0,unlit=0,torn=0,swap=0,flap=0,identity=0,up=0,down=0;
    int32 closest=0,farthestCount=0,detail=0,fewest=12,held=0,firstPairMiss=0,meshChanges=0,hot=0,turns=0;
    double jump=0.,error=0.,step=0.,lag=0.,angle=0.;
    bool active=false;
    void sample(float dt){
        if(!active||last==GFrameCounter)return;
        if(last&&GFrameCounter!=last+1)++gaps;
        last=GFrameCounter;
        ++count;
        if(!Link){++empty;return;}
        int32 visible=0,nearShips=0,distant=0,fine=0,better=0,lower=0,pending=0;
        double m0=1.e9,m1=1.e9;
        bool l0=false,l1=false;
        FVector eye=FVector::ZeroVector;
        double factor=1.;
        if(Owner.IsValid()){
            if(auto* pc=Owner->GetWorld()->GetFirstPlayerController())if(pc->PlayerCameraManager){
                eye=pc->PlayerCameraManager->GetCameraLocation();
                factor=FMath::Min(1.,FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(double(pc->PlayerCameraManager->GetFOVAngle()),5.,150.)*.5))/.7813);
                const double yaw=FMath::Abs(pc->PlayerCameraManager->GetCameraRotation().Yaw);
                if(yaw>15.)++turns;
                angle=FMath::Max(angle,yaw);
            }
        }
        for(auto& e:Link->Peers){
            auto& p=e.Value;
            if(!p.Kit||!p.Actor.IsValid()||p.Actor->IsHidden())continue;
            auto& kit=*p.Kit;
            auto& g=kit.Glow;
            auto& a=*p.Actor.Get();
            const FVector point=a.GetActorLocation()*.01;
            const double range=(a.GetActorLocation()-eye).Size()*.01;
            const bool valid=g.Housing&&g.Housing->IsRegistered()&&g.Housing->IsVisible()
                             &&g.Housing->GetStaticMesh()&&kit.Level>=0&&kit.Next>=kit.Plan->Hull;
            if(valid)++visible;
            const bool light=valid&&g.Lamp.IsValid()&&g.Housing->GetMaterial(g.Slot)==g.Lamp.Get()&&g.Lamped>0.f;
            if(!light)++unlit;
            if(light&&g.Lamped>1.01f)++hot;
            if(range<m0){m1=m0;l1=l0;m0=range;l0=light;}
            else if(range<m1){m1=range;l1=light;}
            const int32 wanted=Traffic64::FBand::Skin(kit.Level,range*factor);
            if(wanted!=kit.Level)++pending;
            if(!kit.Heavy.Num()||kit.Broken)++torn;
            for(const auto& h:kit.Heavy){
                if(!h.Part||!h.Part->IsRegistered()||!h.Part->GetStaticMesh()
                   ||h.Part->GetStaticMesh()!=h.Work->Pick(h.Skin,kit.Level)){++torn;break;}
            }
            if(kit.Level==0)++nearShips;
            if(kit.Level==2)++distant;
            if(kit.FineOn)++fine;
            auto& old=marks.FindOrAdd(e.Key);
            if(old.Old>=0){
                if(old.Actor!=a.GetUniqueID())++identity;
                if(kit.Level!=old.Old||kit.FineOn!=old.Fine){
                    ++swap;
                    if(kit.Level!=old.Old)++meshChanges;
                    if(kit.Level!=old.Old){
                        if(count-old.Changed<=1)++flap;
                        old.Changed=count;
                    }
                    if(kit.FineOn!=old.Fine){
                        if(count-old.DetailAt<=1)++flap;
                        old.DetailAt=count;
                    }
                    if(kit.Level<old.Old)++better;
                    if(kit.Level>old.Old)++lower;
                }
                const double travelled=FVector::Distance(point,old.Spot);
                const double filtered=FVector::Distance(p.Filtered,old.Smooth);
                error=FMath::Max(error,FMath::Abs(travelled-filtered));
                step=FMath::Max(step,travelled);
                if(dt>.0001f)jump=FMath::Max(jump,travelled/double(dt));
            }
            lag=FMath::Max(lag,FVector::Distance(p.Position,p.Filtered));
            old.Actor=a.GetUniqueID();old.Old=kit.Level;old.Fine=kit.FineOn;
            old.Spot=point;old.Smooth=p.Filtered;
        }
        if(visible!=12)++empty;
        if(!l0||!l1)++firstPairMiss;
        fewest=FMath::Min(fewest,visible);
        closest=FMath::Max(closest,nearShips);
        farthestCount=FMath::Max(farthestCount,distant);
        detail=FMath::Max(detail,fine);
        up=FMath::Max(up,better);
        down=FMath::Max(down,lower);
        held=FMath::Max(held,pending);
    }
    void readout(Map& packet){
        Map s=Make({});
        Set(s,"ticks",count);Set(s,"missed",gaps);Set(s,"blank",empty);Set(s,"minimum",fewest);
        Set(s,"nearestDark",firstPairMiss);Set(s,"unlit",unlit);Set(s,"wrongMesh",torn);
        Set(s,"swaps",swap);Set(s,"levels",meshChanges);Set(s,"repeat",flap);Set(s,"replaced",identity);
        Set(s,"maxUps",up);Set(s,"maxDowns",down);Set(s,"maxPending",held);
        Set(s,"maxClose",closest);Set(s,"maxFar",farthestCount);Set(s,"maxDetail",detail);
        Set(s,"speed",jump);Set(s,"pointStep",step);Set(s,"residual",error);Set(s,"lag",lag);
        Set(s,"actors",marks.Num());Set(s,"turnFrames",turns);Set(s,"maxAngle",angle);Set(s,"pulses",hot);
        packet->SetObjectField(TEXT("pass410"),s);
        *this=FPass410{};
        active=Link&&Link->Peers.Num()==12;
    }
};
static FPass410 Pass410;
