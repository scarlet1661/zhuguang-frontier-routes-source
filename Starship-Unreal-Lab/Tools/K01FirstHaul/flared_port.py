"""The approach supports both the new off-axis tow and the old straight run.
The mounts are fixed to orbital coordinates. Nothing follows a camera."""
def install(read,write,unit,patch,version):
    f='WayfarerFlightSpace.cpp'
    s=read(f)
    a=s.index('// Keep the original 300 m cylinder')
    b=s.index('const auto Local=Relative(Fixed);',a)
    s=s[:a]+'''// Half a split fairway: one jamb clears the service line, the other
                // wraps around the new offset approach. The opening broadens at
                // high-speed range, where the bright target should be the port.
                const bool Plate=Haul && I%3==0 && J<2;
                const double Open=Haul?FMath::SmoothStep(0.,15.,double(I)):0.;
                const double Sign=Left?-1.:1.;
                double H=HalfDiagonal,Across=HalfDiagonal*Sign;
                if(Haul){
                    const double Set=Port->Id==TEXT("relay")?-384.:Port->Id==TEXT("meadow")?270.:-218.;
                    const double Sweep=FMath::Pow(1.-FMath::Max(0.,(I-4.)/46.),1.55);
                    H=Plate?77.+62.*Open:232.+227.*Open;
                    Across=Sign*(Plate?315.+333.*Open:232.+242.*Open);
                    if(Set*Sign>0.)Across+=Set*Sweep;
                }
                const auto Fixed=Port->Frame.ToSystem(FVector3d(Across,(J&2)?-H:H,-1300.-I*1000.));
                '''+s[b:]
    write(f,s)
    # Anchor colour to the physical ceramic reflector. The navigation bulb
    # has its own lens and can stay bright without lighting a whole panel.
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'FLinearColor(1.14f,.61f,.197f):FLinearColor(.26f,.782f,.77f)',
          'FLinearColor(.216f,.096f,.019f):FLinearColor(.033f,.172f,.167f)')
    s=patch(s,'Cap->SetScalarParameterValue(TEXT("Intensity"),2.f);',
          '''if(Reflect)Cap->SetVectorParameterValue(TEXT("Tint"),(I&1)?FLinearColor(.49f,.189f,.048f):FLinearColor(.076f,.364f,.341f));
            Cap->SetScalarParameterValue(TEXT("Intensity"),1.58f);''')
    write(f,s)
    f='WayfarerHangarSigns.cpp'
    s=read(f)
    # Open up the alignment bench. Drop the redundant half dish and fit
    # the crosshead carriage in its place. Full dish tilted up in a cradle.
    s=patch(s,'reflector(31.396,2.406,1);',unit('waveguide.inl'))
    s=patch(s,'A-X*(order==0?.293:order==1?-.151:-.162)+Z*(order==2?.037:.109)',
              'A-X*(order==0?.067:-.162)+Z*(order==2?.037:.314)')
    s=patch(s,'(order==1?k%6>1:(k>=13&&k<=17))','(k>=13&&k<=17)')
    s=patch(s,'V3 C=p(x,1.817,5.234);','V3 C=p(x,order==0?1.73:1.817,5.234);')
    s=patch(s,'(j==4&&k%6==2)||(k%7==0&&j<=2)?Edge:Porcelain',
          '(j==4&&k%6==2)?Edge:(j==0||j==1||k%8==0)?Primer:Porcelain')
    s=patch(s,'heat?654.f:bay?637.f:381.f',
            'heat?654.f:bay?(s>0.&&location<35.?369.f:588.f):381.f')
    s=patch(s,'Cell[Porcelain]=gloss({.496f,.558f,.546f},.388f,.591f,{.024f,.049f,.066f});',
            '''Cell[Porcelain]=s<0.?gloss({.496f,.558f,.546f},.388f,.591f,{.024f,.049f,.066f}):
                gloss({.281f,.321f,.319f},.458f,.449f,{.005f,.012f,.016f});''')
    write(f,s)
