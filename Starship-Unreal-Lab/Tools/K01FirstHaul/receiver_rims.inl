// Return the outer annulus to the existing 6.60 m receiver at the last
// machined lip. Each dish retains its own axis, tripod and original drive.
// Extend on the same focus as the existing feed with a short folded wind rim.
const double Limit=(a==0.?548.:445.);
auto depth=[](double r){return 123.+(r*r-330.*330.)/(4.*248.);};
for(int i=0;i<32;i++){
    const double u=i*UE_PI/16.,v=(i+1)*UE_PI/16.;
    auto band=[&](int mat,double l,double h,double r,double j,const V3& dir){
        M.Sections[mat].quad(Ring(l,u,h),Ring(r,u,j),Ring(r,v,j),Ring(l,v,h),dir);
    };
    const V3 normal=(Ring(1.,(u+v)*.5,0.)-Centre).GetSafeNormal();
    constexpr int Segments=4;
    for(int j=0;j<Segments;j++){
        const double l=FMath::Lerp(330.,Limit-17.,double(j)/Segments);
        const double r=FMath::Lerp(330.,Limit-17.,double(j+1)/Segments);
        const double h=depth(l),k=depth(r);
        band(Porcelain,l,h,r,k,D);
        band(HardSteel,l,h-24.,r,k-24.,-D);
        if(!(i%4)){
            const V3 P=Ring(l,u,h),Q=Ring(r,u,k),Run=(Q-P).GetSafeNormal();
            const V3 Across=FMath::Cos(u)*B-FMath::Sin(u)*Y;
            M.place((P+Q)*.5,Run,Across,Run^Across);
            M.pad(Edge,0,0,(Q-P).Size()+2.,12.,-37.,2.6,1.,1.);
        }
    }
    const double lip=depth(Limit-17.);
    band(Edge,Limit-17.,lip,Limit-8.,lip+11.,D);
    band(Porcelain,Limit-8.,lip+11.,Limit,lip+10.,D);
    band(Edge,Limit,lip+10.,Limit,lip-29.,normal);
    band(HardSteel,Limit,lip-29.,Limit-17.,lip-24.,-D);
}
