// UV3 carries a local pair of form factors. All axes here are
            // fixed to the quay, long before it is rotated into ship space.
            TArray<V2> Returns;
            const bool Structural=!FCString::Strcmp(TagName,TEXT("RelayEquipment"))
                    || !FCString::Strcmp(TagName,TEXT("PortLighter")) || !FCString::Strcmp(TagName,TEXT("Mooring"))
                    || !FCString::Strcmp(TagName,TEXT("MeadowExchange"));
            if(Structural){
                const bool Glazed=(i==Glass || i==Lamp || i==Frost);
                Returns.Reserve(S0.Vertex.Num());
                // The upper dome and warm light from the gallery on the
                // inboard side of the quay are different irradiance sources.
                for(int v=0;v<S0.Vertex.Num();v++){
                    const V3& A=S0.Normal[v];
                    const V3& P=S0.Vertex[v];
                    const V2& Ext=S0.SpanCm[v];
                    const double sky=.10+.265*FMath::Max(0.,A.X*.70-A.Y*.26+A.Z*.646);
                    double apron=.026+.132*FMath::Max(0.,-A.X*.22+A.Y*.57-A.Z*.79);
                    const double li=FMath::Clamp(1.-FMath::Abs(P.Z-924.)/8900.,0.,1.);
                    apron+=.035*li;
                    const bool mode=Glazed && Ext.Y>=26. && Ext.Y<=226. && Ext.X>=29. && Ext.X<=502.;
                    if(mode){
                        // Derive one number per contiguous face, never per corner.
                        const V2& coord=S0.MidCm[v];
                        const V2& uv=S0.UV[v];
                        const double hash=FMath::FloorToDouble(uv.X*52.-coord.X*.4+.21)*.09121+
                                      FMath::FloorToDouble(uv.Y*52.-coord.Y*.4+.21)*.062312;
                        apron=2.+.06+.88*FMath::Frac(FMath::Abs(hash));
                    }
                    Returns.Emplace(sky,apron);
                }
            }
