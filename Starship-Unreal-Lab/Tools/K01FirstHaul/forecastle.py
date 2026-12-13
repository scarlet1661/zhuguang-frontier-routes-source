"""Outward views from the working deck. Set both lead lights on their proper
sloping rail and expose the bearings of the radio baseline to the crew."""
def recast(s,patch,unit):
    # The knuckle remains on the original machined foot. Pivot its entire
    # section, including reject bodies, secondary marker and light cone.
    start=s.index('static void leadIn(')
    end=s.index('// The imported hangar floor',start)
    arm=s[start:end]
    arm=patch(arm,'Metal& M,int Side){','Metal& M,int Side,const FString& PortID){')
    lo=arm.index('const V3 X=')
    hi=arm.index('auto Stop=',lo)
    arm=arm[:lo]+'''const bool Observatory=PortID==TEXT("relay");
    const bool Garden=PortID==TEXT("meadow");
    const double BeamY=2770.,Start=4920.,Pitch=1035.;
    const double Angle=Observatory?(Side>0?.138:.072):Garden?(Side<0?.139:.044):0.;
    const double C=FMath::Cos(Angle),S=FMath::Sin(Angle);
    const V3 X(C,0.,-S),Z(S,0.,C),Y(0.,Side,0.);
    const V3 Foot=V3(Start,0.,274.)-X*Start-Z*274.;
    const auto P=[&](double x,double z,double Out=0.){return Foot+X*x+Y*(BeamY+Out)+Z*z;};
    '''+arm[hi:]
    arm=patch(arm,'const int N=11;','const int N=Observatory?10:Garden?(Side<0?9:11):11;')
    arm=patch(arm,'auto HasHead=[](int i){return i==1||i==4||i==6||i==8||i==11;};',
              'auto HasHead=[N](int i){return i==1||i==4||i==6||i==8||i==N;};')
    arm=patch(arm,'const double Mast=Side<0?779.:865.;',
              '''const double Mast=(Side<0?779.:865.)+(x-Start)*S*.45;''')
    arm=patch(arm,'DoubleWeb(HardSteel,x-9.,z,U(i+1)+9.,end,113,62,8,8);',
              '''DoubleWeb(HardSteel,x-9.,z,U(i+1)+9.,end,113,62,8,8);
        if(!i&&Angle>0.){
            // Shoulder of the sloping shoe. Land inside the parent abutment.
            DoubleWeb(Edge,Start-64.,z,Start+74.,z+5.,140.,73.,17.,6.);
            Contact(Start-64.,z,Start+74.,z+5.,140.,73.);
        }''')
    s=s[:start]+arm+s[end:]
    s=patch(s,'leadIn(Owner,Room,Fixed,Side);','leadIn(Owner,Room,Fixed,Side,Port.Id);')
    s=patch(s,'    void outboardReceiver(){',unit("tracking_drum.inl")+'\n    void outboardReceiver(){\n        localArray();')
    # A declination drive. Tower, shaft, service carriage and dish have
    # separate clear silhouettes in the normal berth view at 90 and 10 m.
    s=patch(s,'center(544.,118.,-9.)','center(596.,72.,19.)')
    s=patch(s,'axis=V3(-.86,.182,.467)','axis=V3(-.564,-.735,.379)')
    s=patch(s,'b(321.,122.,-106.),c(415.,126.,-147.)','b(321.,132.,-62.),c(415.,151.,-87.)')
    s=patch(s,'toe=pivot-Z*112.;','toe=pivot-Z*98.+Y*39.;')
    s=patch(s,'V3(276.,104.,-82.)','V3(276.,104.,-61.)')
    s=patch(s,'span(toe,pivot,26.,26.,14.,12.,7);',unit('declination.inl'))
    s=patch(s,'constexpr int slices=36;', 'constexpr int slices=48;')
    s=patch(s,'const int mat=((i*31+j*23)%37==1||j==0)?Edge:Porcelain;',
              '''const int mat=j==0||j==6||(i*193+j*41+7*i*j)%83<12?Edge:Porcelain;''')
    # Tag only the pressed reflective surfaces. Use a spare irradiance domain.
    # Prism colour, grazing response and window return are material properties.
    s=patch(s,'flange(mat,a1,h,a0,l,f,g,3);','''{
                    #ifndef FIRSTHAUL_SKY
                    auto& petals=W.Sections[mat];const int begin=petals.Vertex.Num();
#endif
                    flange(mat,a1,h,a0,l,f,g,3);
                    #ifndef FIRSTHAUL_SKY
                    if(petals.Cold.IsEmpty())petals.Cold.Init(0,begin);
                    petals.Cold.SetNumZeroed(petals.Vertex.Num());
                    for(int vi=begin;vi<petals.Vertex.Num();vi++)petals.Cold[vi]=1;
#endif
                }''')
    s=patch(s,'struct Batch{','struct Batch{\n    TArray<uint8> Cold;')
    s=patch(s,'Returns.Emplace(sky,apron);','''if(S0.Cold.IsValidIndex(v)&&S0.Cold[v]){
                        // Direction of the cool sky, fixed in the coordinates of the
                        // aperture. Encode the outgoing vector in the local tangent frame.
                        const V3 Direction=(S0.Cold[v]==2?V3(.941,-.156,.456):V3(.163,-.762,.626)).GetSafeNormal();
                        const double dot=Direction|A;
                        const V3 r=2.*dot*A-Direction;
                        const V3 tangent=S0.Tangent[v].TangentX;
                        Returns.Emplace((dot>0?-3.:-6.)+(r|tangent),r|(A^tangent));
                    }else Returns.Emplace(sky,apron);''')
    return s
