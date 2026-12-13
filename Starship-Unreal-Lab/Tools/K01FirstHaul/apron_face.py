"""Additional full bays of the existing dock return, no virtual lights on the camera."""

def install(read,write,patch,unit):
    file='WayfarerHangarSigns.cpp'
    s=patch(read(file),'    const int N=8;\n    auto U=', '    const int N=11;\n    auto U=')
    s=patch(s,'return i==1||i==4||i==6||i==8;', 'return i==1||i==4||i==6||i==8||i==11;')
    s=patch(s,'const double upper=i==8?463.:i==1?534.:400.;',
        'const double upper=i==N?463.:i==1?534.:400.;')
    s=patch(s,'        const double upper=i==N?',unit('sill_sweeper.inl')+'\n        const double upper=i==N?')
    # The frame's radial lip was buried in the 12 m bearing boss of the small
    # drum. A short channel at either socket offsets the entire assembly radially.
    s=patch(s,'    const auto Hinge=Centre+X*(Span+1900.)+Z*(R+400.);',
            '''    const double StandOff=LowerDrum?260.:0.;
    const auto Hinge=Centre+X*(Span+1900.)+Z*(R+400.+StandOff);''')
    s=patch(s,'        auto root=Centre+X*(Span+700.)+Y*(s*600.)+Z*950.;',
            '''        auto root=Centre+X*(Span+700.)+Y*(s*600.)+Z*(950.+StandOff);
        if(LowerDrum){
            M.place(Centre+X*(Span+700.),Y,X,Z);
            M.pad(HardSteel,s*600.,0,276,344,928.,1145.,29,13);
            M.pad(Edge,s*600.,0,225,289,1125.,1181.,23,9);
            M.pad(Primer,s*600.,0,213,252,1170.,1258.,21,8);
        }''')
    write(file,s)
    file='WayfarerNearStations.cpp'
    write(file,patch(read(file),'P=Axle+Index.RotateVector(P-Axle);',
                    'P=Axle+Index.RotateVector(P-Axle+FVector(0,0,260));'))
