"""Match each surveyed landing site's edge to its celestial ground, in port coordinates."""
_BASIN = r'''// The atlas behind the landing sites is ray cast, so it has no depth at
// which to shade the exposed floor between the rim and the horizon.
// Continue each surveyed edge down to the same geocentric datum. The
// first strip borrows actual section 0 positions, shading frames and UVs.
// These vertices live in the port frame, never on the pilot or the camera.
static bool basin470(AWayfarerWorld& Owner,USceneComponent* Ground,bool Mine,UMaterialInterface* Land,const Batch& Survey){
    using Chart=Catchment;
    constexpr int Last=Chart::N-1;
    constexpr double EdgeM=Chart::Range;
    const auto* Body=WFPlanetSurface::Find(Mine?TEXT("mining_moon"):TEXT("agri_world"));
    if(!Body || Survey.Vertex.Num()!=Chart::N*Chart::N)return false;
    constexpr double Datum=WFPlanetSurface::TerrainDatumMetres;
    const double Radius=Body->RadiusMetres+Datum;
    Batch Shelf;
    Shelf.Vertex.Reserve(41000);Shelf.UV.Reserve(41000);Shelf.Normal.Reserve(41000);
    Shelf.Tangent.Reserve(41000);Shelf.Face.Reserve(246000);
    auto Sample=[](double V){
        // Sample only the hinterland outside the settlement. Hold the exact
        // edge UV and stay away from the central road and pad.
        double A=FMath::Abs(V);
        if(A>Chart::Range){
            const double D=A-Chart::Range;
            const double Wave=D+.123*D*FMath::Sin(.00043*D);
            A=Chart::Range-6480.*FMath::Abs(FMath::Sin(Wave/6480.));
        }
        int L=0,H=Chart::N-1;
        while(L+1<H){const int M=(L+H)/2;if(Chart::AX[M]<=A)L=M;else H=M;}
        const double T=(A-Chart::AX[L])/double(Chart::AX[H]-Chart::AX[L]);
        const double U=FMath::Lerp(Chart::UV[L],Chart::UV[H],T);
        return V<0.?1.-U:U;
    };
    // Anisotropic normal detail in metres. Undisturbed bedrock outcrops on
    // the same strike as the pit. Broader, lower relief on the wet plain.
    auto Point=[&](double X,double Y){
        const double Gap=FMath::Max(FMath::Abs(X),FMath::Abs(Y))-EdgeM;
        const double RR=X*X+Y*Y;
        const double Root=FMath::Sqrt(Radius*Radius-RR);
        const double Join=FMath::SmoothStep(0.,980.,Gap);
        // The last two survey samples sit at pad - 11.25 m, plus sagitta.
        // Meet them from below the datum, never raising the reference sphere.
        const double Z=FMath::Lerp(-11.25,Datum-1000.,Join)-RR/(Radius+Root);
        // Continue at the measured texels/metre. A uniform UV step here
        // sharpens the outcrop by ~48x in the first 50m, drawing a rim.
        // Break symmetry with short ridges in the lighting frame instead.
        const double Fade=FMath::SmoothStep(0.,190.,Gap);
        const double Detail=Fade*(1.-FMath::SmoothStep(400.,1550.,Gap));
        const double Ca=Mine?.856:.957,Sa=Mine?.517:-.289;
        const double U=Ca*X-Sa*Y,V=Sa*X+Ca*Y;
        const auto Grain=[](double A,double B){return double(FMath::PerlinNoise2D(V2(A,B)));};
        const double F=Grain(U*.00081,V*.00046);
        const double G=Grain(U*.00191+F,V*.00095);
        const double R=Grain(U*.0052+F,V*.0023+.4*G);
        const double Tilt=Grain(.0013*V,.00094*U);
        const double Split=Detail>0.?Grain(.0081*U+.51*R,.0044*V+.22*F):0.;
        const double S=Mine?.46:.22;
        const double Cross=S*(Fade*(F+.66*G+.56*R)+Detail*.84*Split);
        const double Along=S*(Fade*.61*Tilt+Detail*.56*Grain(.0053*V+.32*G,.0033*U));
        const V3 Normal=V3(X/Root+Ca*Cross+Sa*Along,Y/Root-Sa*Cross+Ca*Along,1.).GetSafeNormal();
        const double Bend=FMath::Min(530.,Gap*.48)*Fade;
        const double Ripple=FMath::Min(64.,Gap*.27)*Detail;
        Shelf.Vertex.Emplace(100.*X,100.*Y,100.*Z);
        Shelf.Normal.Add(Normal);
        Shelf.Tangent.Emplace(V3(Normal.Z,0.,-Normal.X).GetSafeNormal(),false);
        Shelf.UV.Emplace(Sample(X+Bend*G+Ripple*R),Sample(Y-Bend*F+Ripple*Split));
    };
    for(int Side=0;Side!=4;++Side){
        int Start=Shelf.Vertex.Num(),CountIn=Last;
        for(int I=0;I<=Last;++I){
            const int K=Side==0?I*Chart::N+Last:Side==1?Last*Chart::N+Last-I:
                        Side==2?(Last-I)*Chart::N:I;
            Shelf.Vertex.Add(Survey.Vertex[K]);Shelf.Normal.Add(Survey.Normal[K]);
            Shelf.Tangent.Add(Survey.Tangent[K]);Shelf.UV.Add(Survey.UV[K]);
        }
        // Stitch the nonuniform survey to progressively coarser arcs. A
        // monotone walk consumes every boundary segment, including corners.
        double Run=0.;
        for(int Strip=0;Run<74000.;++Strip){
            Run=FMath::Min(74000.,Run+FMath::Min(5100.,29.+Run*.18));
            const int CountOut=Run<730.?512:(Run<1900.?288:(Run<5800.?164:92));
            const int End=Shelf.Vertex.Num();
            const double Round=FMath::SmoothStep(1600.,43500.,Run);
            for(int I=0;I<=CountOut;++I){
                const double T=2.*I/CountOut-1.;
                const double A=(EdgeM+Run)*FMath::Lerp(1.,1./FMath::Sqrt(1.+T*T),Round);
                const double B=A*T;
                if(Side==0)Point(A,B);else if(Side==1)Point(-B,A);
                else if(Side==2)Point(-A,-B);else Point(B,-A);
            }
            int I=0,J=0;
            while(I<CountIn||J<CountOut){
                const double A=I==CountIn?2.:(Strip==0?Chart::AX[I+1]/EdgeM:(2.*(I+1)/CountIn-1.));
                const double B=J==CountOut?2.:2.*(J+1)/CountOut-1.;
                if(A<=B){Shelf.Face.Append({Start+I,Start+I+1,End+J});++I;}
                else {Shelf.Face.Append({Start+I,End+J+1,End+J});++J;}
            }
            Start=End;CountIn=CountOut;
        }
    }
    auto* Floor=NewObject<UProceduralMeshComponent>(&Owner);
    Owner.AddInstanceComponent(Floor);Floor->SetupAttachment(Ground);
    Floor->SetGenerateOverlapEvents(false);Floor->SetCanEverAffectNavigation(false);
    Floor->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Floor->SetCastShadow(false);
    if(!Mine)Floor->SetLightingChannels(true,false,true);
    Floor->CreateMeshSection(0,Shelf.Vertex,Shelf.Face,Shelf.Normal,Shelf.UV,TArray<FColor>(),Shelf.Tangent,false);
    Floor->SetMaterial(0,Land);Floor->RegisterComponent();
    return Floor->IsRegistered() && Floor->GetNumSections()==1 && Floor->GetMaterial(0)==Land
        && Floor->GetCollisionEnabled()==ECollisionEnabled::NoCollision;
}
'''


def install(change, edition=472):
    include = '#include "WayfarerWorld.h"'
    mount = "bool orchard(AWayfarerWorld& Owner,USceneComponent* Ground,UStaticMeshComponent* Pad,bool bMine){"
    render = "    Metal Terrain;Catchment::landscape(Terrain,bMine);const auto& SI=Terrain.Sections[0];"
    basin = _BASIN
    if edition < 472:
        basin = _coarse(basin)
        if edition == 470:
            basin = basin.replace("Hold the exact\n        // edge UV and stay away from the central road and pad.",
                                  "Fold in ground\n        // metres before looking up the original non-linear texel spacing.")
    change("HangarSigns.cpp",
           (include, include + '\n#include "WayfarerPlanetSurface.h"'),
           (mount, basin + mount),
           (render, render + '\n    if(!basin470(Owner,Ground,bMine,Land,SI))return false;'))
    if edition == 471:
        _legacy_uv(change)


# Preserve the two comparison hashes without selecting their UVs on new builds.
def _coarse(basin):
    a = basin.index("        // Continue at the measured")
    b = basin.index("    };\n    for(int Side=", a)
    basin = basin[:a] + r'''        const double Fade=FMath::SmoothStep(0.,320.,Gap);
        const double U=Mine?.851*X-.516*Y:X+.302*Y;
        const double V=Mine?.516*X+.851*Y:Y-.302*X;
        const auto Grain=[&](double A,double B){return double(FMath::PerlinNoise2D(V2(A,B)));};
        const double F=Grain(U*.00081,V*.00046);
        const double G=Grain(U*.00191+F,V*.00095);
        const double R=Grain(U*.0052+F,V*.0023);
        const double S=Fade*(Mine?.44:.21);
        const double Cross=S*(F+.65*G+.46*R);
        const double Along=S*(.47*Grain(.0013*V,.00094*U)+.21*Grain(.0031*V,.002*U));
        const V3 Normal=V3(X/Root+.851*Cross+.516*Along,Y/Root-.516*Cross+.851*Along,1.).GetSafeNormal();
        const double Bend=FMath::Min(530.,Gap*.47)*Fade;
        Shelf.Vertex.Emplace(100.*X,100.*Y,100.*Z);
        Shelf.Normal.Add(Normal);
        Shelf.Tangent.Emplace(V3(Normal.Z,0.,-Normal.X).GetSafeNormal(),false);
        Shelf.UV.Emplace(Sample(X+Bend*G),Sample(Y-Bend*F));
''' + basin[b:]
    return (basin.replace("Reserve(41000)", "Reserve(65000)")
                 .replace("Reserve(246000)", "Reserve(390000)")
                 .replace("5100.,29.+Run*.18", "3900.,48.+Run*.102")
                 .replace("Run<730.?512:(Run<1900.?288:(Run<5800.?164:92))",
                          "Run<1200.?432:(Run<4200.?272:208)"))


def _legacy_uv(change):
    # Rejected test 471 only. Do not apply this remap to a new surface.
    change("HangarSigns.cpp",
           ("Shelf.Vertex.Reserve(65000);Shelf.UV.Reserve(65000);Shelf.Normal.Reserve(65000);",
            "Shelf.Vertex.Reserve(38000);Shelf.UV.Reserve(38000);Shelf.Normal.Reserve(38000);"),
           ("Shelf.Tangent.Reserve(65000);Shelf.Face.Reserve(390000);",
            "Shelf.Tangent.Reserve(38000);Shelf.Face.Reserve(228000);"),
           ("""            const double Wave=D+.123*D*FMath::Sin(.00043*D);
            A=Chart::Range-6480.*FMath::Abs(FMath::Sin(Wave/6480.));""",
            """            // Keep the farm and quarry imagery out of the outer band.
            const double Phase=0.00156*D+.24*FMath::Sin(.00217*D);
            const double Outcrop=.187*FMath::Abs(FMath::Sin(Phase));
            return V<0.?Outcrop:1.-Outcrop;"""),
           ("Run=FMath::Min(74000.,Run+FMath::Min(3900.,48.+Run*.102));",
            "Run=FMath::Min(74000.,Run+FMath::Min(5100.,48.+Run*.146));"),
           ("const int CountOut=Run<1200.?432:(Run<4200.?272:208);",
            "const int CountOut=Run<1120.?372:(Run<4200.?192:108);"),
           ("const double Bend=FMath::Min(530.,Gap*.47)*Fade;",
            "const double Bend=FMath::Min(341.,Gap*.63)*Fade;"),
           ("Shelf.UV.Emplace(Sample(X+Bend*G),Sample(Y-Bend*F));",
            """const double Faster=FMath::Min(86.,Gap*.25)*Fade;
        Shelf.UV.Emplace(Sample(X+Bend*G+Faster*R),Sample(Y-Bend*F+Faster*G));"""))
