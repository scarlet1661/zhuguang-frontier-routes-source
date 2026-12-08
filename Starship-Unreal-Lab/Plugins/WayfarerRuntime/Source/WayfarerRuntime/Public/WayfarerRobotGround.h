#pragma once
#include "CoreMinimal.h"
class UWorld;
namespace WFRobotGround
{
    struct FTriangle {FVector A;double AX=0,AY=0,BX=0,BY=0,D=0,AZ=0,BZ=0;FVector B,C;FBox Bounds;};
    struct FCellTri {double MaxZ=0,OX=0,OY=0,AX=0,AY=0,BX=0,BY=0,D=0,OZ=0,AZ=0,BZ=0;};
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
        int GridX0=0,GridY0=0,GridW=0,GridH=0;
        TArray<int> CellOffsets;
        TArray<FCellTri> CellTris;
        TArray<double> CellFlatZ;
        void RebuildGrid();
        bool Height(double X,double Y,double& Z) const;
    };
}
