// UV0 is fixed in metres on the station, UV1/2 are the distance fields
    // of the actual rolled panel. A moving door never swims through its finish.
    TArray<V2> MidCm,SpanCm;
    void rolled(int32 First){
        double u0=UV[First].X,u1=u0,v0=UV[First].Y,v1=v0;
        const int32 Size=Vertex.Num();
        for(int32 k=First+1;k<Size;k++){
            u0=FMath::Min(u0,UV[k].X);u1=FMath::Max(u1,UV[k].X);
            v0=FMath::Min(v0,UV[k].Y);v1=FMath::Max(v1,UV[k].Y);
        }
        V2 Centre((u0+u1)*.5,(v0+v1)*.5),Half((u1-u0)*65.,(v1-v0)*65.);
        // Stagger the embossing origin across separate rolls without breaking
        // derivatives across the triangulation of this one manufactured face.
        V2 Roll(FMath::Frac(u0*.391+v1*.72),FMath::Frac(u1*.19+v0*.17));
        for(int32 k=First;k<Size;++k){
            MidCm.Add((UV[k]-Centre)*130.);SpanCm.Add(Half);UV[k]+=Roll;
        }
    }
