// The fourth crop house. Its return line lands on the existing condenser.
    // Two unequal fields share their outer headers and stand on a curved
    // lower tie. The third range by the door has its own actuated shades.
    void terrace(){
        const V3 tip=root(1.035),in=along(1.035);
        const V3 knuckle=tip+in*28.;
        const V3 elbow(356.,-150.,73.);
        const V3 foot(503.,-166.,-60.);
        auto node=[&](double f){
            return foot+V3(75.*f+51.*f*f,123.*f,102.*f-43.*f*f);
        };
        auto axis=[&](double f){return (node(f+.001)-node(f-.001)).GetSafeNormal();};
        auto back=[&](double f){return perp(axis(f),V3(.86,-.66,-.06));};
        auto sky=[&](double f){return (back(f)^axis(f)).GetSafeNormal();};
        auto st=[&](double f){return node(f)+sky(f)*(60.+11.*f+8.*FMath::Sin(f*UE_PI));};
        auto column=[&](double f){return st(f)+sky(f)*(9.+(1.-f)*19.);};
        auto bridge=[&](V3 a,V3 b,int n){
            V3 l=(b-a).GetSafeNormal(),u=perp(l,Z),s=l^u;
            hull(Primer,a-l*1.4,b+l*1.4,u,8.7,9.1,8.7,9.1,.27,Edge);
            for(double j:{-1.,1.}){
                const V3 o=s*(j*4.18);
                spun(Porcelain,a+o-u*3.3,b+o-u*3.3,1.49,1.48,10);
                spun(Edge,a+o-u*6.,b+o-u*6.,.91,.91,10);
                hull(Edge,a+o+u*3.6,b+o+u*3.6,s,1.89,1.63,1.88,1.62);
                for(int i=0;i<n;i++){
                    V3 x=a+(b-a)*((i+.1)/n)+o;
                    hull(HardSteel,x-u*6.3,x+u*4.,l,1.7,1.38,1.72,1.5);
                    V3 at=x+(b-a)*(.46/n)+s*(.46*j);
                    panel(Seal,at,l,u,s*j,5.73,2.51,.62,.32);
                    panel(i%4?Lamp:Glass,at+s*j*.076,l,u,s*j,4.88,.93,.17,.19);
                    brace(Edge,x-u*11.5,x-u*3.,1.22);
                    brace(Edge,x-u*11.5,x+(b-a)*(1./n)-u*3.,.98);
                }
                hull(HardSteel,a+o-u*11.23,b+o-u*11.23,s,1.37,2.25,1.36,2.27);
            }
        };
        bridge(knuckle,elbow,13);
        bridge(elbow,column(0.),16);
        // Tie the elbow to both transfer floors. Water and grain can
        // travel through the upper and lower ways independently.
        auto knee=elbow+X*65.-Y*27.-Z*36.;
        hull(HardSteel,elbow,knee,Y,14.,12.,11.,17.);
        hull(Edge,knee,st(0.),Z,15.,13.,17.,14.);
        hull(Primer,knee,node(0.)+sky(0.)*13.,Y,17.,15.,12.,9.);
        hub(knee,sky(0.),10.7,13.,3);
        for(double j:{-1.,1.}){
            auto v=Y*j*4.+X*j*4.;
            spun(Porcelain,elbow+v,knee+v*1.45,1.37,1.37,12);
            spun(Primer,knee+v*1.45,node(0.)+sky(0.)*13.+v*1.64,1.72,1.72,12);
        }
        hub(elbow,Z,8.32,14.,2);
        // Water tower and lock at the two ends of the glazed gallery.
        // A rotated plane on the service side gives the roof its own catchment.
        for(double f:{0.,1.}){
            const V3 a=node(f),up=sky(f),u=axis(f),w=back(f);
            const double side=f>.5?1.:-1.;
            const V3 h=column(f),low=a-up*(f>.5?24.:12.);
            hull(HardSteel,low,h,u,15.,25.,17.,19.,.25);
            for(double d:{-1.,1.}){
                V3 x=a+w*(d*10.9),y=h+w*(d*8.96);
                spun(Porcelain,x-up*9.,y,3.74,3.38,16);
                spun(Edge,x+u*(5.*side)-up*10.,y+u*(5.*side),2.25,1.85,12);
                for(int j=0;j<10;j++){
                    V3 q=x+(y-x)*(.04+j*.103);
                    spun(j%3?Edge:Primer,q-up,q+up*.81,4.7,4.74,12);
                    hull(Primer,q-w*2.,q+u*(7.*side),up,2.1,5.,2.16,4.4);
                }
            }
            hub(a,up,15.23,19.,3);
            hub(h,up,12.42,17.5,3);
            V3 landing=a+u*(side*14.);
            cistern(landing+up*(f>.5?19.:34.),up,8.01,f>.5?65.:79.,Porcelain);
            for(int j=0;j<4;j++){
                V3 k=landing+up*(2.+j*15.);
                spun(j==1?Primer:Edge,k-up*1.6,k+up*1.7,8.62,8.62,20);
                hull(Primer,k,k-u*(side*13.),up,4.1,11.,4.,8.);
            }
            spun(Primer,h+up*7.,h+up*18.,8.73,4.48,24);
            spun(HardSteel,h+up*17.5,h+up*27.,2.56,2.37,16);
            spun(Lamp,h+up*27.,h+up*27.8,2.17,2.14,16);
        }
        // Cradle carried between the two dry galleries. Stanchions on the
        // water and grain ducts tie the shoulder frames of the two houses.
        for(int k=0;k<8;k++){
            const double f=k/8.,g=(k+1)/8.;
            const V3 u=axis(f),w=back(f),v=sky(f);
            for(double j:{-1.,1.}){
                auto toe=[&](double t){return node(t)+j*back(t)*17.-sky(t)*8.;};
                auto shoulder=[&](double t){return st(t)+j*back(t)*10.+sky(t)*8.;};
                V3 a=toe(f),b=toe(g),e=shoulder(f),h=shoulder(g);
                hull(Primer,a-u*.25,b+u*.25,v,3.57,3.53,3.61,3.56);
                spun(Porcelain,a-v*1.6,b-sky(g)*1.6,1.14,1.14,9);
                hull(Edge,e-u*.16,h+u*.16,v,2.21,2.24,2.22,2.31);
                spun(HardSteel,e+v,h+sky(g),1.03,1.02,10);
                brace(Edge,a,node(g)-sky(g)*17.,1.22);
                brace(Edge,a,node(f)-v*17.,1.25);
                if(k>0&&k%2==0){
                    hull(HardSteel,a,node(f)+v*33.+w*j*26.,u,2.53,3.1,3.92,3.85);
                    hull(Porcelain,node(f)+v*33.+w*j*26.,st(f)-v*6.+w*j*22.,u,4.1,4.37,3.36,3.8);
                    hull(Edge,st(f)-v*6.+w*j*22.,e,u,3.4,4.,3.,3.8);
                }
            }
            hull(HardSteel,node(f)-v*17.-u*.4,node(g)-sky(g)*17.+u*.4,v,5.,5.,5.,5.);
            hull(Primer,column(f)-u*.31,column(g)+u*.31,v,7.41,8.3,7.41,8.3);
            hull(Edge,st(f)+v*7.,column(f),w,9.5,5.72,6.,3.);
            for(double j:{-1.,1.}){
                spun(Porcelain,column(f)+w*(j*4.2),column(g)+back(g)*(j*4.2),1.18,1.19,12);
                hull(Primer,st(f)+v*7.+w*j*11.,column(f)+w*j*3.,u,2.8,3.4,3.,4.1);
            }
        }
        auto glasshouse=[&](bool high,double lo,double hi,int n){
            auto base=[&](double f){
                return high?st(f)-sky(f)*14.:node(f)+sky(f)*11.;
            };
            auto r=[&](double f){
                return (high?18.7:23.9)*(.723+.277*FMath::Sin((f-lo)*UE_PI/(hi-lo)));
            };
            auto outward=[&](double f,double x){
                return sky(f)*FMath::Cos(x)+back(f)*FMath::Sin(x);
            };
            auto facet=[&](double f,double x){return base(f)+outward(f,x)*r(f);};
            constexpr int steps=20;
            const double start=-1.954,stop=1.954,step=(stop-start)/steps;
            for(int k=0;k<=n;k++){
                const double f=lo+(hi-lo)*k/n,g=lo+(hi-lo)*(k+1)/n;
                const V3 h=base(f),u=axis(f),v=sky(f),w=back(f);
                const V3 heel=h-v*r(f)*.375;
                const bool primary=k%3==0||k==n;
                for(int i=0;i<steps;i++){
                    double x=start+i*step,y=x+step;
                    V3 a=facet(f,x),b=facet(f,y);
                    V3 N=outward(f,.5*(x+y));
                    if(primary){
                        brace(Porcelain,a,b,.88);
                        brace(Edge,a-outward(f,x)*1.56,b-outward(f,y)*1.56,.47);
                        if(i%2==0)brace(Primer,a-N*1.72,a+N*.34,.54);
                    }else brace(Edge,a,b,.31);
                    if(k==0||k==n){
                        patch((i<3||i>16)?Primer:Glass,a,b,(b-heel)*.23+heel,(a-heel)*.23+heel,k?u:-u);
                        // Back the inner spoke openings with a sealed header.
                        V3 b1=(b-heel)*.23+heel,a1=(a-heel)*.23+heel;
                        V3 q=k?u:-u;
                        Loop cover; cover.Add(heel*100.); cover.Add(a1*100.); cover.Add(b1*100.);
                        W.Sections[HardSteel].cap(cover,q,v);
                        brace(Edge,a,heel,.56);
                    }
                    if(k==n)continue;
                    V3 c=facet(g,x),d=facet(g,y);
                    const bool shade=i<2||i>17||(i>=13&&i<=17&&k%6>=3);
                    patch(shade?(i==15?Porcelain:Primer):Glass,a,b,d,c,N);
                    if(i%2==0)brace(i%8?Edge:Porcelain,a,c,.398);
                }
                hull(HardSteel,heel-w*r(f),heel+w*r(f),u,2.13,1.57,2.13,1.57);
                if(primary){
                    hull(Primer,heel-w*r(f)*.97,heel-v*6.,u,2.76,2.27,3.24,2.84);
                    hull(Primer,heel+w*r(f)*.97,heel-v*6.,u,2.76,2.27,3.24,2.84);
                }
                if(k==n)continue;
                const V3 next=base(g)-sky(g)*r(g)*.375;
                const V3 w2=back(g),v2=sky(g);
                patch(Seal,heel-w*r(f),heel+w*r(f),next+w2*r(g),next-w2*r(g),v);
                for(double j:{-1.,1.}){
                    const V3 a=heel+j*w*r(f),b=next+j*w2*r(g);
                    hull(Primer,a-u*.34,b+u*.34,v,4.2,2.68,4.2,2.68);
                    spun(Porcelain,a+v*1.7,b+v2*1.7,.65,.65,8);
                }
                // Each bed has a lit row and a dark water tray behind glass.
                for(int i=-4;i<=4;i++){
                    double width=i*.173, rise=.016+.038*(4-FMath::Abs(i));
                    auto at=[&](double t){return base(t)+back(t)*r(t)*width+sky(t)*(r(t)*(rise-.375));};
                    V3 a=at(f),b=at(g);
                    if(i==0){
                        hull(Edge,a,b,w,2.,2.1,2.,2.1);
                        hull(Lamp,a+v,b+v2,w,1.,.26,1.,.26);
                    }else{
                        hull(Primer,a,b,w,2.46,2.86,2.55,2.81);
                        const double height=1.6+((i*i+k*3+(high?5:0))%7)*.28;
                        hull((k+i)%5?Lamp:Primer,a+v*1.91,b+v2*1.91,w,2.06,height,2.12,height);
                    }
                }
                for(int j=0;j<3;j++){
                    double d=.085+j*.274;
                    V3 a=h-w*r(f)*(.759-d*.39)+v*d*r(f);
                    V3 b=base(g)-w2*r(g)*(.759-d*.39)+v2*d*r(g);
                    hull(j==1?Primer:Edge,a,b,w,3.12,2.33,3.19,2.43);
                    panel(j==1||k%5?Lamp:Glass,(a+b)*.5-w*1.88,u,v,-w,(b-a).Size()-.87,1.24,.61,.23,.055);
                    if(primary)brace(Edge,heel-w*r(f)*.75,a,.66);
                }
            }
        };
        glasshouse(false,.065,.53,8);
        glasshouse(false,.57,.934,6);
        glasshouse(true,.07,.416,6);
        glasshouse(true,.461,.937,9);
        // Pressure locks interrupt the barrel vaults; each has an access
        // trunk on the same radial line as the active row of transplant trays.
        hub(node(.548)+sky(.548)*9.,axis(.548),11.87,11.,3);
        hub(st(.439)-sky(.439)*13.,axis(.439),10.71,10.,2);
        for(int k=0;k<8;k++){
            double f=k/8.,g=(k+1)/8.;
            spun(HardSteel,node(f)-axis(f)*.12,node(g)+axis(g)*.12,6.1,6.11,12);
            spun(Edge,st(f)+sky(f)*7.,st(g)+sky(g)*7.,3.4,3.4,12);
        }
    }
