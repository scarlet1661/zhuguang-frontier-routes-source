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
        M.pad(Mark,0,-1694,348,120,169,199,21,7);
        M.pad(HardSteel,0,-2200,160,939,-1,112,32,13);
        M.pad(HardSteel,578,-2359,1394,281,-1,174,62,23);
        M.pad(Edge,717,-2332,902,141,165,191,29,11);
        M.pad(HardSteel,1276,-2474,402,471,-1,211,54,22);
        M.pad(Mark,1276,-2446,305,193,201,221,32,9);
        const V2 Link(1256,-584);
        M.pad(HardSteel,628,-2054,Link.Size(),98,-1,73,22,15,FMath::Atan2(Link.Y,Link.X));
        M.pad(HardSteel,1277,-3950,177,2980,-1,84,41,16);
        // Recessed, segmented enamel faces, common spine and edge protectors.
        for(int Row=0;Row<3;++Row){
            const double H=-3044-878*Row;
            M.pad(HardSteel,1277,H,854,839,60,116,67,23);
            M.pad(Row==1?Edge:Mark,1277,H,765,759,110,141,59,10);
            M.pad(HardSteel,1277,H-82,602,130,136,152,12,4,.27*S);
            M.pad(Edge,826,H,75,836,30,145,25,8);
        }
        M.pad(HardSteel,1262,-5334,956,161,-1,132,36,21);
        M.pad(Edge,1255,-5331,665,84,126,150,20,6);
    }
    auto* Root=Owner.GetRootComponent();
    auto* C=M.mount(Owner,Root,Root,P,TEXT("RangeVane"));
    C->SetVisibility(false);
    return C;
}
