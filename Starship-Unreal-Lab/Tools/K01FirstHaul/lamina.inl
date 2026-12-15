    // Hydroponic butterhead. One rosette grows outwards, off the plug.
    // Axial position follows leaf age, not a stack of identical stems.
    // The petiole rises through the plug. Unsupported margins turn down
    // outside the cup, while a younger blade rolls around the heart.
    void headLeaf(V3 at,int id,double scale,bool tender,bool packed=false,bool farRow=false){
        const int count=packed?14:farRow?(tender?8:11):tender?10:18;
        const double salt=id*.727069;
        const double vigor=FMath::Sin(salt*8.672);
        const double across=scale*(.986+.073*FMath::Sin(3.782*salt));
        const double stretch=scale*(1.+.087*vigor);
        spun(Glass,packed?at:at-Z*.008,at+Z*(.051*scale),packed?.015:.021,.012,12);
        const V3 lean=(X*FMath::Sin(salt)+Y*FMath::Cos(salt))*(.025*scale);
        for(int i=0;i<count;++i){
            const double age=1.-(i+.36)/count;
            const double a=i*2.39996323+id*.844979;
            const double e=FMath::Cos(a*4.034),v=FMath::Sin(6.923*a+id);
            const double az=a+.216*v;
            const V3 dir=X*FMath::Cos(az)+Y*FMath::Sin(az);
            const V3 tangent=Z^dir;
            const double fan=age*age*(3.-2.*age);
            const double foot=packed?(.746+.267*(1.-fan)+.067*e):(1.078+.063*(1.-fan)+.105*e);
            const double turn=packed?(.266+.082*(1.-fan)+.057*v):(.804-2.37*fan+.092*v);
            const double length=packed?(.174+.025*fan+.005*e)*scale
                                      :(.137+.113*fan+.021*FMath::Sin(UE_PI*age)+.014*e)*stretch;
            const double girth=across*(.050+.049*fan+.008*e+.009*vigor);
            const double twist=.198*e+.217*v;
            const double attachment=scale*(.004+(packed?.016:.035)*(1.-age));
            const double rootphase=salt+i*.688;
            auto& sec=W.Sections[(age<.37||(i+id)%19==3)?Mark:Glass];
            const int start=sec.Vertex.Num();
            const int rows=farRow?9:packed?14:tender?12:19,cols=farRow?4:packed?8:tender?8:10;
            for(int k=0;k<=rows;++k){
                const double u=double(k)/rows;
                const double t=.56*u+.22*(1.-FMath::Cos(UE_PI*u));
                const double arch=FMath::Sin(UE_PI*t);
                const double neck=FMath::Sin(UE_PI*(.004+.984*t*(.287+.713*t)));
                const double spread=FMath::Sqrt(FMath::Max(.0001,neck))*(.28+1.01*FMath::Sin(t*1.91));
                const double width=girth*spread*(packed?.898:1.);
                const double phase=rootphase+t*(19.+3.*v);
                // A curved midrib of constant arc length. Distance cannot
                // reverse just before a rolled tip on a younger leaf.
                const double halfTurn=.5*turn*t;
                const double chord=length*t*(FMath::Abs(halfTurn)<.00001?1.:FMath::Sin(halfTurn)/halfTurn);
                const double r=.008+chord*FMath::Cos(foot+halfTurn);
                const double h=attachment+chord*FMath::Sin(foot+halfTurn);
                const double slope=foot+2.*halfTurn;
                const double tilt=FMath::Sin(slope),loft=FMath::Cos(slope);
                const double fall=t*t*t;
                const V3 drift=lean*(t*.586+arch*.23);
                for(int col=0;col<=cols;++col){
                    const double x=col*2./cols-1.;
                    const double s=x*(.848+.152*x*x);
                    const double flank=s*s,edge=flank*flank;
                    const double roll=FMath::Sin(phase+3.574*s)+.48*FMath::Cos(phase*1.518+4.87*s);
                    const double tuck=FMath::Sin(phase*.628+s*7.17);
                    const double bank=s*width*(1.+s*.042*v+.056*edge*roll)
                                       +scale*(.011*v*fall+.009*arch*e);
                    // Sweep the flanks in the normal plane of the rib.
                    const double cup=width*flank*(.407-.426*fan*t+.087*roll);
                    const double rib=scale*spread*(.0035*flank/(.033+flank)+.0019*tuck*flank);
                    const double rollUp=cup+rib+width*(twist*s*t+.063*edge*roll-.095*fall*edge);
                    double altitude=h+loft*rollUp;
                    V3 planar=dir*(r-tilt*rollUp*(packed?.71:1.))+tangent*bank+drift;
                    if(packed){
                        // Trimmed hearts in staggered files. The rib goes up;
                        // the flanks compress laterally against their neighbours.
                        const double len=FMath::Sqrt(planar.X*planar.X+planar.Y*planar.Y);
                        const double x1=len/.086;
                        planar=planar*(.954/FMath::Sqrt(1.+x1*x1));
                        altitude=h+.28*loft*rollUp;
                    }
                    const V3 p0=at+planar+Z*altitude;
                    sec.Vertex.Add(p0*100.);
                    sec.UV.Emplace(.5+.5*s,t);
                }
            }
            // Tangent follows leaf width. Build it from the actual strip so
            // the normal map follows each wavy edge and the rounded blade tip.
            for(int k=0;k<=rows;++k)for(int col=0;col<=cols;++col){
                int n=start+k*(cols+1)+col;
                const auto tx=sec.Vertex[n+(col<cols)]-sec.Vertex[n-(col>0)];
                const auto ty=sec.Vertex[n+(k<rows)*(cols+1)]-sec.Vertex[n-(k>0)*(cols+1)];
                sec.Normal.Add((ty^tx).GetSafeNormal());
                sec.Tangent.Emplace(tx.GetSafeNormal(),true);
                if(k<rows&&col<cols){
                    sec.Face.Append({n,n+1,n+cols+2});sec.Face.Append({n,n+cols+2,n+cols+1});
                }
            }
        }
    }
    Harvest* Picking=nullptr;
    void fillReturn(V3 origin,V3 axis,int id){
        if(!Picking)return;
        const auto crosswise=Z^axis;
        for(int row:{-1,1})for(int n=-1;n<=1;++n){
            const int key=id+79*row+563*n;
            const double a=.168*n+.006*row+.003*FMath::Cos(1.58*key);
            const double b=.079*row+.003*FMath::Sin(.638*key);
            Picking->headLeaf(origin+Z*.042+axis*a+crosswise*b,key,1.+.051*FMath::Sin(.473*key),false,true);
        }
    }
