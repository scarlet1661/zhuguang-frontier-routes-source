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
    auto HasHead=[](int i){return i==1||i==4||i==6||i==8;};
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
            // Web faces sit behind the seats. Carry the rolled channel through
            // both the gusset and the upper chord instead of stopping in air.
            const V2 Branch(Centre-U(i+k),(z+end)*.5-Top);
            const double slope=FMath::Atan2(Branch.Y,Branch.X);
            for(double face:{-1.,1.}){
                M.place(P(0,0),X,Z,Y*face);
                const V2 at=V2(U(i+k),Top)+Branch*.5;
                M.pad(HardSteel,at.X,at.Y,Branch.Size()-31,24,33,37,6,1.2,slope);
                M.pad(Primer,at.X,at.Y,Branch.Size()-111,11.2,36,39,3,1,slope);
            }
        }
        for(double s:{-1.,1.}){
            M.place(P(0,0),X,Z,Y*s);
            const double heel=(z+end)*.5, slope=FMath::Atan2(end-z,Pitch);
            // Flanged lower box, access cover and the fastened stirrup at its node.
            M.pad(Seal,Centre,heel,Pitch-38,34,55.,60.,4,1,slope);
            M.pad(Primer,Centre,heel,Pitch-70,21,59.,62.,4,1,slope);
            M.pad(HardSteel,Centre,heel+9,179,99,27.,67.,20,7,slope);
            M.pad(Edge,Centre,heel+9,153,78,66.,73.,15,5,slope);
            M.pad(Primer,Centre,heel+11,126,59,72.,75.,13,1.2,slope);
            M.pad(Seal,Centre,heel+9,64,23,74,78,6,1.5,slope);
            M.pad(Edge,Centre,heel+9,51,10,77,79,2,.6,slope);
            for(int d:{-1,1})for(int f:{-1,1})
                M.pad(HardSteel,Centre+d*50,heel+10+f*16,9,9,74,80,3,1);
            for(int d:{-1,1}) {
                M.pad(Edge,Centre+d*297,heel+d*297*FMath::Tan(slope),26,53,55,65,4,2,slope);
                M.pad(HardSteel,Centre+d*297,heel+d*297*FMath::Tan(slope),12,18,64,67,3,1,slope);
            }
            // The top cover terminates inside the shoe at each end. No lamp
            // under a larger lamp and no cut-off face on a port turn.
            const double L=x+(HasHead(i)?61.:43.),R=U(i+1)-(HasHead(i+1)?61.:43.);
            const double w=R-L,m=(R+L)*.5;
            M.pad(Seal,m,Top,w,45.,76.,82.,5,2);
            M.pad(Mark,m,Top,w-16.,13.,81.,84.,2,1);
            M.pad(Edge,m,Top+29,w-6,6,75,82,1,1);
            for(int d:{-1,1}) {
                M.pad(Edge,m+d*(w*.39),Top-17,114,6,81,85,2,1);
                M.pad(HardSteel,m+d*(w*.36),Top,17,57,76,88,3,1);
            }
            if(!HasHead(i)){
                // Small clear lens recessed into the flange. No nested sign stack.
                M.pad(Seal,x,Top,109.,19.,74.,83.,6.,1.);
                M.pad(i%2==0?Lamp:Frost,x,Top,92.,6.,82.5,83.9,2.,.5);
            }
        }
    }
    // Tapered lead-in heads. Narrow azimuth marks are visible at the bow as
    // well as while backing towards the door. These are navigation lights,
    // not work floodlights. Their shoulders sit inside the joint, never mid-air.
    for(int i=1;i<=N;i++){
        if(!HasHead(i))continue;
        const double x=U(i);
        const double upper=i==8?463.:i==1?534.:400.;
        DoubleWeb(HardSteel,x,Heel(i)-19.,x,upper,173,130,21,11);
        Contact(x,Heel(i)-19.,x,upper,178,140);
        for(double d:{-1.,1.}){
            M.place(P(x,0),Y,Z,X*d);
            // A steel cowl straddles the working head. Only the recessed
            // aperture is emissive. A narrow side strip remains visible in
            // cross-traffic. The steelwork below is deliberately bare.
            M.pad(Primer,0,upper-41,153,149,58.,91.,12.,5.,0,Edge);
            M.pad(Seal,0,upper-57,39,98,89.,94.,6.,1.);
            M.pad(Side>0?Lamp:Frost,0,upper-57,19,84,93.,95.,4.,1.);
            M.pad(HardSteel,0,upper+26,166,18,66.,107.,3.,2.);
            M.place(P(x,0),X,Z,Y*d);
            M.pad(HardSteel,0,upper-38,141,154,77,96,9,5);
            M.pad(Seal,0,upper-49,41,122,95,101,4,1);
            M.pad(Side>0?Lamp:Frost,0,upper-49,19,89,100,102,3,1);
            M.pad(Edge,0,Heel(i)+14.,153,28,61.,88.,5.,1.5);
            double gap=upper-115.-(Heel(i)+28.);
            if(gap>30.){
                M.pad(Edge,0,Heel(i)+28.+gap*.5,26,gap,63,76,2,1);
            }
        }
    }
}
