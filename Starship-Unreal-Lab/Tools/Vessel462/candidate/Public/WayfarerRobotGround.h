#pragma once
#include "CoreMinimal.h"
class UWorld;
namespace WFRobotGround
{
    struct FTriangle {FVector A,B,C;FBox Bounds;};
    struct FSolution {FTransform Visual;double GapCm=0,SlopeDegrees=0;};
    // Candidate robot-only surface queries. No level collision or asset mutation.
    class FSurface
    {
    public:
        bool Build(UWorld& World,FString* Reason=nullptr,const FBox& Area=FBox(FVector(-1000,-240,-5),FVector(700,240,25)));
        bool Solve(const FVector& XY,double Yaw,FSolution& Result,const double* Steering=nullptr) const;
        bool Flat(const FVector& XY,double Radius=34) const;
        void ShiftHeight(double DeltaCm);
        int Num() const {return Triangles.Num();}
    private:
        FBox SurfaceArea;
        TArray<FTriangle> Triangles;
        TMap<FIntPoint,TArray<int>> Cells;
        bool Height(double X,double Y,double& Z) const;
    };
}
