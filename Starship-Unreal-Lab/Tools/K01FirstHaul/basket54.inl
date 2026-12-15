    Harvest* Picking=nullptr;
    // ZG-K01-FIRSTHAUL-BASKET-54. Cut heads laid in the crate, not replanted in it.
    // headLeaf draws each head upright at zero in the produce mesh. Its own vertex
    // range is then turned into the crate and pressed into the room it has there:
    // the floor, the walls, the stacking plane and one plane against each neighbour.
    //
    // The press is radial about the middle of the head:
    //     q -> q / (1 + sum(max(0, q.n / h)^8))^(1/8)
    // It never reaches a plane, keeps the order of points along every ray and so
    // cannot pass one leaf through another. Away from a contact it is the identity.
    template<class Q> static auto weft54(const Q& q,int)->decltype(q.TangentX){return q.TangentX;}
    template<class Q> static auto weft54(const Q& q,long)->decltype(q.T){return q.T;}
    template<class Q> static bool turned54(const Q& q,decltype(q.bFlipTangentY)*){return q.bFlipTangentY;}
    template<class Q> static bool turned54(const Q& q,...){return q.Flip;}
    struct Face54{V3 n;double h=1.;};
    struct Head54{
        V3 at,e1,e2,e3,side;
        double mid=0.;
        int begin[Count]={},end[Count]={};
        Face54 wall[11];
        int walls=0;
        // Loose leaves spread sideways once the head is off its stem. headLeaf holds
        // a packed head to 142 mm; in the bed the same plant is far wider.
        V3 laid(const V3& q)const{
            const V3 lie=e1*q.X+e2*q.Y+e3*(q.Z-mid);
            return lie+side*((lie|side)*.21)+V3(0.,0.,lie.Z*.07);
        }
        V3 press(const V3& q)const{
            double sum=1.;
            for(int i=0;i<walls;++i){
                const double s=(q|wall[i].n)/wall[i].h;
                if(s>0.){const double s2=s*s,s4=s2*s2;sum+=s4*s4;}
            }
            return q/FMath::Sqrt(FMath::Sqrt(FMath::Sqrt(sum)));
        }
    };
    void fillReturn(V3 origin,V3 axis,int id){
        if(!Picking)return;
        // along, across (m) / heading, rise of the crown, roll (deg) / size.
        // Two hand-laid loads. The second lift carries each of them end for end.
        static const double lay[2][6][6]={
            {{-.176,-.074,  52., 20.,  20.,1.24},{-.166, .086, 188., 12., 140.,1.20},
             { .000,-.086, 158., 22., 250.,1.22},{ .016, .074, -38., 24.,  75.,1.26},
             { .184,-.070, 112., 14., 310.,1.20},{ .170, .088, 172., 22., 200.,1.23}},
            {{-.178,-.086, -10., 14.,  95.,1.22},{-.172, .072, -58., 25., 215.,1.25},
             {-.006,-.074,  34., 26.,  10.,1.24},{ .006, .087, 167., 16., 290.,1.20},
             { .172,-.086,  12., 21., 165.,1.22},{ .182, .073, 232., 20.,  50.,1.24}}};
        const double press=.011,clear=.00004;
        const double halfLong=.2635,halfWide=.1635,head=.2005;
        const double turn=(id/7)%2?-1.:1.;
        const V3 u=axis*turn,v=(Z^axis)*turn,bed=origin+Z*.042;
        const double deg=UE_PI/180.;
        Head54 load[6];
        // Furthest reach of a laid head along a direction, from its own vertices.
        auto reach=[&](const Head54& one,const V3& n){
            double far=-1.;
            for(int s=0;s<Count;++s)for(int i=one.begin[s];i<one.end[s];++i)
                far=FMath::Max(far,one.laid(Picking->W.Sections[s].Vertex[i]*.01)|n);
            return far;
        };
        for(int k=0;k<6;++k){
            const double* row=lay[id%2][k];
            Head54& one=load[k];
            for(int s=0;s<Count;++s)one.begin[s]=Picking->W.Sections[s].Vertex.Num();
            const int key=id+79*(k%2?1:-1)+563*(k/2-1);
            Picking->headLeaf(V3(0.,0.,0.),key,row[5],false,true);
            double top=0.;
            for(int s=0;s<Count;++s){
                one.end[s]=Picking->W.Sections[s].Vertex.Num();
                for(int i=one.begin[s];i<one.end[s];++i)top=FMath::Max(top,Picking->W.Sections[s].Vertex[i].Z*.01);
            }
            one.mid=.54*top;
            const double yaw=row[2]*deg,rise=row[3]*deg,roll=row[4]*deg;
            const V3 flat=u*FMath::Cos(yaw)+v*FMath::Sin(yaw),side=Z^flat;one.side=side;
            one.e3=flat*FMath::Cos(rise)+Z*FMath::Sin(rise);
            const V3 up=one.e3^side;
            one.e1=side*FMath::Cos(roll)+up*FMath::Sin(roll);
            one.e2=one.e3^one.e1;
            // Settle under its own weight: the lowest leaves give way by `press`.
            one.at=u*row[0]+v*row[1]+Z*(reach(one,-Z)-press);
        }
        for(int k=0;k<6;++k){
            Head54& one=load[k];
            auto face=[&](const V3& n,double h){one.wall[one.walls].n=n;one.wall[one.walls++].h=h;};
            face(-Z,one.at.Z);
            face(Z,head-one.at.Z);
            for(double s:{-1.,1.}){
                face(u*s,halfLong-s*(one.at|u));
                face(v*s,halfWide-s*(one.at|v));
            }
            for(int j=0;j<6;++j)if(j!=k){
                // The shared plane follows the two sizes in that direction. Both heads
                // compute the same one, each stays .6 mm on its own side.
                const V3 gap=load[j].at-one.at,n=gap.GetSafeNormal();
                const double a=reach(one,n),b=reach(load[j],-n);
                face(n,gap.Size()*a/(a+b)-.0006);
            }
        }
        for(int k=0;k<6;++k){
            Head54& one=load[k];
            // Bring the pressed underside onto the floor itself.
            for(int pass=0;pass<12;++pass){
                double low=-1.;
                for(int s=0;s<Count;++s)for(int i=one.begin[s];i<one.end[s];++i)
                    low=FMath::Max(low,-one.press(one.laid(Picking->W.Sections[s].Vertex[i]*.01)).Z);
                one.wall[0].h+=one.at.Z-clear-low;
            }
            const double h=.00002;
            for(int s=0;s<Count;++s){
                auto& sec=Picking->W.Sections[s];
                for(int i=one.begin[s];i<one.end[s];++i){
                    // Carry the surface frame through the turn and the press together.
                    const V3 q=sec.Vertex[i]*.01,nq=sec.Normal[i],tq=weft54(sec.Tangent[i],0).GetSafeNormal(),bq=nq^tq;
                    const bool flip=turned54(sec.Tangent[i],nullptr);
                    const V3 t=one.press(one.laid(q+tq*h))-one.press(one.laid(q-tq*h));
                    const V3 b=one.press(one.laid(q+bq*h))-one.press(one.laid(q-bq*h));
                    sec.Vertex[i]=(bed+one.at+one.press(one.laid(q)))*100.;
                    sec.Normal[i]=((t/h)^(b/h)).GetSafeNormal();
                    sec.Tangent[i]=FProcMeshTangent((t/h).GetSafeNormal(),flip);
                }
            }
        }
    }
