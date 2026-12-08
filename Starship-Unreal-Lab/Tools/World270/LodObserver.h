#pragma once
#include "SceneViewExtension.h"
#include "SceneInterface.h"
#include "PrimitiveSceneInfo.h"
#include "PrimitiveSceneProxy.h"
#include "StaticMeshResources.h"

// Only the audit's one antenna in the main player view. Resolve the primitive
// by ID every frame because changing forced LOD can recreate its proxy.
class FStationLodObserver final : public FSceneViewExtensionBase
{
public:
    FStationLodObserver(const FAutoRegister& Register, FPrimitiveComponentId InId)
        : FSceneViewExtensionBase(Register), Id(InId) {}

    void PreRenderView_RenderThread(FRDGBuilder&, FSceneView& View) override
    {
        if(View.bIsSceneCapture || !View.Family || !View.Family->Scene)return;
        const auto Info=View.Family->Scene->GetPrimitiveSceneInfo(Id);
        if(Info && Info->Proxy){
            Selected.Store(Info->Proxy->GetLOD(&View));
            ++Samples;
        }
    }
    TAtomic<int32> Selected{INDEX_NONE};
    TAtomic<int32> Samples{0};
private:
    FPrimitiveComponentId Id;
};
