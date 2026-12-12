// The imported hangar floor spans x = -48..48 m, z = -2.83..-1.63 m.
// The facing edge of mesh_0001 is the polyline (22,24) -> (34,38) ->
// (42,78) -> (32,103) m. Keep trim on the actual skin, away from the doors.
// Same local mesh on the three route ports, rotated with the station hierarchy.
static void cradle(Metal& M){
    // The lower coaming clamps onto the edge of the original concrete slab.
    M.place({4750,0,0},V3::YAxisVector,V3::UpVector,V3::XAxisVector);
    M.pad(HardSteel,0,-352,5050,187,-385,158,60,32);
    M.pad(Seal,0,-382,4190,78,145,197,32,12);
    M.pad(Edge,0,-314,4390,76,169,211,30,12);
    for(int j=-2;j<=2;j++){
        M.pad(Primer,719*j,-383,661,81,184,222,18,9);
        M.pad(Seal,719*j,-387,498,33,221,234,10,4);
        for(int k:{-1,1})
            M.pad(Frost,719*j+216*k,-387,45,21,234,238,4,2);
    }
    // Deep longitudinal shoes pick up the two threshold posts. The bright
    // part is an edge return over the full depth of the load path.
    for(int hand:{1,-1}){
        M.place({4700,0,0},{0,double(hand),0},V3::UpVector,V3::XAxisVector);
        M.pad(HardSteel,2150,-496,993,537,-1454,263,150,41);
        M.pad(Primer,2150,-462,941,461,239,293,121,25);
        M.pad(Seal,2149,-501,687,235,290,311,71,20);
        for(int j=-2;j<=2;j++)
            M.pad(Edge,2149+j*117,-510,51,144,310,336,15,8,-.22);
        M.pad(Porcelain,2169,-283,719,98,288,318,25,15);
        M.pad(Mark,2210,-278,180,94,317,335,11,7);
        // Diagonal web and two flanges. Deepen the deck, never the flight aperture.
        const double a=-.219;
        M.pad(HardSteel,1134,-502,1898,184,-517,184,71,21,a);
        M.pad(Edge,1135,-507,1874,135,176,214,38,16,a);
        M.pad(Seal,1133,-504,1653,64,210,221,24,10,a);
        for(int i=0;i<4;i++){
            const double u=467.+i*419.;
            M.pad(Primer,u,-508+(u-1134.)*FMath::Tan(a),135,105,218,242,18,8,a);
        }
        M.pad(HardSteel,2084,1520,621,196,-197,246,70,19);
        M.pad(Primer,2084,1513,558,138,239,276,39,14);
        M.pad(Mark,2064,1513,205,56,273,287,13,4);
    }
    // Carry the hangar's shoulder into the station disc. Deck tunnel lies
    // outside the static gate at x < 48.5 m. Two girders sandwich the neck.
    M.place({3948,0,0},V3::YAxisVector,V3::UpVector,V3::XAxisVector);
    M.pad(HardSteel,3444,-95,2389,1606,-1655,68,194,35);
    M.pad(Primer,3444,-109,2248,1464,62,126,166,27);
    M.pad(Seal,3499,63,1569,757,124,143,127,22);
    for(int j=0;j<4;j++){
        const double y=2918+j*386.;
        M.pad(Edge,y,59,341,601,142,210,66,21);
        M.pad(HardSteel,y,52,252,482,207,235,54,9);
        M.pad(Seal,y,126,196,197,231,242,39,8);
        M.pad(Mark,y,115,77,116,240,257,20,8);
        M.pad(Frost,y,-77,150,32,236,259,5,4);
    }
    M.pad(HardSteel,3381,704,2150,218,-1034,312,72,24);
    M.pad(Edge,3381,740,2026,85,295,339,26,13);
    M.pad(HardSteel,3409,-772,2192,259,-958,327,80,26);
    M.pad(Edge,3408,-819,2137,112,315,376,29,16);
    M.pad(Seal,3380,-550,1683,90,137,167,30,10);
    for(int i=0;i<7;i++)M.pad(Lamp,2780+209*i,-545,155,36,165,178,9,6);
    // Transfer from the right shoe under the full slab to the freight core.
    // The continuous web is set behind the existing knuckles. Its long flanges
    // reach the shank at y 34 m and pick up both sill feet.
    M.place({3505,0,0},V3::YAxisVector,V3::UpVector,V3::XAxisVector);
    M.pad(HardSteel,762,-643,6572,670,-1503,662,182,42);
    M.pad(Primer,763,-654,6430,576,651,709,167,31);
    M.pad(Seal,739,-672,6225,348,703,724,101,12);
    for(double h:{-925.,-774.}){
        M.pad(Edge,694,h,6170,75,709,809,21,14);
        M.pad(Primer,733,h-11,5873,35,802,819,13,5);
    }
    for(int l=0;l<8;l++){
        const double y=-2084.+l*766;
        M.pad(Edge,y,-635,122,506,685,847,37,16);
        M.pad(HardSteel,y,-716,80,294,818,873,28,12);
        M.pad(Frost,y,-862,73,33,869,882,5,3);
        M.pad(Primer,y+392,-648,705,92,719,781,21,19,l%2?.228:-.228);
    }
    // Socket between the two offset faces, making the connection visible at grazing angles.
    M.place({4870,0,0},V3::YAxisVector,V3::UpVector,V3::XAxisVector);
    M.pad(HardSteel,2721,-305,621,992,-1532,21,110,28);
    M.pad(Primer,2723,-407,488,716,14,47,74,28);
    M.pad(Seal,2730,-453,309,431,41,74,51,18);
    M.pad(Edge,2730,-456,93,372,68,112,31,10);
    for(int i:{-1,1})M.pad(HardSteel,2846,457+i*362,475,201,-1090,45,74,24);
}
static void serviceDeck(Metal& M,V3 A,V3 B,int bays,int active){
    const double Len=(B-A).Size();
    const V3 Axis=(B-A)/Len;
    M.place(A,Axis,V3::UpVector,Axis^V3::UpVector);
    const double Span=Len/bays;
    // Upper edge houses occupied bays, lower race is a closed utility trunk.
    M.pad(Seal,Len*.5,166,Len-35,785,-18,24,48,14);
    M.pad(HardSteel,Len*.5,637,Len-51,168,-36,96,53,24);
    M.pad(Edge,Len*.5,658,Len-103,67,91,117,16,11);
    M.pad(HardSteel,Len*.5,-803,Len-28,264,-41,116,70,20);
    M.pad(Edge,Len*.5,-765,Len-77,66,109,129,19,8);
    M.pad(Seal,Len*.5,-885,Len-108,49,110,127,13,9);
    for(int i=0;i<bays;i++){
        const double v=Span*(.5+i),w=Span-63.;
        M.pad(Primer,v,192,w,654,20,66,62,19);
        M.pad(Seal,v,261,w-106,291,58,87,46,12);
        M.pad(Glass,v,260,w-170,217,80,97,37,6);
        if((i+active)%4!=0){
            M.pad(Frost,v,310,w-216,73,96,106,13,5);
            M.pad(Lamp,v,299,w-241,26,105,109,8,2);
        }
        for(int j:{-1,1})M.pad(HardSteel,v+j*(w-159)*.17,263,37,243,73,132,9,8);
        M.pad(Edge,v,97,w-81,64,55,138,16,8);
        M.pad(HardSteel,v,-409,w,390,-47,41,50,20);
        M.pad(Primer,v,-405,w-101,310,39,75,26,13);
        M.pad(Seal,v-.22*w,-422,215,116,73,87,24,5);
        M.pad(Mark,v-.22*w,-427,143,41,83,96,6,4);
        M.pad(HardSteel,v,-759,w-101,115,127,160,32,12);
        M.pad(Edge,v,-760,w-210,42,156,173,11,6);
        if(i){
            M.pad(HardSteel,Span*i,-16,122,1448,-42,132,45,17);
            M.pad(Edge,Span*i,-8,62,1310,125,158,23,11);
            M.pad(Seal,Span*i,-65,80,338,148,174,12,9);
        }
    }
}
static void highBayMetal(Metal& M){
    cradle(M);
    serviceDeck(M,{3640,5000,0},{4200,7800,0},3,0);
    serviceDeck(M,{4200,7800,0},{3200,10300,0},3,2);
}
