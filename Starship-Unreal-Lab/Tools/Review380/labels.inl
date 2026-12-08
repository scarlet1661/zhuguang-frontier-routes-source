// MAIN380 test-only adapter, injected into the isolated CargoPresentation.cpp.
#include "WayfarerCargoLabels.h"
#include "WayfarerCargoMounts.h"
#include "Components/WidgetComponent.h"
#include "Engine/Font.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
namespace WFLabels380 {
struct FCell{const TCHAR* Key;float U0,V0,U1,V1;};
static const FCell Cells[]={ /* GENERATED_UV_ROWS */ };
void Add(const FWayfarerCase& Case,USceneComponent* Parent)
{
    const auto Label=WFCargoLabels::Describe(Case);const FString Good=Label.Good.IsEmpty()?TEXT("neutral"):Label.Good;
    auto* Owner=Parent->GetOwner();auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Cargo380/MI_CargoLabel_Graphic.MI_CargoLabel_Graphic"));
    auto* Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
    if(!Mat||!Font)return;
    for(const auto& Mount:WFCargoMounts::ForCase(Case)){
        const FString Key=Mount.Layout+TEXT(".")+Good;const FCell* Cell=nullptr;
        for(const auto& Row:Cells)if(Key==Row.Key){Cell=&Row;break;}if(!Cell)continue;
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/Cargo380/SM_CargoLabel_")+Mount.Layout+TEXT(".SM_CargoLabel_")+Mount.Layout));if(!Mesh)continue;
        auto* C=NewObject<UStaticMeshComponent>(Owner);Owner->AddInstanceComponent(C);C->SetMobility(EComponentMobility::Movable);C->SetupAttachment(Parent);C->SetRelativeTransform(Mount.GraphicTransform());C->SetStaticMesh(Mesh);C->SetMaterial(0,Mat);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);C->SetGenerateOverlapEvents(false);C->SetCastShadow(false);C->SetCanEverAffectNavigation(false);
        C->ComponentTags={TEXT("Cargo380Graphic"),FName(Key),FName(Mount.Face)};C->RegisterComponent();
        C->SetCustomPrimitiveDataFloat(0,Cell->U0);C->SetCustomPrimitiveDataFloat(1,Cell->V0);C->SetCustomPrimitiveDataFloat(2,Cell->U1);C->SetCustomPrimitiveDataFloat(3,Cell->V1);
        // Only derived name and quantity, once per face; redraw only on case reconstruction.
        const FVector2D Size=Mount.TextMax-Mount.TextMin,Center=(Mount.TextMax+Mount.TextMin)*.5;
        auto* W=NewObject<UWidgetComponent>(Owner);Owner->AddInstanceComponent(W);W->SetMobility(EComponentMobility::Movable);W->SetupAttachment(Parent);W->SetWidgetSpace(EWidgetSpace::World);
        W->SetManuallyRedraw(true);W->SetBlendMode(EWidgetBlendMode::Masked);W->SetTwoSided(false);W->SetPivot(FVector2D(.5,.5));W->SetDrawSize(FVector2D(FMath::RoundToInt(Size.X*16),FMath::RoundToInt(Size.Y*16)));
        W->SetBackgroundColor(FLinearColor::Transparent);W->SetCollisionEnabled(ECollisionEnabled::NoCollision);W->SetGenerateOverlapEvents(false);W->SetCastShadow(false);W->SetCanEverAffectNavigation(false);W->SetWindowFocusable(false);
        W->SetRelativeLocation(Mount.Point(Center.X,Center.Y,true));W->SetRelativeRotation(FRotator(0,Mount.Yaw,0));W->SetRelativeScale3D(FVector(1./16));W->ComponentTags={TEXT("Cargo380Text"),FName(Key)};W->RegisterComponent();
        const bool Side=Mount.Layout==TEXT("P2");FSlateFontInfo Title(Font,Side?42:50),Count(Font,Side?32:38);Title.TypefaceFontName=Count.TypefaceFontName=TEXT("Medium");
        if(FSlateApplication::IsInitialized())W->SetSlateWidget(SNew(SVerticalBox)
            +SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Title).Text(FText::FromString(Label.Name)).ColorAndOpacity(FLinearColor(.76,.85,.82,1)).Justification(Side?ETextJustify::Left:ETextJustify::Center)]
            +SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Count).Text(FText::FromString(FString::Printf(TEXT("%d U"),Label.Units))).ColorAndOpacity(FLinearColor(.76,.85,.82,1)).Justification(Side?ETextJustify::Left:ETextJustify::Center)]);
        W->RequestRedraw();
    }
}
}
