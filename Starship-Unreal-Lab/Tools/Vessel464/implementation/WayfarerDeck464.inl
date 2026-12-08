// C03 guide uses accepted vessel-local geometry and current mounted service anchors.
int32 PaintDeck464(AWayfarerGameRuntime& R,UFont* Font,const FGeometry& G,FSlateWindowElementList& Out,int32 Layer)
{
    const auto D=R.VesselBinding->DeckPlan();if(!D)return Layer;
    const auto B0=A(D,"bounds");const double X0=B0[0]->AsNumber(),Y0=B0[1]->AsNumber(),X1=B0[2]->AsNumber(),Y1=B0[3]->AsNumber();
    const FVector2f Size=G.GetLocalSize();const float Scale=FMath::Max(.01,FMath::Min((Size.X-300)/(Y1-Y0),(Size.Y-50)/(X1-X0)));
    const FVector2f Start((Size.X-(Y1-Y0)*Scale)*.5,30);
    auto Point=[&](double X,double Y){return Start+FVector2f((Y-Y0)*Scale,(X1-X)*Scale);};
    auto Box=[&](FVector2f P,FVector2f Extent,FLinearColor C){FSlateDrawElement::MakeBox(Out,Layer,G.ToPaintGeometry(Extent,FSlateLayoutTransform(P)),FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,C);};
    auto Label=[&](FVector2f P,const FString& Text){FSlateDrawElement::MakeText(Out,Layer+1,G.ToPaintGeometry(FVector2f(150,24),FSlateLayoutTransform(P)),FText::FromString(Text),FSlateFontInfo(Font,16),ESlateDrawEffect::None,FLinearColor(.78,.86,.85));};
    const FVector2f Extent((Y1-Y0)*Scale,(X1-X0)*Scale);
    Box(Start,Extent,FLinearColor(.07,.1,.115));Label(Start+FVector2f(0,-26),TEXT("雪鸮 · 船首 ▲"));
    int Bay=0;for(auto V0:A(D,"regions")){auto V1=V0->AsObject();auto Lo=A(V1,"min"),Hi=A(V1,"max");
        auto P=Point(Hi[0]->AsNumber(),Lo[1]->AsNumber());
        Box(P,FVector2f((Hi[1]->AsNumber()-Lo[1]->AsNumber())*Scale,(Hi[0]->AsNumber()-Lo[0]->AsNumber())*Scale),FLinearColor(.12,.25,.28));Label(P+FVector2f(5,2),FString::FromInt(++Bay));}
    Label(FVector2f(Start.X-126,Point(-600,0).Y-11),TEXT("货位 1–4"));
    auto& Game=*R.Game;const auto Target=WFView::ObjectiveStation(Game);
    for(auto V0:A(D,"markers")){auto V1=V0->AsObject();const auto L=A(V1,"position");auto P=Point(L[0]->AsNumber(),L[1]->AsNumber());
        if(S(V1,"id")==Target)Label(P-FVector2f(8,14),TEXT("◆"));
        else Box(P-FVector2f(4),FVector2f(8),FLinearColor(.4,.7,.72));
        const float X=L[1]->AsNumber()<0?Start.X-126:Start.X+Extent.X+14;Label(FVector2f(X,P.Y-11),S(V1,"label"));}
    const auto F=Game.Feet;auto Local=R.VesselBinding->LocalPoint(FVector(F.Z,F.X,F.Y)*100);
    auto Player=Point(Local.X,Local.Y);Player.X=FMath::Clamp(Player.X,Start.X+6,Start.X+Extent.X-6);Player.Y=FMath::Clamp(Player.Y,Start.Y+6,Start.Y+Extent.Y-6);
    Box(Player-FVector2f(6),FVector2f(12),FLinearColor::Black);Box(Player-FVector2f(4),FVector2f(8),FLinearColor(.88,.64,.3));
    return Layer+2;
}
