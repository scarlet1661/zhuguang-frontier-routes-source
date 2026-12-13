"""Seat each lead-in light on the actual post; cut its beam on the top return."""
def install(read,write,patch):
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'    auto Contact=[&](double ax,double az,double bx,double bz,double width,double height){\n        const V3 Delta=P(bx,bz)-P(ax,az);',
             '    auto Stop=[&](V3 At,FRotator Facing,V3 Extent){')
    s=patch(s,'''        Volume->SetBoxExtent(V3(Delta.Size(),width,height)*.5);
        Volume->SetRelativeLocationAndRotation((P(ax,az)+P(bx,bz))*.5,Delta.Rotation());''',
             '''        Volume->SetBoxExtent(Extent);
        Volume->SetRelativeLocationAndRotation(At,Facing);''')
    s=patch(s,'    auto DoubleWeb=[&](int Mat,double ax', '''    auto Contact=[&](double ax,double az,double bx,double bz,double width,double height){
        const auto U0=P(ax,az),U1=P(bx,bz);
        Stop((U0+U1)*.5,(U1-U0).Rotation(),V3((U1-U0).Size(),width,height)*.5);
    };
    auto DoubleWeb=[&](int Mat,double ax''')
    s=patch(s,'            M.pad(Primer,0,62.,218,13.,-34.,78.,6.,3.);','''            // Up in this basis points down. Recessed optics between the
            // overhanging brow and the cast saddle. No emissive sprite.
            M.pad(Primer,0,-65.,220,13.,-24.,79.,6.,3.);
            M.pad(Edge,0,63.,205,12.,-12.,58.,5.,2.);
            for(int end:{-1,1}){
                M.pad(HardSteel,end*102.,0.,15.,110.,0.,67.,6.,3.);
                M.place(Socket,-Normal,Normal^Over,end*Over);
                M.pad(Edge,20.,0.,61.,77.,108.,120.,16.,6.);
                M.pad(Seal,20.,0.,44.,47.,119.,125.,16.,3.);
                M.pad(Primer,20.,0.,28.,30.,124.,130.,11.,4.);
                M.place(Socket,Over,Normal^Over,Normal);
            }
            Stop(Socket+Normal*7.,Normal.Rotation(),V3(72.,130.,73.));
            M.place(P(x,0),X,Y,Z);
            M.pad(HardSteel,0,0,145,144,391.,427.,12,7);
            M.pad(Edge,0,0,124,124,425.,449.,9.,4.);
            M.pad(Primer,0,0,214,141,Mast-101.,Mast-78.,12.,6.);
            for(int end:{-1,1}){
                M.pad(HardSteel,87.*end,-12.,23.,100.,Mast-95.,Mast-24.,7.,4.);
            }''')
    write(f,s)
