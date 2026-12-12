// Alignment lights and their load path. Coordinates are in the hangar's frame,
// not in the ship's sky. With the 27 m offsets, the approach is over 50 m
// wide even at the lamps. True solid chords participate in manual-flight sweeps.
static void leadIn(AWayfarerWorld& Owner,USceneComponent* Room,Metal& M,int Side){
    const V3 X=V3::XAxisVector,Z=V3::UpVector,Y(0.,Side,0.);
    const double BeamY=2770.,Start=4920.,Pitch=1035.;
    const auto P=[&](double x,double z,double Out=0.){return X*x+Y*(BeamY+Out)+Z*z;};
    auto Contact=[&](double ax,double az,double bx,double bz,double width,double height){
        const V3 Delta=P(bx,bz)-P(ax,az);
        auto* Volume=NewObject<UBoxComponent>(&Owner);
        Owner.AddInstanceComponent(Volume);Volume->SetupAttachment(Room);
        Volume->SetMobility(EComponentMobility::Movable);
        Volume->SetBoxExtent(V3(Delta.Size(),width,height)*.5);
        Volume->SetRelativeLocationAndRotation((P(ax,az)+P(bx,bz))*.5,Delta.Rotation());
        Volume->SetCanEverAffectNavigation(false);
        Volume->SetGenerateOverlapEvents(false);
        Volume->SetCollisionObjectType(ECC_WorldStatic);
        Volume->SetCollisionResponseToAllChannels(ECR_Block);
        Volume->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Volume->ComponentTags.Add(TEXT("FreightRange"));
        Volume->RegisterComponent();
    };
    auto DoubleWeb=[&](int Mat,double ax,double az,double bx,double bz,double W,double H,double r,double chamfer){
        const double dx=bx-ax,dz=bz-az,L=FMath::Sqrt(dx*dx+dz*dz),A=FMath::Atan2(dz,dx);
        for(double Face:{-1.,1.}){
            M.place(P(0,0),X,Z,Y*Face);
            M.pad(Mat,(ax+bx)*.5,(az+bz)*.5,L,H,0,W*.5,r,chamfer,A,Edge);
        }
    };
    // Broad knee at the portal, tapered lattice outside it. A continuous dark
    // conduit and the folded light shield turn a triangular rack into a single beam.
    const int N=8;
    auto U=[&](int i){return Start+i*Pitch;};
    auto Heel=[](int i){return -135.+FMath::Min(i,5)*44.;};
    constexpr double Top=274.;
    DoubleWeb(HardSteel,Start,615.,U(1)+34.,Top,146,129,18,11);
    Contact(Start,615.,U(1),Top,146,129);
    DoubleWeb(Primer,Start,Top,U(N),Top,154,81,23,16);
    Contact(Start,Top,U(N),Top,154,81);
    for(int i=0;i<N;++i){
        const double x=U(i),z=Heel(i),end=Heel(i+1);
        DoubleWeb(HardSteel,x-9.,z,U(i+1)+9.,end,113,62,8,8);
        Contact(x,z,U(i+1),end,113,62);
        // Warren web with a single shoe at each vertex. Cross-members are
        // recessed so that a pilot sees daylight through the boom on a turn.
        const double Centre=x+Pitch*.5;
        for(int k:{0,1}){
            DoubleWeb(Edge,U(i+k),Top,Centre,(z+end)*.5,68,40,8,4);
            Contact(U(i+k),Top,Centre,(z+end)*.5,68,40);
        }
        for(double s:{-1.,1.}){
            M.place(P(0,0),X,Z,Y*s);
            M.pad(Edge,Centre,(z+end)*.5,155,81,53.,68.,15,5,FMath::Atan2(end-z,Pitch));
            M.pad(Seal,Centre,Top,Pitch-30.,39.,76.,82.,8,2);
            M.pad(Mark,Centre,Top,Pitch-60.,11.,81.,84.,2,1);
            M.pad(HardSteel,x+49,Top,97,97,76.,94.,16.,6.);
            M.pad(Edge,x+49,Top,59,69,93.,99.,13.,5.);
            M.pad(i%2==0?Lamp:Frost,x+49,Top,34,52,98.,101.,7.,2.);
        }
    }
    // Tapered lead-in heads. Narrow azimuth marks are visible at the bow as
    // well as while backing towards the door. These are navigation lights,
    // not work floodlights. Their shoulders sit inside the joint, never mid-air.
    for(int i:{1,4,6,8}){
        const double x=U(i);
        const double upper=i==8?463.:i==1?534.:400.;
        DoubleWeb(HardSteel,x,Heel(i)-19.,x,upper,173,130,21,11);
        Contact(x,Heel(i)-19.,x,upper,178,140);
        for(double d:{-1.,1.}){
            M.place(P(x,0),Y,Z,X*d);
            M.pad(Primer,0,upper-66,209,201,60.,90.,33.,13.,0,Edge);
            M.pad(Seal,0,upper-64,151,145,89,114.,22,8.);
            M.pad(Mark,0,upper-67,136,117,113,117.,16.,3.);
            M.pad(Side>0?Lamp:Frost,0,upper-65,70,91,116.,123.,13,4.);
            M.pad(HardSteel,0,upper+22,215,31,66.,142.,8,5);
            M.place(P(x,0),X,Z,Y*d);
            M.pad(Edge,0,upper-68,157,188,85,99,19,9);
            M.pad(Seal,0,upper-68,115,139,98,110,16,6);
            M.pad(Side>0?Lamp:Frost,0,upper-68,50,104,109,115,10,4);
            for(int k=0;k<2;k++)
                M.pad(Mark,0,Heel(i)+35.+44.*k,99,30,85.,88.,5,2,-.30);
        }
    }
}
