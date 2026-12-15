        // K-01. All x,y pairs below are forward/starboard metres, +x up.
        // The two plans use the same ship-local frame as the collision walk.
        using P2=FVector2f;
        using Ink=FLinearColor;
        const auto& Game=*Runtime->Game;
        const auto Area=G.GetLocalSize();
        if(Area.X<48||Area.Y<48)return Layer;
        const float W=Area.X,H=Area.Y;
        auto Dye=[](const TCHAR* Hex){return Ink(FColor::FromHex(Hex));};
        const Ink Bone=Dye(TEXT("dce7ea")),Steel=Dye(TEXT("84a3b1")),Joint=Dye(TEXT("527485")),Void=Dye(TEXT("0c1a25"));
        const Ink Deck=Dye(TEXT("1f3949")),Shelf=Dye(TEXT("345464")),Sun=Dye(TEXT("ffca7b")),Sea=Dye(TEXT("85e7c8"));
        auto Box=[&](P2 Top,P2 Ext,Ink C,int Level=0){
            FSlateDrawElement::MakeBox(Out,Layer+Level,G.ToPaintGeometry(Ext,FSlateLayoutTransform(Top)),
                FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,C);
        };
        auto Trace=[&](const TArray<P2>& Knots,Ink C,float Thickness,int Level=1){
            FSlateDrawElement::MakeLines(Out,Layer+Level,G.ToPaintGeometry(),Knots,ESlateDrawEffect::None,C,true,Thickness);
        };
        auto TextAt=[&](P2 Origin,const FString& Words,int Height,Ink C,int Level=4){
            if(Words.IsEmpty())return;
            FSlateFontInfo Info(Font,Height);
            Info.TypefaceFontName=Height>=25?TEXT("Bold"):TEXT("Regular");
            FSlateDrawElement::MakeText(Out,Layer+Level,G.ToPaintGeometry(P2(420,49),FSlateLayoutTransform(Origin)),
                FText::FromString(Words),Info,ESlateDrawEffect::None,C);
        };
        auto Disc=[&](P2 Centre,float Radius,Ink C,int Z){
            TArray<P2> Loop;
            for(int j=0;j<=24;++j){
                const float A=PI*j/12;
                Loop.Add(Centre+P2(FMath::Cos(A),FMath::Sin(A))*Radius);
            }
            Trace(Loop,C,2.5f,Z);
        };
        const auto* Person=Runtime->Player.Get();
        const auto Feet=Person?Person->GetActorLocation():FVector(100.*Game.Feet.Z,100.*Game.Feet.X,100.*Game.Feet.Y);
        const float Heading=Person?FMath::DegreesToRadians(float(Person->GetControlRotation().Yaw)):0.f;
        const P2 Foot(Feet.X/100.,Feet.Y/100.);
        const bool OnApron=!Game.Flight.State.Dock.IsEmpty()&&!Game.Seated&&(!Game.Aboard()||Feet.Z<-60.||FMath::Abs(Foot.Y)>5.4f);
        const bool Ashore=!Game.Flight.State.Dock.IsEmpty()&&(Foot.X < -13.2f||Foot.X > 11.4f||Foot.Y > 7.65f||Foot.Y < -7.1f);
        const bool AtPort=Ashore&&Game.Flight.State.Dock==TEXT("haven");
        const bool Outlying=Ashore&&!AtPort;
        const P2 Centre=AtPort?P2(-60,60):Outlying?(Foot+P2(5.25f,4.30f))*.5f:P2(-.84f,0);
        const float Span=AtPort?FMath::Max(109.f,FMath::Max(FMath::Abs(Foot.Y-Centre.Y),FMath::Abs(Foot.X-Centre.X))+6):
            Outlying?FMath::Max(17.f,FMath::Max(FMath::Abs(Foot.Y-Centre.Y),FMath::Abs(Foot.X-Centre.X))+14):12.55f;
        const float Scale=FMath::Min((H-64.f)/(2.f*Span),(W-540.f)/(2.f*Span));
        if(Scale<.01f)return Layer;
        const P2 Focus(W*.49f,H*.5f);
        auto Place=[&](P2 v){return Focus+P2(v.Y-Centre.Y,Centre.X-v.X)*Scale;};
        auto At=[&](float X,float Y){return Place(P2(X,Y));};
        auto Room=[&](float X0,float Y0,float X1,float Y1,Ink C,int l=0){
            Box(At(X1,Y0),P2(Y1-Y0,X1-X0)*Scale,C,l);
        };
        auto Path=[&](std::initializer_list<P2> V,Ink C,float B=2,int Z=2){
            TArray<P2> Marks;Marks.Reserve(int(V.size()));
            for(auto const& E:V)Marks.Add(Place(E));
            Trace(Marks,C,B,Z);
        };
        auto Name=[&](P2 Point,bool Right,const FString& What,bool Active=false,float Offset=0.f){
            const P2 P=Place(Point);
            const float Shoulder=Right?W*.773f:W*.204f;
            const P2 End(Shoulder,P.Y+Offset);
            const Ink C=Active?Sea:Steel;
            Trace({P,P+P2(Right?27.f:-27.f,Offset),End},Active?Sea:Joint,1.35f,3);
            Box(P-P2(3),P2(6),C,4);
            TextAt(End+P2(Right?18.f:-169.f,-19),What,21,Active?Sea:Bone);
        };
        // A single scale bar on both maps. Use actual floor distance, not
        // distance to the deckhand or length along a guessed route.
        const float Rule=Ashore?(Outlying?FMath::Max(5.f,5.f*FMath::RoundToInt(21.f/Scale)):25.f):3.f;
        auto Tick=P2(30,H-38);
        Trace({Tick+P2(0,-6),Tick,Tick+P2(Rule*Scale,0),Tick+P2(Rule*Scale,-6)},Steel,2,2);
        TextAt(Tick+P2(0,-43),FString::Printf(TEXT("%d m"),FMath::RoundToInt(Rule)),17,Steel);
        const auto TargetId=WFView::ObjectiveStation(Game);
        P2 Marker(7.24f,0);
        if(TargetId!=TEXT("bridge")){
            if(const auto* Target=FWayfarerGameplay::Stations().Find(TargetId))Marker=P2(Target->Z,Target->X);
        }
        if(Ashore){
            Marker=P2(5.28f,4.30f);
            if(AtPort){
                // Measured centreline of the playable public route in haven_walk.
                Room(-45,-34,36,34,Deck);
                Path({{36,-34},{-45,-34},{-45,34},{36,34}},Joint);
                Room(-89.88f,-14.45f,-45,-8.35f,Shelf);
                Room(-111.1f,-14.45f,-89.88f,-8.35f,Deck);
                Room(-131.4f,-16.f,-109,7.f,Deck);
                Room(-124.3f,7,-117.58f,117.1f,Deck);
                Path({{-120.94f,117.06f},{-87.34f,150.66f}},Deck,Scale*7.6f,0);
                Path({{-94.44f,143.56f},{-77.4f,160.6f}},Shelf,Scale*8.7f,0);
                Path({{-109.5f,164.7f},{-73.22f,128.42f}},Deck,Scale*10.f,0);
                Path({{-106.3f,167.9f},{-70.02f,131.62f}},Steel,2.f,1);
                for(float X:{-49.6f,-56.1f})Path({{X,-15},{X,-7.8f}},Bone,2.f);
                for(float X=-64.f;X> -89.8f;X-=3.36f)Path({{X,-14.3f},{X,-8.5f}},Joint,1.7f);
                for(float Begin:{33.70f,79.98f})for(int j=0;j<6;++j){
                    const float Y=Begin+j*3.36f;Path({{-124.1f,Y},{-117.8f,Y}},Joint,1.5f);
                }
                // Only the opened route. No implied shortcut through the freight track.
                Path({Marker,{5.46f,8.85f},{-18.9f,8.82f},{-21.7f,-11.4f},{-120.94f,-11.4f},
                     {-120.94f,117.06f},{-80.1f,157.9f}},Sea,2.8f);
                Name({4,-30},false,TEXT("主泊位"));
                Name({-52.8f,-15},false,TEXT("气闸"));
                Name({-120,-16},false,TEXT("换班厅"));
                Name({-88.5f,149},true,TEXT("观景廊"),false,-56);
            }
            Room(-11.7f,-5.84f,-1.7f,5.84f,Shelf,1);
            Room(-1.7f,-3.45f,9.9f,3.45f,Shelf,1);
            Name(Marker,true,TEXT("红隼舷梯"),true,AtPort?19.f:0.f);
        }else{
            // Top silhouette sampled from shipwright.surfaces(), cm to m.
            // Engine bells extend past the cladding. Keep the boarding stair
            // separate from the pressure hull and omit it in flight.
            for(float Side:{-1.f,1.f}){
                auto Q=[&](float X,float R){return P2(X,Side*R);};
                Path({{10.74f,0},Q(10.72f,1.62f),Q(10.22f,2.24f),Q(9.62f,2.75f),Q(8.43f,3.14f),
                      Q(6.63f,3.41f),Q(4.8f,3.72f),Q(2.44f,3.86f),Q(-1.47f,3.83f),Q(-3.62f,4.78f),
                      Q(-5.4f,5.49f),Q(-7.21f,6.06f),Q(-8.41f,6.64f),Q(-9.11f,6.68f),Q(-11.31f,6.22f),
                      Q(-11.86f,5.59f),Q(-11.86f,3.29f),Q(-11.39f,2.97f),Q(-11.39f,0)},Joint,2);
                Path({Q(-1.65f,3.44f),Q(-7.69f,3.44f),Q(-8.52f,4.1f),Q(-10.89f,4.1f)},Shelf);
                Path({Q(-4.42f,3.64f),Q(-7.22f,5.11f),Q(-10.95f,5.11f)},Shelf);
                Path({Q(-11.84f,3.53f),Q(-12.4f,3.53f),Q(-12.4f,5.82f),Q(-11.84f,5.82f)},Steel);
                Path({Q(4.32f,2.35f),Q(7.74f,2.35f),Q(9.3f,1.66f),Q(9.3f,0)},Steel);
            }
            Room(4.33f,-2.23f,8.53f,2.23f,Deck);
            Room(-1.94f,-3.18f,4.27f,3.18f,Deck);
            Room(-7.24f,-3.18f,-2.05f,3.18f,Deck);
            Room(-9.75f,-3.18f,-7.35f,3.18f,Deck);
            Room(-7.92f,-.83f,6.42f,.83f,Dye(TEXT("2b4a59")),1);
            for(float X:{4.30f,-2.f,-7.30f}){
                const float R=X>0?2.37f:3.21f;
                Path({{X,-R},{X,-.91f}},Steel,2.8f);
                Path({{X,.91f},{X,R}},Steel,2.8f);
            }
            Path({{4.28f,-2.34f},{4.28f,-3.23f},{-9.82f,-3.23f},{-9.82f,3.23f},{-.91f,3.23f}},Joint);
            Path({{.91f,3.23f},{4.28f,3.23f},{4.28f,2.34f}},Joint);
            Room(6.9f,-.4f,7.62f,.4f,Joint,1);
            Room(6.81f,-.4f,6.93f,.4f,Steel,1);
            Path({{5.33f,-1.96f},{7.5f,-1.96f},{8.53f,-1.41f},{8.53f,1.41f},{7.5f,1.96f},{5.33f,1.96f}},Shelf,Scale*.48f);
            Room(.93f,-3.03f,3.41f,-1.81f,Joint,1);
            Room(2.86f,-2.84f,3.25f,-1.98f,Steel,2);
            Room(-1.46f,-3.08f,.2f,-1.86f,Shelf,1);
            Room(1.66f,2.03f,3.01f,3.05f,Shelf,1);
            for(int j=0;j<5;++j){
                if(Game.Cargo.SlotCapacity(j)<=0)continue;
                if(!Game.Cargo.Homes.IsValidIndex(j))continue;
                const auto Slot=Game.Cargo.Homes[j];
                const float X=Slot.Z,Y=Slot.X;
                const float R=(j==2||j==4)?.39f:.79f;
                Room(X-.83f,Y-R,X+.83f,Y+R,Shelf,1);
                const int U=Game.Cargo.BayUnitsOnBoard(j);
                if(U)Room(X-.76f,Y-R+.04f,X-.76f+1.52f*FMath::Clamp(float(U)/Game.Cargo.SlotCapacity(j),0.f,1.f),Y+R-.04f,Steel,2);
            }
            Room(-9.52f,-3.08f,-7.84f,-2.09f,Shelf,1);
            Room(-9.52f,2.09f,-7.84f,3.08f,Shelf,1);
            if(Runtime->Ship&&Runtime->Ship->BoardingReady()){
                Room(-.91f,3.18f,.91f,5.24f,Shelf,1);
                for(int j=0;j<9;++j){
                    const float X=.98f+.51f*j;
                    Path({{X,3.82f},{X,4.87f}},Steel,1.75f);
                }
                Path({{5.25f,3.7f},{.9f,3.7f},{.9f,3.2f}},Joint);
                Path({{5.25f,5.f},{.9f,5.f},{.9f,5.26f},{-.9f,5.26f},{-.9f,3.2f}},Joint);
                Room(-.97f,5.6f,.97f,7.28f,Joint,1);
                Path({{-.97f,7.28f},{-.97f,5.6f},{.97f,5.6f},{.97f,7.28f}},Steel);
                Name({3.05f,5.0f},true,TEXT("舷梯"),OnApron,-8);
                Name({0,7.28f},true,TEXT("货梯"),false,18);
            }else Path({{-.91f,3.23f},{.91f,3.23f}},Joint);
            Name({6.96f,-2.35f},false,TEXT("驾驶舱"),Marker.X>=4.30f);
            Name({2.01f,-3.23f},false,TEXT("生活舱"),Marker.X<4.30f&&Marker.X>=-2.f);
            Name({-4.01f,-3.23f},false,TEXT("货舱"),Marker.X< -2.f&&Marker.X>=-7.30f);
            Name({-8.71f,-3.23f},false,TEXT("维修区"),Marker.X< -7.30f);

        }
        const P2 Direction(FMath::Sin(Heading),-FMath::Cos(Heading));
        const P2 Side(-Direction.Y,Direction.X);
        const P2 Here=Place(Foot),There=Place(Marker);
        Disc(There,13,Void,5);Disc(There,10,Sea,6);
        Trace({Here+Direction*16,Here-Direction*10-Side*10,Here-Direction*5,
               Here-Direction*10+Side*10,Here+Direction*16},Void,8,7);
        Trace({Here+Direction*16,Here-Direction*10-Side*10,Here-Direction*5,
               Here-Direction*10+Side*10,Here+Direction*16},Sun,4,8);
        return Layer+9;
