                    V3 p0;
                    if(packed)p0=at+ray*r+(Z+lean)*h;
                    else{
                        // Coherent displacement across ranks. Each ray runs
                        // from the petiole through the canopy, so even at
                        // maximum droop the leaf above stays above.
                        const double cap=FMath::Min(1.,r/(radius+.003));
                        const double cap2=cap*cap,runoff=cap2*cap;
                        const double daylight=ray.X*az0+ray.Y*az1;
                        const double surge=FMath::Sin(phi*3.+1.542*salt+cap*1.677);
                        const double side=FMath::Sin(phi*5.+cap*2.87-salt);
                        const double sun=daylight*(.640+.306*bend)+.47*surge;
                        const double frill=relief?0.:.55*FMath::Sin(9.*phi+4.*cap+salt)+.45*side;
                        const double field=1.+cap*(.223*sun+(relief?.036:.081)*side)+cap2*.093*frill;
                        const double stretch=.942+.047*daylight+.021*surge+.007*frill;
                        const double growth=FMath::Max(0.,h-.010*neck);
                        const double tongue=FMath::Sin(15.12*t+1.59*rootphase+.466*s);
                        // Margin variation consumes breadth, not blade thickness.
                        const double scallop=relief?.0:edge*margin*(.032*tongue-.011);
                        const double yaw=phi+cap*(.125*bend+.054*daylight)+scallop*s;
                        const V3 outward=X*FMath::Cos(yaw)+Y*FMath::Sin(yaw);
                        const double elev=.006*neck+growth*scaleH*field*(1.-.561*open*runoff);
                        const double arc=cap*.096*growth+stretch*r;
                        const V3 bendAxis=X*az0+Y*az1;
                        p0=at+outward*arc+Z*elev+(bendAxis*(.178+.113*vigor)+lean)*growth;
                    }
