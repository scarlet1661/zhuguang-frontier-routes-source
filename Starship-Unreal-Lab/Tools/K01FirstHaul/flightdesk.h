#pragma once
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Rendering/DrawElements.h"
#include "Widgets/SLeafWidget.h"

// Star port folio. Convert once at the Slate boundary.
namespace WFBenchColor
{
    inline FLinearColor SRGB(const TCHAR* Hex){return FLinearColor(FColor::FromHex(Hex));}
    inline const FLinearColor Text=SRGB(TEXT("f3f1e9")), Secondary=SRGB(TEXT("b3c9d0")), Muted=SRGB(TEXT("8ca5b1"));
    inline const FLinearColor Amber=SRGB(TEXT("f1c181")), OnAmber=SRGB(TEXT("211c17")), Good=SRGB(TEXT("80dfc4")), Loss=SRGB(TEXT("ff9880"));
    inline const FLinearColor Rule=SRGB(TEXT("314755")), Disabled=SRGB(TEXT("91a1a6"));
    enum class EControl { Action, Row, Tab, Glance };

    inline const FButtonStyle& Style(EControl Role,bool Selected,bool Primary,bool Blocked){
        auto Make=[](FLinearColor Fill,FLinearColor Hover,FLinearColor Stroke,float Border=1.f){
            auto FadeLine=[](FSlateRoundedBoxBrush Brush){
                Brush.OutlineSettings.bUseBrushTransparency=true;
                return Brush;
            };
            auto Box=[&](FLinearColor C){return FadeLine(FSlateRoundedBoxBrush(C,3.f,Stroke,Border));};
            FButtonStyle S;
            S.SetNormal(Box(Fill)).SetHovered(Box(Hover)).SetPressed(Box(Hover))
                .SetDisabled(FadeLine(FSlateRoundedBoxBrush(SRGB(TEXT("121f2b9e")),3.f,SRGB(TEXT("2c3a3f00")),0.f)));
            return S;
        };
        static const auto Action=Make(SRGB(TEXT("244151b2")),SRGB(TEXT("334f5c")),SRGB(TEXT("94aec83f")));
        static const auto Confirm=Make(Amber,SRGB(TEXT("ffdba6")),Amber);
        static const auto Off=Make(SRGB(TEXT("131c1f")),SRGB(TEXT("131c1f")),SRGB(TEXT("2c3a3f")));
        static const auto Row=Make(FLinearColor::Transparent,SRGB(TEXT("7abed324")),FLinearColor::Transparent,0);
        static const auto Chosen=Make(SRGB(TEXT("44687970")),SRGB(TEXT("466578b2")),FLinearColor::Transparent,0);
        static const auto Tab=Make(FLinearColor::Transparent,SRGB(TEXT("7abed324")),FLinearColor::Transparent,0);
        static const auto ActiveTab=Make(FLinearColor::Transparent,SRGB(TEXT("7abed324")),FLinearColor::Transparent,0);
        if(Role==EControl::Glance)return Tab;
        if(Blocked)return Off;
        if(Primary)return Confirm;
        if(Role==EControl::Tab)return Selected?ActiveTab:Tab;
        if(Selected)return Chosen;
        return Role==EControl::Row?Row:Action;
    }

    // Paint these elements in local coordinates. They never intercept clicks.
    // The same paper stock sits under the docket, standing HUD and service pages.
    enum class ELeaf { Nav, Manifest, Dispatch, Desk, Edge, Top, Veil, West, East, Sextant, Strip, Action, Aperture };
    class SPlate : public SLeafWidget {
        ELeaf Leaf=ELeaf::Manifest;
    public:
        SLATE_BEGIN_ARGS(SPlate):_Section(ELeaf::Manifest){}
            SLATE_ARGUMENT(ELeaf,Section)
        SLATE_END_ARGS()
        void Construct(const FArguments& Args){Leaf=Args._Section;SetCanTick(false);SetVisibility(EVisibility::HitTestInvisible);}
        FVector2D ComputeDesiredSize(float)const override{return FVector2D::ZeroVector;}
        int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Out,int32 Z,const FWidgetStyle& S,bool)const override{
            const FLinearColor Tint=S.GetColorAndOpacityTint();
            const FVector2f End=G.GetLocalSize();
            const float W=End.X,H=End.Y;
            if(W<=0||H<=0)return Z;
            auto coat=[&](FLinearColor C,float A){C.A*=A;return C*Tint;};
            auto stroke=[&](const TArray<FVector2f>& P,FLinearColor C,float A,float Thick=1.f){
                FSlateDrawElement::MakeLines(Out,Z+2,G.ToPaintGeometry(),P,ESlateDrawEffect::None,coat(C,A),true,Thick);
            };
            auto line=[&](float x,float y,float u,float v,FLinearColor C,float A,float Width=1.f){
                stroke({{x,y},{u,v}},C,A,Width);
            };
            auto arc=[&](FVector2f P,float R,float Begin,float Max,FLinearColor C,float Alpha,float Width){
                TArray<FVector2f> Points;
                for(int i=0;i<=64;i++){
                    float A=FMath::Lerp(Begin,Max,i/64.f);
                    Points.Add(P+FVector2f(FMath::Cos(A),FMath::Sin(A))*R);
                }
                stroke(Points,C,Alpha,Width);
            };
            auto wash=[&](std::initializer_list<TPair<float,FLinearColor>> Steps,bool Vertical=true){
                TArray<FSlateGradientStop> Stops;
                for(const auto& Step:Steps){
                    Stops.Emplace(FVector2D(End*Step.Key),Step.Value*Tint);
                }
                FSlateDrawElement::MakeGradient(Out,Z,G.ToPaintGeometry(),MoveTemp(Stops),Vertical?Orient_Horizontal:Orient_Vertical);
            };
            auto dark=[](float A){FLinearColor C=SRGB(TEXT("040d18"));C.A=A;return C;};
            if(Leaf==ELeaf::Desk){
                wash({{0,SRGB(TEXT("0c1c26ea"))},{1,SRGB(TEXT("030a12fb"))}});
            }else if(Leaf==ELeaf::Nav){
                wash({{0,SRGB(TEXT("0b1922fa"))},{1,SRGB(TEXT("06101afa"))}});
                line(W-1,0,W-1,H,Secondary,.15f);
            }else if(Leaf==ELeaf::Manifest){
                wash({{0,SRGB(TEXT("142733f9"))},{.71f,SRGB(TEXT("0d1c27fe"))},{1,SRGB(TEXT("0c1923fd"))}});
            }else if(Leaf==ELeaf::Dispatch){
                wash({{0,SRGB(TEXT("1c3441fd"))},{.50f,SRGB(TEXT("142936fd"))},{1,SRGB(TEXT("10202bfd"))}});
                line(0,0,0,H,Secondary,.18f);
            }else if(Leaf==ELeaf::Top){
                wash({{0,dark(.90f)},{.41f,dark(.77f)},{.79f,dark(.17f)},{1,dark(0)}});
            }else if(Leaf==ELeaf::Strip){
                wash({{0,SRGB(TEXT("081824ef"))},{.65f,SRGB(TEXT("10212df3"))},{1,SRGB(TEXT("122832eb"))}},false);
                line(.5f,H-1,W-.5f,H-1,Secondary,.42f);
            }else if(Leaf==ELeaf::Action){
                wash({{0,SRGB(TEXT("172b37fa"))},{.65f,SRGB(TEXT("0d1d29f5"))},{1,SRGB(TEXT("0b1824f2"))}},false);
                line(1,0,1,H,Amber,.97f,2.5f);
            }else if(Leaf==ELeaf::Aperture){
                wash({{0,dark(.82f)},{.32f,dark(.58f)},{.67f,dark(0)},{1,dark(0)}},false);
            }else if(Leaf==ELeaf::Veil){
                wash({{0,dark(.94f)},{.153f,dark(.66f)},{.346f,dark(.14f)},{.586f,dark(.09f)},{.80f,dark(.46f)},{1,dark(.955f)}});
            }else if(Leaf==ELeaf::Edge){
                wash({{0,dark(.862f)},{.072f,dark(.683f)},{.20f,dark(.14f)},{.335f,dark(0)},
                      {.665f,dark(0)},{.80f,dark(.14f)},{.928f,dark(.683f)},{1,dark(.862f)}},false);
            }else if(Leaf==ELeaf::West||Leaf==ELeaf::East){
                const bool East=Leaf==ELeaf::East;
                auto point=[&](float Turn){
                    float x=49.f+840.f*(1.f-FMath::Cos(Turn));
                    return FVector2f(East?W-x:x,H*.5f+840.f*FMath::Sin(Turn));
                };
                for(int i=-28;i<28;i++){
                    stroke({point(i*.012f),point((i+1)*.012f)},Text,.48f-.44f*FMath::Pow(FMath::Abs((i+.5f)/28.f),2.f),1.45f);
                }
                for(float t:{-.05f,.05f}){
                    FVector2f p=point(t);
                    line(p.X+(East?-10:10),p.Y,p.X+(East?3:-3),p.Y,Text,.75f,1.4f);
                }
            }else if(Leaf==ELeaf::Sextant){
                const float R=FMath::Min(W*.27f,H*.404f);
                const FVector2f Centre(W*.5f,H*.5f);
                const float x=Centre.X,y=Centre.Y;
                arc(Centre,R,3.23f,6.18f,Amber,.97f,2.05f);
                arc(Centre,R,.25f,2.87f,Text,.71f,1.3f);
                line(x-1.7f*R,y,x+1.7f*R,y,Text,.83f,1.45f);
                const FVector2f Sun=Centre+FVector2f(.6967f,-.7174f)*R;
                arc(Sun,R*.123f,0,6.29f,Amber,1.f,3.3f);
            }
            return Z+2;
        }
    };
}
