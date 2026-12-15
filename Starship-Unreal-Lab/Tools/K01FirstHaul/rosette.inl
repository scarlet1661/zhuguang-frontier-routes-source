    // The longitudinal sections share a family of nested cups. The polar
    // angle is evaluated at actual reach, not relative progress on an
    // individual blade. A short leaf can never jump across a longer one.
    // Local corrugation consumes only part of the separation between ranks.
    void headLeaf(V3 at,int id,double scale,bool tender,bool packed=false,bool farRow=false){
        const int count=packed?14:farRow?(tender?9:13):tender?11:17;
        const double salt=id*.727069;
        const double vigor=FMath::Sin(salt*8.672);
        const double radius=packed?.172*scale:(.139+.041*scale+.008*vigor)*FMath::Min(1.,scale);
        const double height=packed?.171*scale:(.147+.060*scale)*FMath::Min(1.,scale);
        const double neck=FMath::Min(1.,scale);
        spun(Glass,packed?at:at-Z*.008,at+Z*(.044*neck),packed?.013:.019,.011,16);
        const V3 lean=(X*FMath::Sin(salt)+Y*FMath::Cos(salt))*(packed?.019:.060);
        for(int i=0;i<count;++i){
            const double age=1.-(i+.52)/count;
            const double a=i*2.39996323+id*.844979;
            const double e=FMath::Cos(a*4.034),v=FMath::Sin(6.923*a+id);
            const double az=a+.047*v;
            const double body=packed?(.74+.122*age+.024*e):(.467+.505*age+.111*FMath::Sin(UE_PI*age)+.032*v);
            const double rootphase=salt+i*.688;
            auto& sec=W.Sections[age<.41?Mark:Glass];
            const int start=sec.Vertex.Num();
            const int rows=farRow?12:packed?15:tender?15:20,cols=farRow?6:packed?8:tender?8:10;
            for(int k=0;k<=rows;++k){
                const double u=double(k)/rows;
                const double t=.56*u+.22*(1.-FMath::Cos(UE_PI*u));
                const double edge=FMath::Sin(UE_PI*t);
                const double breadth=.96*(.42+.66*t)*FMath::Sqrt(FMath::Max(.0,edge+.013*t))+
                                     .283*(1.-t)*(1.-t)+.018+.029*(1.-age)*(tender?1.:.33);
                for(int col=0;col<=cols;++col){
                    const double s=col*2./cols-1.;
                    const double flange=s*s, margin=flange*flange;
                    const double lip=FMath::Sin(rootphase+s*1.81+t*17.2);
                    const double lobe=FMath::Sin(2.11*rootphase+6.54*s+9.1*t);
                    const double wave=(.019*lip+.011*lobe)*margin;
                    const double phi=az+s*breadth*(.983+.047*e+wave)+t*.044*v;
                    // Rounding the toe in both coordinates avoids a flat
                    // cut at the last sample. Keep an actual strip of tissue
                    // across the end, without a collapsed pole.
                    const double d=body*t*(1.-.037*flange*edge+.005*margin*edge*lip);
                    const double cup=.575+.333*age+(.857*age-.42)*d;
                    const double rib=.015*(1.-.86*t*t*t*t)/(1.+16.*flange);
                    const double ripple=edge*(1.-.68*t*t*t*t)*(wave+.012*s*v-.058*flange+.006*s*lobe);
                    const double pitch=(packed?.66:1.)*(cup+rib+ripple+.012*e*d);
                    const V3 ray=X*FMath::Cos(phi)+Y*FMath::Sin(phi);
                    const double reach=.009*neck+radius*d*FMath::Sin(pitch);
                    const double h=neck*(.009+.027*(1.-age))+height*d*FMath::Cos(pitch);
                    // The footprint is bounded by the actual 413 mm socket
                    // spacing or by half the carrier pitch on the way home.
                    const double bound=packed?.071:.192;
                    double r=reach;
                    if(packed)r=reach/FMath::Sqrt(1.+(reach/bound)*(reach/bound));
                    else if(reach>.17){
                        const double q=(reach-.17)/(bound-.17);
                        r=.17+(reach-.17)/FMath::Sqrt(1.+q*q);
                    }
                    const V3 p0=at+ray*r+(Z+lean)*h;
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
                    // Shorten the diagonal on the tapered, turned-over tip.
                    // Keep the old winding for the two-sided lamina.
                    if((col<cols/2)==(k*2>=rows)){
                        sec.Face.Append({n,n+1,n+cols+1});sec.Face.Append({n+1,n+cols+2,n+cols+1});
                    }else{
                        sec.Face.Append({n,n+1,n+cols+2});sec.Face.Append({n,n+cols+2,n+cols+1});
                    }
                }
            }
        }
    }
