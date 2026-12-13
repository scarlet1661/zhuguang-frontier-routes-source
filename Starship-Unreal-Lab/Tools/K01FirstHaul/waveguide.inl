// Range carriage. A pair of ways with a driven vertical slide carries the
        // dark cylindrical feed horn under a hood. Feet sit ON the machined
        // sole, not on a strip belonging to the next wall panel.
        {
            constexpr double u=31.37;
            front();
            skin(HardSteel,u,.697,5.711,1.324,.633,2.943,.197,.097);
            skin(Primer,u,1.398,5.862,.238,.514,3.057,.082,.038);
            for(double x:{u-1.983,u+1.983}){
                hull(Edge,p(x,1.85,1.513),p(x,1.85,8.632),A,1.287,.776,.912,.563);
                hull(Primer,p(x,1.722,1.525),p(x,.695,2.219),X,.583,.737,.511,.605);
                skin(HardSteel,x,5.072,.371,6.84,2.23,2.507,.069,.038);
                skin(Edge,x,5.071,.081,6.732,2.498,2.527,.043,.011);
                skin(Mark,x,5.483,.772,1.337,2.365,2.831,.093,.074);
                skin(Primer,x,5.468,.586,1.101,2.81,2.901,.1,.053);
                for(double z:{2.072,8.117})skin(Seal,x,z,.601,.438,2.384,2.727,.065,.041);
            }
            skin(HardSteel,u,8.738,5.681,.731,.71,2.874,.19,.072);
            skin(Primer,u,8.79,5.455,.493,2.8,3.023,.103,.047);
            skin(Lamp,u,8.79,1.373,.081,3.022,3.044,.039,.006);
            hull(Primer,p(u-1.976,2.193,5.483),p(u+1.976,2.193,5.483),Z,.996,.696,.996,.696);
            const V3 head=p(u,2.354,5.497);
            const auto n=(X*(-.928)+A*.365+Z*.044).GetSafeNormal();
            const auto d=[&](double length){return head+n*length;};
            spun(Seal,d(-1.24),d(-1.082),.387,.463,26);
            shaft(Edge,d(-1.082),d(.13),.462,30);
            for(double t:{-.921,-.282,.076})shaft(t<-.81?Mark:Primer,d(t),d(t+.08),.526,26);
            spun(Edge,d(.123),d(1.211),.297,.632,30);
            shaft(HardSteel,d(1.21),d(1.309),.65,30);
            shaft(Seal,d(1.301),d(1.316),.59,30);
            torus(d(1.314),n,.623,.065,.102,36,Mark);
        }
