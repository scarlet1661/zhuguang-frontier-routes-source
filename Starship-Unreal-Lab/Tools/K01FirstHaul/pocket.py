"""Transfer chamber passthrough. Keep the hollow continuous through both shells."""
def recast(src,patch):
    # Inner chord of the caisson formerly continued through the warehouse.
    # Swage that chord OUTBOARD on a 4 m run either side of the pressure well.
    return patch(patch(src,
        '        join(HardSteel,a,b,c,true);band(coat,a,d,X);band(HardSteel,b,e,-X);',
        '''        if(depth>60.){
            auto seat=[&](double along){
                auto s=section(along,r0);
                Loop skin;
                for(auto point:s){
                    if(point.Y>2630.)point.Y+=332.;
                    skin.Add(point);
                }
                return skin;
            };
            auto lo=seat(-3.74),hi=seat(3.74);
            auto shoulder=section(7.56,r0),root=section(-7.56,r0);
            join(HardSteel,a,shoulder,c,true);
            join(HardSteel,shoulder,hi,c,true);
            join(HardSteel,hi,lo,c,true);
            join(HardSteel,lo,root,c,true);
            join(HardSteel,root,b,c,true);
        }else join(HardSteel,a,b,c,true);
        band(coat,a,d,X);band(HardSteel,b,e,-X);'''),
        '                hull(Edge,root,root+Z*42.,X,4.11,14.,4.11,13.);',
        '''                if(j==2 && side>0.){
                    // Split the web where the shuttle comes into the bay.
                    // The flanges stay on the same outer datum; the two knees
                    // redirect loads above and below the pressurised store.
                    loft(X,Y,{{root,4.11,14.,Edge},
                              {root+Z*11.,4.11,13.74,Edge},
                              {root+Z*14.3+Y*2.31,4.11,9.05,Edge},
                              {root+Z*21.4+Y*2.31,4.11,8.88,Edge},
                              {root+Z*24.7,4.11,13.42,Edge},
                              {root+Z*42.,4.11,13.,Edge}});
                }else hull(Edge,root,root+Z*42.,X,4.11,14.,4.11,13.);''')
