        auto Print=[&](const FString& Key,FVector2D P,FVector2D Size){
            FSlateDrawElement::MakeBox(Out,Layer,G.ToPaintGeometry(FVector2f(Size),FSlateLayoutTransform(FVector2f(P))),Plates.FindChecked(Key),ESlateDrawEffect::None,FLinearColor::White);
        };
        Print(TEXT("AtlasNight"),FVector2D(0,0),FVector2D(1000,740));
        Layer+=1;
        // Each sweep is a local isodistance curve passing through the real
        // planet. Do not draw a Kepler orbit for points with no orbital data.
        if(Camera->Focus.IsEmpty()&&Camera->System==TEXT("home")){
            const auto Origin=WFWorldReference::StarCenter(Camera->System);
            for(const FNode& Node:Nodes)if(Node.Group&&!Node.Body.IsEmpty()){
                const auto Rel=Node.P-Origin;
                const auto Tangent=Rel.Cross(FVector3d::YAxisVector).GetSafeNormal()*Rel.Size();
                if(Tangent.IsNearlyZero())continue;
                const double Extent=FMath::Min(1.65,Radius*.93/Rel.Size());
                for(int K=-6;K<6;++K){
                    TArray<FVector2D> Arc;
                    for(int J=0;J<=14;++J){
                        const double A0=Extent*(K+J/14.)/6.;
                        const FVector3d L=Origin+Rel*FMath::Cos(A0)+Tangent*FMath::Sin(A0);
                        if(Distance-((L-Center)/Radius).Dot(Back)>.12)Arc.Add(Project(L));
                    }
                    auto Color=Ink(TEXT("82a6bd"));Color.A=.31*(1.-FMath::Abs(K+.5)/6.);
                    if(Arc.Num()>1)Line(Arc,Color,1.1f);
                }
            }
        }else if(!Camera->Focus.IsEmpty()&&Camera->System==TEXT("home")){
            for(const auto& Planet:WFStellar::Bodies())if((Planet.Center-Center).Size()<Radius*2&&Planet.Radius<Radius*2){
                // The local planet carries its true projected radius. The icons above it do not.
                const FVector2D C0=Project(Planet.Center);
                const double D=Distance-((Planet.Center-Center)/Radius).Dot(Back);
                const double R0=(Project(Planet.Center+Right*Planet.Radius)-C0).Size();
                if(D>.22&&R0>3&&R0<1600){
                    auto C=Muted;C.A=.28;Ring(C0,float(R0+5),C);
                    const double W=R0/.419;
                    const bool Farm=Nodes.ContainsByPredicate([](const FNode& N){return N.Body==TEXT("agri_world");});
                    if(Farm)Print(TEXT("AtlasTide"),C0-FVector2D(.5*W,.5*W),FVector2D(W,W));
                }
            }
        }
        Layer+=3;
        auto Segment=[&](const FNode& Base,const FNode& End,bool Pending){
            const auto Heading=(End.At-Base.At).GetSafeNormal();
            const auto A=Base.At+Heading*(Base.R+11),B=End.At-Heading*(End.R+11);
            const double Span=(B-A).Dot(Heading);
            if(Span<18.)return;
            auto C=Pending?TextInk:Amber;C.A=Pending?.74f:.82f;
            if(Pending){
                for(double K=0;K<Span;K+=17)
                    Line({A+Heading*K,A+Heading*FMath::Min(K+9.,Span)},C,1.5f);
            }else Line({A,B},C,1.7f);
            const auto Mid=A+Heading*(Span*.61);
            const auto V=FVector2D(Heading.Y,-Heading.X);
            Line({Mid-Heading*6.+V*6.,Mid+Heading,Mid-Heading*6.-V*6.},C,2.2f);
        };
        const auto* OriginNode=Nodes.FindByPredicate([](const FNode& N){return N.Visible&&N.Current;});
        if(OriginNode&&!Flight)for(const auto& Node:Nodes)if(Node.Visible&&!Node.Current&&(Node.Committed||Node.Preview))
            Segment(*OriginNode,Node,Node.Preview);
        TArray<int> Order;for(int I=0;I<Nodes.Num();++I)if(Nodes[I].Visible)Order.Add(I);Order.Sort([&](int A0,int B0){return Nodes[A0].Depth>Nodes[B0].Depth;});
        for(int I:Order){
            const FNode& Node=Nodes[I];const auto& At=Node.At;float R=Node.R;
            const FLinearColor C=Node.Current?Teal:Node.Committed?Amber:Node.Preview?TextInk:Muted;
            Layer+=2;
            if(!Node.Sign.IsEmpty()){
                const bool Tall=Node.Star||(!Node.Body.IsEmpty()&&Node.Group);
                const double Width=R*(Node.Star?5.18:Node.Sign==TEXT("AtlasTide")?2.386:Node.Sign==TEXT("AtlasAnvil")?2.22:2.42);
                const FVector2D Size(Width,Tall?Width:.75*Width);
                Print(Node.Sign,At-Size*.5,Size);
            }else{
                Ring(At,R*.67f,C);Rect(At-FVector2D(2,2),{4,4},C);
            }
            if(!Node.Star){
                auto Outer=C;Outer.A=Node.Preview||Node.Current||Node.Committed?.94f:.27f;
                for(int Q=0;Q<4;++Q){
                    TArray<FVector2D> Graduation;
                    for(int K=-5;K<=5;++K){
                        const double A0=PI*(Q*.5+.25+K*.019);
                        Graduation.Add(At+FVector2D(FMath::Cos(A0),FMath::Sin(A0))*(R+6));
                    }
                    Line(Graduation,Outer,1.6f);
                }
            }
        }
        Layer+=2;
        for(int I:Order){
            const FNode& Node=Nodes[I];const FVector2D At=Node.At;
            const FVector2D End(FMath::Clamp(At.X,double(Node.Bounds.Left),double(Node.Bounds.Right)),FMath::Clamp(At.Y,double(Node.Bounds.Top),double(Node.Bounds.Bottom)));
            if((End-At).Size()>Node.R+30){
                auto Stem=Muted;Stem.A=.55f;
                Line({At+(End-At).GetSafeNormal()*(Node.R+9),End},Stem);
            }
            auto Paper=Ink(TEXT("061422"));Paper.A=.79f;
            FSlateDrawElement::MakeBox(Out,Layer+2,G.ToPaintGeometry(FVector2f(Node.Bounds.Right-Node.Bounds.Left+8,Node.Bounds.Bottom-Node.Bounds.Top+2),FSlateLayoutTransform(FVector2f(Node.Label-FVector2D(4,1)))),White,ESlateDrawEffect::None,Paper);
            Text(Node.Label,Node.Name,Node.Current?Teal:Node.Committed?Amber:Node.Star?Ink(TEXT("f6dab2")):TextInk);
            if(Node.Task||Node.Preview){
                const auto P0=FVector2D(Node.Bounds.Left,Node.Bounds.Bottom-1);
                FSlateDrawElement::MakeBox(Out,Layer+3,G.ToPaintGeometry(FVector2f(Node.Task?14:24,2),FSlateLayoutTransform(FVector2f(P0))),White,ESlateDrawEffect::None,Node.Task?Amber:TextInk);
            }
        }
        Layer+=4;
        auto Paper=Ink(TEXT("081522"));Paper.A=.74f;
        Rect({0,0},{1000,66},Paper);Rect({0,685},{1000,55},Paper);
        auto Rule=Ink(TEXT("68879e"));Rule.A=.4f;
        Line({{22,66},{978,66}},Rule);Line({{22,685},{978,685}},Rule);
        Text({24,18},Camera->Focus.IsEmpty()?TEXT("星系总览"):TEXT("‹ 星系总览"),TextInk);
        if(!Camera->Focus.IsEmpty())Text({198,18},Title,Muted);
        Text({859,18},TEXT("复位视角"),TextInk);
        Text({24,698},TEXT("右键旋转    滚轮缩放"),Muted);
        if(!Dock.IsEmpty())Text({450,698},TEXT("停靠港"),Teal);
        if(!Candidate.IsEmpty()&&Candidate!=Destination)Text({570,698},TEXT("虚线  预选"),TextInk);
        Text({735,698},TEXT("目的地"),Amber);
        Text({855,698},TEXT("图标放大"),Muted);
