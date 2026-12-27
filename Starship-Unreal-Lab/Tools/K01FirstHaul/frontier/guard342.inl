// Ship-local metres, as in At(): x points out to the quay, y is height,
// z runs along the aisle. The drawing in import-manifest is z,x,y in cm.
namespace WFGuard342 {
struct Drive {
    float Lift,Gate;
    explicit Drive(float T) {
        Lift=FMath::Lerp(-1.635f,0.f,Clamp((T-4.9f)/1.2f));
        if(T>8)Lift=FMath::Lerp(0.f,-1.635f,Clamp((T-8)/.5f));
        Gate=1.3f*FMath::Min(Clamp((T-6.1f)/.55f),Clamp((7.95f-T)/.55f));
    }
};
// A capsule against a swept horizontal footprint. Keep a 4 cm clearance
// beyond the 32 cm player radius, including around the rounded corners.
struct Person {
    const FVector3f& P;
    bool Over(float X0,float X1,float Z0,float Z1,float Low,float High) const {
        if(P.Y>High+.04f || P.Y+1.84f<Low)return false;
        const float DX=P.X-FMath::Clamp(P.X,X0,X1);
        const float DZ=P.Z-FMath::Clamp(P.Z,Z0,Z1);
        return DX*DX+DZ*DZ<=.36f*.36f;
    }
    bool Lift(float From,float To) const {
        if(From==To)return false;
        // Moving deck and rails (contacts 63..74), and the side lugs (75..78).
        // Reserve the whole vertical well while moving, including pinch space
        // under the deck. Do not reserve the quayside with the bridge stowed.
        if(Over(5.62f,7.26f,-.95f,.95f,-1.71f,1.31f))return true;
        for(float Side:{-1.f,1.f})
            if(Over(6.43f,6.63f,Side*1.05f-.30f,Side*1.05f+.30f,-1.71f,.16f))return true;
        return FMath::Min(From,To)<-1.335f && Over(7.26f,7.83f,-.70f,.70f,-1.74f,-.90f);
    }
    bool Gate(float From,float To) const {
        // Cross-bars and side shoes from 79..82, widened by GateWidthFactor.
        return From!=To && Over(5.52f,5.60f,-1.07f,1.07f,
                               FMath::Min(From,To),FMath::Max(From,To)+1.04f);
    }
    bool Span(const FVector3f& A,const FVector3f& B,float HalfX,float HalfZ,float Top) const {
        return Over(FMath::Min(A.X,B.X)-HalfX,FMath::Max(A.X,B.X)+HalfX,
                    FMath::Min(A.Z,B.Z)-HalfZ,FMath::Max(A.Z,B.Z)+HalfZ,
                    FMath::Min(A.Y,B.Y)-.12f,FMath::Max(A.Y,B.Y)+Top);
    }
    bool Cart(const FVector3f& A,const FVector3f& B) const {
        const bool Quay=FMath::Max(A.X,B.X)>15.f;
        return Span(A,B,Quay?.98f:.78f,Quay?.98f:.80f,1.08f);
    }
    bool Load(const FVector3f& A,const FVector3f& B) const {
        // Rated oversize tray (164 by 190 cm). Allow for yaw on the exchange pad.
        const bool Swing=FMath::Max(A.X,B.X)>15.f;
        return Span(A,B,Swing?1.26f:.82f,Swing?1.26f:.95f,1.40f);
    }
    bool Arm(const FVector3f& A,const FVector3f& Tip) const {
        return Span(A,Tip,.76f,.74f,.23f);
    }
};
// Same reach as the physical stage in CargoPresentation::RoverPose.
// The travelling crosshead is no longer at the shelf once the arm is home.
static FVector3f Tip(const FVector3f& Base,const FVector3f& Target,float Grip) {
    FVector3f V=Target-Base;
    const float Reach=Clamp((Grip-.25f)/.75f);
    V.X*=Reach;V.Z*=Reach;
    V.Y=FMath::Lerp(.02f,V.Y,Clamp(Grip/.25f));
    return Base+V;
}
}