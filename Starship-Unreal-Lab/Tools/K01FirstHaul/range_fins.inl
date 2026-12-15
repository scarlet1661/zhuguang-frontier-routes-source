// The upper pair on every third range mark carries a dayboard, so its
// projected width and passing interval carry the approach motion. Fixed sizes;
// no camera-facing quads, animation clock, light gain, or forced exposure here.
UPrimitiveComponent* dayboard(AActor& Owner,bool Portside) {
    const float S=Portside?-1.f:1.f;
    const FLinearColor Paint=Portside?FLinearColor(.93f,.418f,.121f):FLinearColor(.122f,.59f,.63f);
    UMaterialInterface* P[Count]={};
    P[HardSteel]=facing(Owner,{.071f,.099f,.129f},{.016f,.023f,.034f},.44f,.38f);
    P[Edge]=facing(Owner,{.63f,.61f,.5f},{.184f,.177f,.139f},.51f,.35f);
    P[Mark]=facing(Owner,Paint,Paint*.34f,.58f,.17f);
    if(!P[HardSteel]||!P[Edge]||!P[Mark])return nullptr;
    Metal M;
    // Origin is the lamp. The hull of the original buoy reaches z=-1672.
    for(double Dir:{-1.,1.}) {
        M.place({0,0,0},{0,S,0},V3::UpVector,{Dir,0,0});
        M.pad(HardSteel,0,-1610,325,438,-1,182,51,19);
        // Both cheeks support the sensor collar. The colour is confined
        // to the sleeve on the instrument, visible on port and starboard.
        M.pad(Edge,0,-1767,282,35,174,185,8,3);
        M.pad(HardSteel,0,-1959,151,352,-1,99,32,13);
        M.pad(HardSteel,0,-2204,395,437,-1,182,58,20);
        M.pad(Mark,0,-2231,401,32,178,185,5,2);
        for(double d:{-1.,1.}){
            M.pad(Edge,d*99.,-1904,421.,44.,72.,131.,6.,3.,d*.992);
            M.pad(Edge,d*214.,-2219,44.,236.,-1.,152.,8.,3.);
        }
    }
    auto* Root=Owner.GetRootComponent();
    auto* C=M.mount(Owner,Root,Root,P,TEXT("RangeVane"));
    C->SetVisibility(false);
    return C;
}
