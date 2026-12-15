
// The walkway is a continuation of the real hangar. The operating gate,
// turnback barrier and interlock leaves all have a single moving parent.
static bool yardRoom(AWayfarerWorld& Owner,USceneComponent* Room,UFont* Font,UMaterialInterface** Finish,UMaterialInterface* Laminate){
    using A=HavenRoom;
    using D=Daybreak;
    constexpr double y=A::p,f=A::f;
    // The table-driven coating pack is cooked alongside M_Structural.
    UMaterialInterface* Concourse[Count];
    for(int j=0;j<Count;j++)Concourse[j]=Finish[j];
    auto* Tile=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayVitreous.M_WayVitreous"));
    auto* Rim=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayRim.M_WayRim"));

    auto* Cover=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayCanvas.M_WayCanvas"));
    auto* Pad=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WaySaddle.M_WaySaddle"));
    auto* Transit=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayTransit.M_WayTransit"));
    if(!Tile||!Rim||!Cover||!Pad||!Transit)return false;
    Concourse[Porcelain]=Tile;Concourse[Edge]=Rim;
    UMaterialInterface* Seat[Count];
    for(int j=0;j<Count;j++)Seat[j]=Concourse[j];
    Seat[Porcelain]=Cover;Seat[Glass]=Pad;
    UMaterialInterface* DeckCoat[Count];
    for(int j=0;j<Count;j++)DeckCoat[j]=Concourse[j];
    DeckCoat[Primer]=Transit;DeckCoat[Edge]=Finish[Primer];
    Metal Underfoot;A mat(Underfoot);mat.walkingMat();
    Underfoot.mount(Owner,Room,Room,DeckCoat,TEXT("YardRunner"));
    Metal Structure;A station(Structure);station.buildSpace();
    auto* quarters=Structure.mount(Owner,Room,Room,Concourse,TEXT("YardConcourse"));
    if(!quarters)return false;
    quarters->SetCastShadow(true);
    UMaterialInterface* GlassStock[Count];
    for(int j=0;j<Count;j++)GlassStock[j]=Finish[j];
    GlassStock[Glass]=Laminate;
    Metal Panes;A pane(Panes);pane.window(true);
    Panes.mount(Owner,Room,Room,GlassStock,TEXT("YardGlazing"))->SetCastShadow(false);
    Metal Ramps;A link(Ramps);link.stepRun();
    for(int i:{1,2}){
        auto* span=Ramps.mount(Owner,Room,Room,Concourse,TEXT("YardSteps"));
        span->SetRelativeLocationAndRotation(A::stairDatum(i)*100.,FRotator(0.,-90.,0.));
        span->SetCastShadow(true);
    }
    auto orientation=[](V3 axis){return FRotationMatrix::MakeFromXZ(axis,V3(0,0,1)).ToQuat();};
    A::deckBodies([&](V3 centre,V3 axis,V3 half,int){
        landsideBody(Owner,Room,centre,half,orientation(axis));});
    A::benches([&](V3 o,V3 a,V3,bool desk){
        Metal Bench;seathouse(Bench,desk);
        auto* unit=Bench.mount(Owner,Room,Room,Seat,TEXT("YardSeat"));
        unit->SetRelativeLocationAndRotation(o*100.+V3(0.,0.,.2),orientation(a));
        unit->SetCastShadow(true);
    });
    // Off shift. This model uses its own 1:1 datum with a quiet lens.
    UStaticMesh* Kit=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/FirstHaulLocks/SM_KitIssue.SM_KitIssue"));
    if(!Kit||Kit->GetStaticMaterials().IsEmpty())return false;
    auto* Store=NewObject<UStaticMeshComponent>(&Owner);
    Owner.AddInstanceComponent(Store);Store->SetupAttachment(Room);
    Store->SetMobility(EComponentMobility::Movable);
    Store->SetCanEverAffectNavigation(false);Store->SetGenerateOverlapEvents(false);
    Store->SetCollisionEnabled(ECollisionEnabled::NoCollision);Store->SetCastShadow(true);
    Store->SetStaticMesh(Kit);
    Store->SetRelativeLocationAndRotation(A::kitBase()*100.,FRotator(0.,-90.,0.));
    const FName Codes[Count]={TEXT("Seal"),TEXT("HardSteel"),TEXT("Primer"),TEXT("Porcelain"),
        TEXT("Edge"),TEXT("Mark"),TEXT("Glass"),TEXT("Lamp"),TEXT("Frost")};
    int series=0;
    for(const auto& Slot:Kit->GetStaticMaterials()){
        int channel=0;
        while(channel<Count&&Slot.MaterialSlotName!=Codes[channel])++channel;
        if(channel==Count)return false;
        Store->SetMaterial(series++,Concourse[channel]);
    }
    Store->RegisterComponent();
    A::illumination([&](V3 at,V3 target,double lux,double radius,bool warm){
        houseLamp(Owner,Room,at,target,lux,radius,warm);});
    Metal Grate; Arcade barrier(Grate);barrier.grate();
    auto* Rail=Grate.mount(Owner,Room,Room,Concourse,TEXT("YardScreen"));
    // Attach the collider *before* lowering the whole assembly.
    landsideBody(Owner,Rail,{-49.79,2.72,D::Floor+.78},{.113,12.052,.83});
    Rail->SetRelativeLocation({0.,0.,-192.});
    Owner.YardRail=Rail;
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
        auto* Leaf=Sheet.mount(Owner,Room,Room,Concourse,TEXT("YardAirlock"));
        landsideBody(Owner,Leaf,{A::hatch,y+.472*s,f+1.30},{.084,.473,1.306});
        Owner.YardLeaves.Add(Leaf);
    }
    const FLinearColor Ink(.81f,.786f,.664f,1.f);
    plate(Owner,Room,Room,Font,TEXT("换班厅"),{-4885.,y*100.,182.},{1,0,0},184.,36.,Ink);
    plate(Owner,Room,Room,Font,TEXT("机库"),{-5637.,y*100.,146.},{-1,0,0},136.,32.,Ink);
    Owner.HavenNotice=plate(Owner,Room,Room,Font,TEXT("启明港"),{-13000.,y*100.,(A::g+2.64)*100.},{1,0,0},636.,171.,Ink);
    return Owner.HavenNotice!=nullptr;
}
