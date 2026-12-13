// Keep the near wheel and the far terminator on different planes.
            // No cut to a movie; the live state is rendering below the plotting table.
            const float Near=1.f-Window(T,.018f,.538f);
            if(Near>.002f){
                const float Coast=1.f-FMath::Exp(-Move*.265f);
                const float Width=(716.f+38.f*Coast)*(1.f+.429f*Ease(T));
                const FVector2f Span(Width,.6555f*Width);
                const FVector2f Centre=Focus+FVector2f(22.f-35.f*Coast,8.f+12.f*Coast)
                    +FVector2f(-86.f,52.f)*Ease(T);
                const FVector2f Corner=Centre-Span*.5f;
                FSlateDrawElement::MakeBox(L,Z+5,G.ToPaintGeometry(at(Span),FSlateLayoutTransform(at(Corner))),
                    &Wheel,ESlateDrawEffect::None,FLinearColor(1,1,1,Near));
            }
