// The berth identifier is the mouth of the receiving hangar. A white work
// light or a lit tram must not be confused with the paired aquamarine cuts.
// These are fixed alignment marks; shutter state still comes from the doors.
static void rangeGlass(Metal& Body,Metal& Light,int Side) {
    const V3 Out(1.,0.,0.),Right(0.,double(Side),0.),Up(0.,0.,1.);
    for(Metal* Panel:{&Body,&Light})Panel->place({4870.,0.,0.},Right,Up,Out);
    // Mill the two sighting cleats along the existing dovetail and shoulder.
    // All sockets lie outboard of the moving aperture (1403,1434). The
    // three-lamp service port at 494 remains accessible between them.
    auto cleat=[&](double x,double z,double angle,double length,int count) {
        const double dx=FMath::Cos(angle),dz=FMath::Sin(angle);
        const double pitch=(length-32.)/count;
        Body.pad(HardSteel,x,z,length,109.,145.,225.,12.,5.,angle,Edge);
        Body.pad(Seal,x,z,length-14.,95.,224.,228.,10.,2.,angle);
        // Baffles sit higher than the inset glass. The two short returns
        // are visible edge on when the ship swings past the threshold.
        for(int s:{-1,1}){
            Body.pad(Edge,x-46.*s*dz,z+46.*s*dx,length-16.,6.,221.,239.,1.,1.,angle);
            double off=s*(length*.5-9.);
            Body.pad(Primer,x+off*dx,z+off*dz,13.,93.,222.,237.,3.,2.,angle);
        }
        for(int i=0;i<count;i++){
            const double u=(i+.5-.5*count)*pitch;
            Light.pad(Frost,x+dx*u,z+dz*u,pitch-7.,70.,227.,231.,6.,2.,angle);
        }
    };
    cleat(1549.,126.,UE_HALF_PI,462.,3);
    cleat(1549.,1032.,UE_HALF_PI,564.,3);
    cleat(1436.,1467.,-UE_PI*.25,287.,2);
}
