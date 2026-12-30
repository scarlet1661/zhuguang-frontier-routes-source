"""K01 / Haven. Warm only the six compute permutations first drawn near the throat."""

WARM = '''#if PLATFORM_WINDOWS && UE_BUILD_SHIPPING && !WITH_EDITOR
#include "Hash/ShaderHash.h"
#include "Misc/App.h"
#include "PipelineStateCache.h"
#include "ShaderCodeLibrary.h"

// UE 5.9 PC D3D SM6. Compute shader IDs from the first-use burst while
// crossing Haven's inner approach. Not driver binaries or a user PSO cache.
// A different cook can change these keys. Only schedule exact library hits;
// the normal renderer remains responsible for every other permutation.
static void RequestHavenCompute461()
{
    if (GMaxRHIShaderPlatform != SP_PCD3D_SM6 ||
        !FApp::CanEverRender() || !FApp::ShouldUseThreadingForPerformance() ||
        !FShaderCodeLibrary::IsEnabled() || !PipelineStateCache::IsPSOPrecachingEnabled())
        return;

    // Called at the start of the existing station streaming request, ahead
    // of the first near view. The RHI cache coalesces requests across visits.
    constexpr uint64 Keys[] = {
        0x5f2cda60ae79f47bULL, 0x5d077003bca8d858ULL, 0x6e18e668aa561aa7ULL,
        0xa93673dd6900adacULL, 0x49bc88fa3a8c381aULL, 0x3784c1543a01c84eULL
    };
    FPSOPrecacheRequestParams Params;
    Params.CollectorName = TEXT("HavenApproach");
    Params.InMemoryMode = EPSOPrecacheInMemoryMode::Cached;
    for (uint64 Key : Keys)
    {
        FShaderHash Code;
        Code.Hash = Key;
        if (!FShaderCodeLibrary::ContainsShaderCode(Code)) continue;
        const FComputeShaderRHIRef Shader = FShaderCodeLibrary::CreateComputeShader(GMaxRHIShaderPlatform, Code);
        if (!Shader.IsValid()) continue;
        PipelineStateCache::PrecacheComputePipelineState(FComputePipelineStateInitializer(Shader), Params);
    }
}
#endif
'''


def install(change):
    include = '#include "ProceduralMeshComponent.h"'
    dock = '        Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_HavenDock.SM_HavenDock")));'
    change('NearStations.cpp',
           (include, include + '\n' + WARM),
           (dock, '#if PLATFORM_WINDOWS && UE_BUILD_SHIPPING && !WITH_EDITOR\n'
                  '        RequestHavenCompute461();\n#endif\n' + dock))
