"""Only the isolated 1035 client binds the four shielded lights to the stock hinge motors."""
def stage(source):
    def change(name,old,new):
        p=source/name
        data=p.read_text(encoding='utf8')
        assert data.count(old)==1,old
        p.write_text(data.replace(old,new),encoding='utf8')
    change('WayfarerCabinPresentation.h','    bool GalleyHold=false;',"""    bool GalleyHold=false;
    TWeakObjectPtr<class URectLightComponent> CaseLights[6];
    TWeakObjectPtr<class UMaterialInstanceDynamic> CaseLens[2];
    float CaseRated[6]={};
    float CaseLevel(int Index) const;
    void RefreshCaseLight(int Index);""")
    change('WayfarerBunkPresentation.cpp','#include "Components/StaticMeshComponent.h"',"""#include "Components/StaticMeshComponent.h"
#include "Components/RectLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
float AWayfarerCabinPresentation::CaseLevel(int Index) const
{
    if(Index==6 || Index==7){
        if(auto* M=CaseLens[Index-6].Get())return M->K2_GetVectorParameterValue(TEXT("SurfaceEmission")).R;
        return -1.f;
    }
    const auto* L=CaseLights[Index].Get();
    return L ? (L->IsVisible() ? L->Intensity : 0.f) : -1.f;
}
void AWayfarerCabinPresentation::RefreshCaseLight(int Index)
{
    if(auto* L=CaseLights[Index].Get()){
        const float U=FMath::Clamp((GalleyDoors[Index].Angle-3.f)/61.f,0.f,1.f);
        const float LightCd=CaseRated[Index]*U*U*(3.f-2.f*U);
        if(Index==4 || Index==5){
            if(auto* Lens=CaseLens[Index-4].Get())
                Lens->SetVectorParameterValue(TEXT("SurfaceEmission"),FLinearColor(1.22f,1.10f,.91f,1.f)*(U*U*(3.f-2.f*U)));
        }
        L->SetIntensity(LightCd);
        if(L->IsVisible()!=(LightCd>0.f))L->SetVisibility(LightCd>0.f);
    }
}
""")
    change('WayfarerBunkPresentation.cpp','                H->SetRelativeRotation(Turn);','                H->SetRelativeRotation(Turn);\n                RefreshCaseLight(I);')
    change('WayfarerKestrelHelm.cpp','            Lamp->SetCastShadows(false);\n            Lamp->RegisterComponent();',"""            const int32 DoorIndex=D->HasField(TEXT("caseDoor"))?int32(N(D,"caseDoor")):0;
            const bool IsLocal=DoorIndex==1 || (DoorIndex>=3 && DoorIndex<=5);
            Lamp->SetCastShadows(IsLocal);
            if(IsLocal){
                Lamp->SpecularScale=.45f;
                Lamp->SetSourceHeight(2.f);
                CaseLights[DoorIndex]=Lamp;
                CaseRated[DoorIndex]=N(D,"cd");
                Lamp->SetVisibility(false);
            }
            Lamp->RegisterComponent();
            if(IsLocal)RefreshCaseLight(DoorIndex);""")
    change('HelmInstallAudit.inl','auto SampleObj=Make({{"ovenDeg"', 'auto SampleObj=Make({{"opalLeft",R.Cabin->CaseLevel(6)},{"opalRight",R.Cabin->CaseLevel(7)},{"ovenLamp",R.Cabin->CaseLevel(1)},{"sinkLamp",R.Cabin->CaseLevel(3)},{"leftLamp",R.Cabin->CaseLevel(4)},{"rightLamp",R.Cabin->CaseLevel(5)},{"ovenDeg"')

    change('WayfarerKestrelHelm.cpp','                C->SetStaticMesh(Mesh);\n                C->SetCastShadow(CastShadow);',"""                C->SetStaticMesh(Mesh);
                for(int32 Slot=0;Slot<C->GetNumMaterials();++Slot){
                    auto* Mat=C->GetMaterial(Slot);
                    if(!Mat)continue;
                    const FName MatName=Mat->GetFName();
                    const int32 Side=MatName==TEXT("MI_OpalPort1035")?0:(MatName==TEXT("MI_OpalStar1035")?1:-1);
                    if(Side>=0){
                        CaseLens[Side]=C->CreateDynamicMaterialInstance(Slot);
                        RefreshCaseLight(Side+4);
                    }
                }
                C->SetCastShadow(CastShadow);""")
