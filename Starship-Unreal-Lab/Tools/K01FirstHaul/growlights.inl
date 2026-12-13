// The three existing houses line up behind each other along the arrival
// vector. Bring daylight through the ridge of the third house, on the same
// 9 truss bays. Stay inside its own 4.64 m crown. Roof part IDs 2281-84.
static void thirdHouseRidge(Metal& M){
    const V3 X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::UpVector;
    const V3 Base(700.,5700.,2800.);
    constexpr double Pitch=3000./9.;
    // Weathered curbs attach to existing seam rails. The glazed cheeks lean
    // back from the sill, with a flat service run under the ridge cap.
    M.place(Base,Y,Z,X);
    M.pad(Primer,1500,44,3034,72,-226,226,14,7);
    M.place(Base,Y,Z,-X);
    M.pad(HardSteel,1500,44,3034,72,-186,227,14,7);
    for(int sign:{1,-1}){
        const V3 Run(-sign*88.,0.,441.);
        const double H=Run.Size();
        const V3 Up=Run/H;
        const V3 Normal=(Y^Up)*sign;
        const V3 Foot=Base+V3(sign*176.,0.,78.);
        M.place(Foot,Y,Up,Normal);
        M.pad(Seal,1500,H*.5,3021,H+14,-39.,4.,9,3);
        for(int k=0;k<9;k++){
            const double u=(k+.5)*Pitch;
            M.pad(Frost,u,.5*H,Pitch-24,H-38,2,13,17,2);
            M.pad(HardSteel,u,193,Pitch-12,27,12,44,5,3);
            M.pad(Edge,u,205,Pitch-8,11,43,50,3,2);
            cropRun(M,u,26,Pitch-26,17,41+sign*9+k);
            cropRun(M,u,214,Pitch-26,17,11-sign*3+k);
            M.pad(Glass,u,H*.5,Pitch-21,H-18,31,39,16,3);
        }
        for(int k=0;k<=9;k++){
            M.pad(k%3?HardSteel:Primer,k*Pitch,H*.5,k%3?24:49,H+47,-18.,53.,6.,4.);
            if(k%3==0)M.pad(Edge,k*Pitch,H*.5,24,H+53,49,59,6,2);
        }
        M.pad(Edge,1500,0,3042,33,-19.,57.,7.,5.);
        M.pad(Primer,1500,H,3049,42,-32.,51.,8.,4.);
    }
    M.place(Base,X,Y,Z);
    M.pad(HardSteel,0,1500,290,3058,507,549,31,9);
    M.pad(Edge,0,1500,259,3043,548,563,29,4);
    for(int end:{1,-1}){
        M.place(Base+Y*(end>0?3000.:0.),X,Z,Y*end);
        // Close the trapezoid and return the end flashing around the two rails.
        M.Sections[Primer].quad(M.pt({-211,65},16),M.pt({211,65},16),
            M.pt({119,525},16),M.pt({-119,525},16),Y*end);
        M.pad(HardSteel,0,291,192,355,15,29,23,4);
        for(int k=0;k<6;k++)M.pad(Edge,0,162+k*49.,163,14,28,53,4,3);
    }
}
