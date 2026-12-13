// Span the lower floor from the outer pocket to the transfer tunnel. The front
// return stays behind the rolled skirt. Six transverse frames share two chases.
static void cradle(Metal& M){
    const V3 X=V3::XAxisVector,Y=V3::YAxisVector,Z=V3::ZAxisVector;
    Machined F(M);
    M.place({0,0,-283.5},X,Y,-Z);
    M.pad(HardSteel,-92.,0.,9250.,4710.,-1.1,92.,254.,17.);
    M.pad(Primer,-169.,0.,9020.,4220.,91.,316.,488.,119.);
    for(double hand:{-1.,1.}){
        V3 U=Y*hand;
        M.place({0,0,-283.5},X,U,-Z);
        double mid=hand>0?1420.:1498.;
        M.pad(Seal,-90.,mid,8590.,443.,279.,426.,54.,48.);
        for(int i:{-1,0,1}){
            V3 A{-4290.,hand*(mid+i*126.),-727.};
            F.rod(i==0?Edge:Primer,A,A+X*8435.,55.,14);
        }
        for(int j=0;j<12;j++){
            double x=-4091.+j*735.;
            M.pad(HardSteel,x,mid,57.,493.,282.,539.,14.,9.);
            M.pad(Edge,x,mid,39.,480.,533.,554.,7.,5.);
        }
        for(int j=0;j<9;j++){
            double x=-3884.+j*914.;
            M.pad(j==8?HardSteel:Primer,x,556.,906.,1101.,313.,337.,21.,8.);
            M.pad(Edge,x,1095.,900.,28.,331.,359.,6.,3.);
        }
    }
    // Two shell beams, with the pressure passage in the space between them.
    M.place({3115,0,0},Y,Z,X);
    M.pad(HardSteel,3461.,-703.,2138.,716.,-1013.,722.,89.,43.);
    M.pad(Primer,3484.,-829.,1997.,403.,707.,776.,74.,24.);
    M.pad(HardSteel,3515.,621.,1724.,254.,-994.,673.,54.,26.);
    M.pad(Edge,3559.,719.,1664.,94.,638.,716.,23.,11.);
    for(int i=0;i<7;i++){
        const double y=2910.+i*201.;
        M.pad(HardSteel,y,-881.,198.,121.,760.,785.,5.,2.);
        M.pad(i==0?Lamp:Glass,y,-881.,176.,88.,782.,791.,4.,1.);
    }
}
