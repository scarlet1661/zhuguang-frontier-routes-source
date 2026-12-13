// Stencil the real service jamb between the pre-existing sill and lintel.
    // No HUD projection. +Run points toward port at this approach, so paint
    // strokes in -Run to keep the figure the right way round from outside.
    M.pad(HardSteel,42,1482,237,900,28,236,31,13);
    M.pad(Primer,42,1482,218,837,228,256,26,9);
    for(int d:{-1,1}){
        M.pad(Edge,42,1482+372*d,226,74,241,266,14,7);
        M.pad(HardSteel,42,1482+239*d,142,103,253,262,12,3);
        for(int j:{-1,1})M.pad(Seal,42,1482+239*d+19*j,114,19,261,268,3,2);
    }
    M.pad(Seal,42,1482,256,342,252,276,22,7);
    // Rounded industrial numeral, cut from the same stencil as the bay paint.
    // Clipped ends, non-overlapping annular strokes and one solid center.
    auto InkAt=[&](double a,double h){return M.pt({42.-a,1482.+h},277.5);};
    for(int side:{-1,1}){
        for(int k=0;k<17;++k){
            auto stroke=[&](int j,int inner){
                const double theta=(-.5+j*(1.17/17.))*UE_PI;
                return InkAt(-14.+(inner?48.:101.)*FMath::Cos(theta),
                     side*(61.+(inner?38.:84.)*FMath::Sin(theta)));
            };
            // The two lower limits are the same centre stroke, not two decals.
            auto clip=[&](int j,int inner){
                auto p=stroke(j,inner);
                if(side*(p.Z-1482.)<0.)p.Z=1482.;
                return p;
            };
            M.Sections[Lamp].quad(clip(k,0),clip(k+1,0),clip(k+1,1),clip(k,1),M.N);
        }
    }
    M.pad(Lamp,73.,1482.,34.,46.,275.5,277.5);
