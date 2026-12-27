    // The five doors of the rack keep their physical numbers. Supply a
    // signed change separately from what is actually latched on the ship.
    struct FAddress306 {
        int Slot=0,Capacity=0,Delta=0;
        bool Upper=false;
    };
    TArray<FAddress306> Addresses306;
    FSlateFontInfo AddressFont306;
    void TraceSlot(const FGeometry& g,FSlateWindowElementList& out,int z)const{
        if(!Subject.IsValid()||Closed||(Zone!=0&&Zone!=2)||!Plan.Eye||Addresses306.IsEmpty())return;
        const auto& hull=Subject->Model;
        const auto& seen=(!Live&&Pattern.IsValid())?Pattern->Model:hull;
        const FRotationMatrix axes(Plan.Eye->GetComponentRotation());
        const auto side=axes.GetUnitAxis(EAxis::Y),up=axes.GetUnitAxis(EAxis::Z),front=axes.GetUnitAxis(EAxis::X);
        using Dot=FVector2f;
        const Dot size(g.GetLocalSize());
        const auto* paper=FCoreStyle::Get().GetBrush(TEXT("WhiteBrush"));
        auto project=[&](FVector at){
            const auto v=at-Aim;
            const float factor=Snow?1.f:float(GlassDistance/(GlassDistance+FVector::DotProduct(v,front)));
            return size*.5f+Dot(FVector::DotProduct(v,side),-FVector::DotProduct(v,up))*(factor*size.X/Plan.Eye->OrthoWidth);
        };
        auto box=[&](int layer,Dot pos,Dot dims,FLinearColor shade){
            FSlateDrawElement::MakeBox(out,z+layer,g.ToPaintGeometry(dims,FSlateLayoutTransform(pos)),paper,ESlateDrawEffect::None,shade);
        };
        struct FGuide306{Dot Anchor,Direction;int Slot;bool Top;FLinearColor Ink;};
        TArray<FGuide306,TInlineAllocator<8>> guides;
        const FLinearColor shadow(.002f,.005f,.009f,.92f);
        for(const auto& address:Addresses306){
            const int j=address.Slot;
            if(!hull.Homes.IsValidIndex(j)||!seen.Visible.IsValidIndex(j))continue;
            const bool underway=Live&&hull.BayMoving(j);
            const int present=hull.BayUnitsOnBoard(j);
            const auto &pallet=seen.Visible[j];
            const FVector home=ShipCm(hull.Homes[j]);
            // Pin a label to the outer edge of the actual package or the
            // receiving deck while the package itself is outside the door.
            float height=13.f;
            if(seen.BayUnitsOnBoard(j)>0)for(const auto& pack:pallet.Cases)
                height=FMath::Max(height,(pack.Position.Y+pack.Size.Y)*100.f);
            const FVector edge=home+FVector(0,0,height);
            const FVector outboard(0.,home.Y<0.?-1.:1.,0.);
            const Dot p=project(edge+outboard*42.);
            if(p.X<3.f||p.Y<3.f||p.X>size.X-3.f||p.Y>size.Y-3.f)continue;
            const Dot direction=(project(edge+outboard*88.)-project(edge)).GetSafeNormal();
            const FLinearColor ink=address.Delta?FLinearColor(1.f,.325f,.102f):
                underway?FLinearColor(1.f,.69f,.2f):present?FLinearColor(.251f,.891f,.773f):
                FLinearColor(.65f,.75f,.82f,.88f);
            guides.Add(FGuide306{p,direction,j,address.Upper,ink});
        }
        // Separate projected levels even when looking straight down. The
        // line always ends on this slot. Labels cannot cover another anchor.
        TArray<Dot,TInlineAllocator<8>> labels;
        for(const auto& guide:guides){
            const auto p=guide.Anchor;
            auto n=guide.Direction;
            if(n.SizeSquared()<.2f)n=Dot(0,-1);
            const Dot along(-n.Y,n.X);
            const bool stacked=guides.ContainsByPredicate([&](const FGuide306& other){
                return guide.Slot!=other.Slot&&other.Top!=guide.Top&&(p-other.Anchor).SizeSquared()<83.f*83.f;
            });
            const float offset=stacked?(guide.Top?23.f:-23.f):0.f;
            Dot pin=p;
            float best=1.e10f;
            for(float depth:{Zone==2?41.f:32.f,56.f,-34.f}){
                for(float slide:{0.f,41.f,-41.f,82.f,-82.f}){
                    const Dot dest=p+n*depth+along*(slide+offset);
                    const Dot at(FMath::Clamp(dest.X,22.f,size.X-22.f),FMath::Clamp(dest.Y,16.f,size.Y-16.f));
                    float cost=FMath::Abs(slide)+(depth<0?115.f:depth*.56f)+(dest-at).Size()*2.f;
                    for(auto a:labels)if(FMath::Abs(a.X-at.X)<42.f&&FMath::Abs(a.Y-at.Y)<31.f)cost+=10000;
                    for(const auto& a:guides)if(FMath::Abs(a.Anchor.X-at.X)<23.f&&FMath::Abs(a.Anchor.Y-at.Y)<18.f)cost+=320;
                    if(cost<best){best=cost;pin=at;}
                }
            }
            labels.Add(pin);
            const TArray<Dot> line{p,pin};
            FSlateDrawElement::MakeLines(out,z,g.ToPaintGeometry(),line,ESlateDrawEffect::None,shadow,true,3.3f);
            FSlateDrawElement::MakeLines(out,z+1,g.ToPaintGeometry(),line,ESlateDrawEffect::None,guide.Ink,true,1.45f);
            box(1,p-Dot(3.6f,3.6f),Dot(7.2f,7.2f),shadow);
            box(2,p-Dot(2.3f,2.3f),Dot(4.6f,4.6f),guide.Ink);
            box(2,pin-Dot(18,13),Dot(36,26),shadow);
            box(3,pin-Dot(18,13),Dot(2.5f,26),guide.Ink);
            FSlateDrawElement::MakeText(out,z+4,g.ToPaintGeometry(Dot(35,26),FSlateLayoutTransform(pin-Dot(10.5f,13.f))),
                FText::FromString(FString::Printf(TEXT("%02d"),guide.Slot+1)),AddressFont306,ESlateDrawEffect::None,guide.Ink);
        }
    }
