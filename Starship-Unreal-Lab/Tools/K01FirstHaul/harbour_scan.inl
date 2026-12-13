// Lab-only. Check all the added triangles against the full existing pressure
    // volume and its approaches, not just the end of the coupling.
    int64 faceCount=0,byGate=0,byHall=0;
    FVector ExtentLow(1.e10),ExtentHigh(-1.e10);
    for(int k=0;k<Count;++k){
        const auto& Section=M.Sections[k];
        const auto& Indices=Section.Face;
        for(int j=Starts[k];j<Indices.Num();j+=3){
            FBox Tri(ForceInit);
            for(int n=0;n<3;n++)Tri+=Section.Vertex[Indices[j+n]]*.01;
            faceCount++;
            if(Tri.Intersect(FBox(V3(-48.59,-23.99,-2.74),V3(48.58,23.99,22.91)))){
                ++byHall;
                ExtentLow=ExtentLow.ComponentMin(Tri.Min);
                ExtentHigh=ExtentHigh.ComponentMax(Tri.Max);
            }
            if(Tri.Intersect(FBox(V3(48.58,-26.00,-10.),V3(310.,26.,30.))))++byGate;
        }
    }
    FString Inspection=FString::Printf(TEXT("%d %lld %lld %lld %s %s"),Profile,faceCount,byHall,byGate,
                                     *ExtentLow.ToString(),*ExtentHigh.ToString());
    FFileHelper::SaveStringToFile(Inspection,*(FPaths::ProjectSavedDir()/TEXT("berth-clearance.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
