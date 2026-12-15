        // The pressurised observation cabin and outside service catwalk
        // return to the same frame, at different projections. The rolled
        // toe of each shear wall bears against the sill track at v=790/800.
        // There is no triangular clothing behind the catwalk.
        auto seat=[&](double a,double b,double v,double tip,double toe){
            struct Line {double h,d,l;int m;};
            const Line c[]{
                {v,tip,0.,Edge},{v-4.,tip-.45,.37,Edge},{v-10.,tip-3.,1.2,Edge},
                {v-14.,tip-8.,2.1,Primer},{v-16.,tip-16.,3.3,Primer},
                {v-16.,tip-29.,4.9,Primer},{v-21.,tip-38.,6.3,HardSteel},
                {toe+44.,z0+44.,19.,HardSteel},{toe+27.,z0+18.,21.,Edge},
                {toe+14.,z0+9.,22.,Edge},{toe+5.,z0+7.,22.,HardSteel},{toe-2.,z0+7.,22.,HardSteel},{toe-22.,z0+7.,22.,HardSteel},{toe-22.,z0,22.,HardSteel}
            };
            for(int i=1;i<int(sizeof(c)/sizeof(*c));++i){
                const auto& l=c[i-1];const auto& r=c[i];
                auto face=qfW(0.,r.d-l.d,l.h-r.h).GetSafeNormal();
                // Across both cheeks and the folded underside.
                patch(r.m,{a+l.l,l.h,l.d},{b-l.l,l.h,l.d},{b-r.l,r.h,r.d},{a+r.l,r.h,r.d},face);
                for(double s:{-1.,1.}){
                    const double u=s<0?a:b, x=u-s*l.l,y=u-s*r.l;
                    if(r.d>z0)patch(i<6?Primer:HardSteel,{x,l.h,z0},{x,l.h,l.d},{y,r.h,r.d},{y,r.h,z0},M.U*s);
                    else qfTri(HardSteel,{x,l.h,z0},{x,l.h,l.d},{y,r.h,z0},M.U*s);
                }
            }
            // The sill ends in a toe channel bolted to the station wall.

            for(double t:{a+33.,b-33.})F.nut(t,toe-11.,z0+7.,2.6);
        };
        qfBox(HardSteel,u0,u1,790.,fl,z0,zf,false);
        qfBox(HardSteel,u1,u2,800.,fl,z0,zl,false);
        seat(u0,u1,790.,zf,565.);
        seat(u1,u2,800.,zl,638.);
        // The 10 cm difference belongs to the soffit only. At the level
        // crossing the toe rail finishes at the wall of the cabin.
        qfBox(Primer,u0,u1,fl-10.,fl+2.,zf-.7,zf+3.,false);
        M.pad(Edge,(u0+u1)*.5,sill-5.,u1-u0+5.,11.,zf-5.,zf+9.,1.8,.95);
