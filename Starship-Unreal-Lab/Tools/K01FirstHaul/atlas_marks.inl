    // Host-owned chart plates. Never store a pointer to a relocatable array
    // element. Each preview uses an already registered landmark in decoration.
    using FStock=TFunction<const FSlateBrush*(const FString&)>;
    TMap<FString,const FSlateBrush*> Plates;
    FString Candidate;
    static FString Motif(const FNode& N){
        if(N.Star)return TEXT("AtlasSun");
        if(N.Group&&!N.Body.IsEmpty())return N.Body==TEXT("mining_moon")?TEXT("AtlasAnvil"):TEXT("AtlasTide");
        if(N.Id==TEXT("relay"))return TEXT("AtlasRelay");
        if(N.Id==TEXT("meadow"))return TEXT("AtlasMeadow");
        if(N.Id==TEXT("haven"))return TEXT("Crown");
        return FString();
    }
    // All projected positions remain metric. Only the glyph subtended by
    // each landmark is enlarged, with neighbouring glyphs limiting its size.
    float SizeOf(const FNode& Node)const{
        if(Node.Sign.IsEmpty())return 11.f;
        const float Base=Node.Star?46.f:Node.Group?(Node.Body.IsEmpty()?38.f:62.f):41.f;
        return FMath::Clamp(Base*float(3.2/Node.Depth),27.f,Base*1.24f);
    }
    void FitMarkers(TArray<FSlateRect>& Obstacles){
        for(auto& Node:Nodes){
            Node.At=Project(Node.P);
            Node.Depth=Distance-((Node.P-Center)/Radius).Dot(Back);
            Node.Visible=Node.Depth>.12&&OnChart(Node.At);
            Node.Sign=Motif(Node);
        }
        for(auto& Node:Nodes)if(Node.Visible){
            float R=SizeOf(Node);
            for(const auto& Neighbour:Nodes)
                if(&Neighbour!=&Node&&Neighbour.Visible)
                    R=FMath::Min(R,float((Neighbour.At-Node.At).Size()*.39));
            R=FMath::Min(R,FMath::Min(FMath::Min(float(Node.At.X-3),float(997-Node.At.X)),FMath::Min(float(Node.At.Y-73),float(679-Node.At.Y))));
            Node.R=FMath::Max(10.f,R);
            const float Width=FMath::Max(24.f,Node.R+7.f);
            Obstacles.Add(FSlateRect(Node.At.X-Width,Node.At.Y-Width,Node.At.X+Width,Node.At.Y+Width));
        }
    }
