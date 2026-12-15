
// The walkway is a continuation of the real hangar. The operating gate,
// turnback barrier and interlock leaves all have a single moving parent.
static bool publicRoom(AWayfarerWorld& Owner,USceneComponent* Room,UFont* Font,UMaterialInterface** Finish,UMaterialInterface* Body,UMaterialInterface* Laminate){
    using A=Arcade;
    using D=Daybreak;
    constexpr double y=A::p,f=A::f,g=A::g;
    // The table-driven coating pack is cooked alongside M_Structural.
    UMaterialInterface* Concourse[Count];
    for(int j=0;j<Count;j++)Concourse[j]=Finish[j];
    auto* Tile=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayVitreous.M_WayVitreous"));
    auto* Rim=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayRim.M_WayRim"));
    auto* Runner=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayTransit.M_WayTransit"));
    auto* Cover=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayCanvas.M_WayCanvas"));
    auto* Pad=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WaySaddle.M_WaySaddle"));
    if(!Tile||!Rim||!Runner||!Cover||!Pad)return false;
    Concourse[Porcelain]=Tile;Concourse[Edge]=Rim;
    UMaterialInterface* Seat[Count];
    UMaterialInterface* Bed[Count];
    for(int j=0;j<Count;j++)Bed[j]=Seat[j]=Concourse[j];
    Seat[Porcelain]=Cover;Seat[Glass]=Pad;
    Bed[Primer]=Runner;
    Metal Floors;Arcade floorSkin(Floors);floorSkin.floorFinish();
    Floors.mount(Owner,Room,Room,Bed,TEXT("TransitDeck"));
    Metal Skin;Arcade ready(Skin);ready.build();
    Skin.mount(Owner,Room,Room,Concourse,TEXT("RelayConcourse"))->SetCastShadow(true);
    Metal Guard;Arcade glass(Guard);glass.guardLites();
    UMaterialInterface* GlassStock[Count];
    for(int j=0;j<Count;j++)GlassStock[j]=Finish[j];
    GlassStock[Glass]=Laminate;
    Guard.mount(Owner,Room,Room,GlassStock,TEXT("RelayBridgeGlass"))->SetCastShadow(false);
    Metal Grate; Arcade barrier(Grate);barrier.grate();
    auto* Rail=Grate.mount(Owner,Room,Room,Concourse,TEXT("RelayScreen"));
    // Attach the collider *before* lowering the whole assembly.
    landsideBody(Owner,Rail,{-49.79,2.72,D::Floor+.78},{.113,12.052,.83});
    Rail->SetRelativeLocation({0.,0.,-192.});
    Owner.ApronRail=Rail;
    UMaterialInterface* Vendor[Count];
    for(int j=0;j<Count;j++)Vendor[j]=Finish[j];
    const auto coat=[&](int key,FLinearColor tint,float Rough,float Metallic){
        auto* paint=UMaterialInstanceDynamic::Create(Body,&Owner);
        paint->SetScalarParameterValue(TEXT("Roughness"),Rough);
        paint->SetScalarParameterValue(TEXT("Metallic"),Metallic);
        paint->SetVectorParameterValue(TEXT("Tint"),tint);
        Vendor[key]=paint;
    };
    coat(Porcelain,{.381f,.375f,.33f},.439f,.187f);
    coat(Mark,{.674f,.187f,.036f},.48f,.128f);
    for(int j=0;j<2;j++)for(int piece=0;piece<8;piece++){
        Metal Car;
        if(piece<2)railTruck(Car,piece);
        else portHoist(Car,(piece-2)%3);
        auto* motor=Car.mount(Owner,Room,Room,Vendor,TEXT("TankerTransfer"));
        if(!motor)return false;
        motor->SetCastShadow(true);
        Owner.HallTrucks.Add(motor);
    }
    Owner.RouteTrucks();
    auto block=[&](V3 centre,V3 half){landsideBody(Owner,Room,centre,half);};
    block({-48.66,0.,D::Floor-.274},{.97,14.71,.273});
    block({-56.15,y-.03,f-.26},{6.865,2.401,.259});
    block({-49.55,-14.07,D::Floor+.74},{.29,.721,.96});
    for(double s:{-1.,1.}){
        // Apron side closures land on the existing 97.7 cm gap.
        block({-49.20,s*14.40,D::Floor+.81},{.58,.35,.88});
        block({-56.12,y+s*2.,f+1.68},{6.977,.163,1.962});
        block({A::hatch,y+1.491*s,f+1.252},{.199,.555,1.382});
        Metal Sheet;Arcade pair(Sheet);pair.leaf(s);
        auto* Leaf=Sheet.mount(Owner,Room,Room,Concourse,TEXT("RelayAirlock"));
        landsideBody(Owner,Leaf,{A::hatch,y+.472*s,f+1.30},{.084,.473,1.306});
        Owner.PassLeaves.Add(Leaf);
    }
    // Four shallow ramps keep the travelling eye steady, follow every
    // landing and meet the next riser without lips. Step faces still exist.
    for(int j=0;j<4;j++){
        const double rise=16.*D::Rise,run=D::Tread*16.;
        const double x=-D::stepAt(16*j),z=f+rise*j;
        const double len=FMath::Sqrt(run*run+rise*rise);
        const FQuat pitch(V3::YAxisVector,FMath::Atan2(rise,run));
        V3 centre(x-run*.5,y,z+rise*.5);
        // Coplanar ends on the landings, no camera bump under the risers.
        landsideBody(Owner,Room,centre-pitch.RotateVector({0,0,.19}),{.5*len+.016,1.984,.19},pitch);
        V3 landing(x-run-D::Break*.5,y,z+rise);
        block(landing-V3(0,0,.18),{D::Break*.5+.021,1.977,.18});
        for(double s:{-1.,1.}){
            landsideBody(Owner,Room,centre+V3(0,s*1.967,1.187),{.5*len+.617,.116,1.967},pitch);
            block(landing+V3(0,s*1.967,1.27),{D::Break*.5+.08,.116,1.93});
        }
    }
    const double start=D::stepAt(D::Steps);
    const double mid=-(130.+start)*.5,half=(130.-start)*.5;
    block({mid,y,g-.19},{half+.028,2.47,.223});
    block({-145.,y,g-.19},{15.,A::course,.239});

    for(double s:{-1.,1.}){
        block({mid,y+2.32*s,g+.91},{half+.058,.136,1.16});
        block({-130.48,y+s*(A::course+2.387)*.5,g+.92},{.297,(A::course-2.387)*.5,1.181});
        block({-145.,y+(A::course-.18)*s,g+3.417},{15.01,.294,3.61});
    }
    block({-159.,y,g+3.612},{.354,A::course,3.781});
    for(double i:{-157.7,-132.6})for(int j=-3;j<1;j++)
        block({i,(j+.5)*11.,g+3.5},{1.141,1.31,3.58});
    for(double d:{-1.,1.}){
        block({-157.76,y+15.102*d,g+1.881},{1.265,4.253,1.882});
        block({A::benchX-1.25,y+6.15*d,g+1.159},{.30,3.708,1.13});
    }
    for(double d:{-1.,1.})block({-157.66,y+d*5.452,g+1.025},{1.135,2.92,1.02});
    Arcade::lighting([&](V3 at,V3 target,double lux,double radius,bool warm){
        houseLamp(Owner,Room,at,target,lux,radius,warm);
    });
    for(double t:{-6.15,6.15}){
        Metal Bench;
        seathouse(Bench,t<0.);
        auto* Island=Bench.mount(Owner,Room,Room,Seat,TEXT("SkyLog"));
        Island->SetRelativeLocation({A::benchX*100.,(y+t)*100.,(g+.05)*100.});
        Island->SetCastShadow(true);
        const double endY=t<0.?3.3091:1.9584;
        const double centreY=y+t+(endY-3.3179)*.5;
        const double sizeY=(endY+3.3179)*.5;
        block({A::benchX-.19,centreY,g+.648},{.495,sizeY,.627});
        block({A::benchX+.31,centreY,g+.403},{.281,sizeY,.366});
    }
    // Low lintel labels belong to fixed shrouds. The hall notice is
    // refreshed on the inventory event, never on a prediction or wallet delta.
    const FLinearColor Ink(.81f,.786f,.664f,1.f);
    plate(Owner,Room,Room,Font,TEXT("转运厅"),{-4885.,y*100.,182.},{1,0,0},184.,36.,Ink);
    plate(Owner,Room,Room,Font,TEXT("机库"),{-5637.,y*100.,146.},{-1,0,0},136.,32.,Ink);
    for(double x:{-start,-130.}){
        plate(Owner,Room,Room,Font,TEXT("转运厅"),{(x+.411)*100.,y*100.,(g+2.851)*100.},{1,0,0},145.,27.,Ink);
        plate(Owner,Room,Room,Font,TEXT("机库"),{(x-.411)*100.,y*100.,(g+2.851)*100.},{-1,0,0},132.,27.,Ink);
    }
    Owner.StationNotice=plate(Owner,Room,Room,Font,TEXT("观测值班"),{-15846.,y*100.,1065.},{1,0,0},366.,163.,Ink);
    return Owner.StationNotice!=nullptr;
}
