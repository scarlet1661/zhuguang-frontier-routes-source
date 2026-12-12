// Reuse the six surveyed storage rectangles on the two sides of the alley.
// Five bays on K01, the sixth is a spare slot in the original depot.
// The three runners at x = -49 / 0 / 49 cm rest on rubber-faced strips.
static void receivingBeds(AWayfarerWorld& Owner,USceneComponent* Room,Metal& M){
    const auto X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::UpVector;
    for(int j=0;j<3;++j)for(double d:{-1.,1.}){
        const auto Foot=V3(185.*d,2550.+200.*j,-163.5);
        M.place(Foot,X,Y,Z);
        M.pad(HardSteel,0,0,126,129,-.25,7,9,2.,0,Edge);
        M.pad(Primer,0,0,114,121,6.9,20,8,2.);
        M.pad(Edge,0,0,124,126,19.7,26.,9.,3.);
        for(double H:{-49.,0.,49.}){
            M.pad(HardSteel,0,H,122,19,25.6,30,4,1);
            M.pad(Seal,0,H,117,14,29.8,32,2,1);
        }
        M.place(Foot,X,Z,-Y);
        M.pad(Seal,0,13.,94.,11.,60.,61.5,2.,.4);
        M.pad(Mark,0,13.,52.,6.,61.4,62.,1.,.25);
        for(double l:{-1.,1.})M.pad(Edge,l*39.,13.,6.,6.,61.,62.,2.,.4);
        auto* Base=NewObject<UBoxComponent>(&Owner);
        Owner.AddInstanceComponent(Base);Base->SetupAttachment(Room);
        Base->SetMobility(EComponentMobility::Movable);
        Base->SetRelativeLocation(Foot+Z*16.);
        Base->SetBoxExtent(V3(62,63,16));
        Base->SetGenerateOverlapEvents(false);
        Base->SetCanEverAffectNavigation(false);
        Base->SetCollisionObjectType(ECC_WorldStatic);
        Base->SetCollisionResponseToAllChannels(ECR_Block);
        Base->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Base->RegisterComponent();
    }
}
