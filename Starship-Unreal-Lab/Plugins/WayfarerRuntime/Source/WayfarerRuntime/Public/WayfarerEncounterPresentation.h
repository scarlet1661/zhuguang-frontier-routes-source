#pragma once
#include "WayfarerEncounterUI.h"

// MAIN252: presentation planning only. No actors, drawing, commands, FX spawning
// or persistence. Projection and opaque rectangles must use the same viewport units.
namespace WFEncounterPresentation {
enum class EVisibility : uint8 { Unknown, Clear, OwnHull };
enum class EMarker : uint8 { Hidden, Frame, Arrow };
struct FRect {
    double Left=0, Top=0, Right=0, Bottom=0;
};
struct FStroke { FVector2D A=FVector2D::ZeroVector, B=FVector2D::ZeroVector; };
struct FLayoutInput {
    FVector2D Viewport=FVector2D(1920,1080);
    TArray<FRect> Opaque;
    EVisibility Visibility=EVisibility::Unknown;
};
struct FTargetPlan {
    EMarker Mode=EMarker::Hidden;
    FString Reason;
    FVector2D Centre=FVector2D::ZeroVector, ArrowDirection=FVector2D::ZeroVector;
    FRect RawRect, Label;
    TArray<FStroke> Strokes;
    bool HasLabel=false;
};
struct FTracerCandidate {
    bool Valid=false;
    // Candidates never activate effects. Only the committed event consumer may do so.
    bool Enabled=false;
    double LengthCm=400, WidthCm=10, Intensity=1, AlternateIntensity=1;
    double TargetPixels=0, ProjectedPixels=0;
};
WAYFARERRUNTIME_API FTargetPlan Target(const WFEncounterUI::FSnapshot& View,const FLayoutInput& Layout);
WAYFARERRUNTIME_API bool UseCompactNavigation(const WFEncounterUI::FSnapshot& View,
    bool PilotView,bool PlayerOpenedPage);
WAYFARERRUNTIME_API FTracerCandidate TracerCandidate(double PositiveCameraDepthCm,
    double HorizontalFovDegrees,const FVector2D& PhysicalViewportPixels);
WAYFARERRUNTIME_API WFData::Map Audit();
}
