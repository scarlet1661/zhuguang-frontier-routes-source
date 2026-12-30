"""Targeted first-use PSO warmup for the Haven mooring transition, both lanes."""

# UE 5.9, DX12 SM6. Only the five draws observed at contact from both ships
# at entrance 01. Keep the post-effect, light volume and stencil states explicit.
# No driver blobs, cache files, scene mutation, duplicate draws or waits.
# Recheck IDs on a recook. Missing shader library entries fall back to UE.
DRAWS = '''#include "DynamicRHI.h"

namespace HavenContact464
{
enum class EPass : uint8 { Strip, Quad, Inside, Outside, Stencil };

static void Prepare(const FPSOPrecacheRequestParams& Params, EPass Pass, uint64 Vertex, uint64 Pixel)
{
    FShaderHash VS, PS;
    VS.Hash = Vertex;
    PS.Hash = Pixel;
    if (!FShaderCodeLibrary::ContainsShaderCode(VS) || !FShaderCodeLibrary::ContainsShaderCode(PS))
        return;
    const auto V = FShaderCodeLibrary::CreateVertexShader(GMaxRHIShaderPlatform, VS);
    const auto P = FShaderCodeLibrary::CreatePixelShader(GMaxRHIShaderPlatform, PS);
    if (!V.IsValid() || !P.IsValid()) return;

    const bool Stencil = Pass == EPass::Stencil;
    const bool Surface = Pass == EPass::Quad;
    const bool Strip = Pass == EPass::Strip;
    const bool Outside = Pass == EPass::Outside;
    const bool Inside = Pass == EPass::Inside;
    FVertexDeclarationElementList Inputs;
    if (Stencil)
    {
        Inputs.Emplace(0, 0, VET_Float3, 0, 12);
        Inputs.Emplace(1, 0, VET_UInt, 13, 0, true);
    }
    else
    {
        Inputs.Emplace(0, 0, VET_Float4, 0, Surface ? 32 : 16);
        if (Surface) Inputs.Emplace(0, 16, VET_Float2, 1, 32);
    }

    FBlendStateInitializerRHI::FRenderTarget Target;
    if (Stencil)
        Target = {BO_Add, BF_SourceAlpha, BF_InverseSourceAlpha, BO_Add, BF_Zero, BF_InverseSourceAlpha};
    else if (!Strip)
        Target = {BO_Min, BF_One, BF_One, BO_Min, BF_One, BF_One, CW_BA};
    FBlendStateInitializerRHI Blend(Target);
    Blend.bUseIndependentRenderTargetBlendStates = true;
    const auto B = RHICreateBlendState(Blend);
    const auto R = RHICreateRasterizerState(FRasterizerStateInitializerRHI(
        FM_Solid, Outside ? CM_CW : Inside ? CM_CCW : CM_None, true));
    const auto D = RHICreateDepthStencilState(Stencil
        ? FDepthStencilStateInitializerRHI(false, CF_GreaterEqual,
              true, CF_Always, SO_Keep, SO_Keep, SO_Replace,
              false, CF_Always, SO_Keep, SO_Keep, SO_Replace, 0xff, 0xf6)
        : FDepthStencilStateInitializerRHI(false, Outside ? CF_GreaterEqual : CF_Always));

    FGraphicsPipelineStateInitializer G;
    G.BoundShaderState.VertexDeclarationRHI = PipelineStateCache::GetOrCreateVertexDeclaration(Inputs);
    G.BoundShaderState.VertexShaderRHI = V;
    G.BoundShaderState.PixelShaderRHI = P;
    G.BlendState = B;
    G.RasterizerState = R;
    G.DepthStencilState = D;
    G.PrimitiveType = Strip ? PT_TriangleStrip : PT_TriangleList;
    G.NumSamples = 1;
    G.RenderTargetsEnabled = 1;
    G.RenderTargetFormats[0] = Stencil ? PF_FloatRGBA : PF_B8G8R8A8;
    if (Inside || Outside || Stencil)
    {
        G.DepthStencilTargetFormat = PF_DepthStencil;
        G.DepthStencilTargetFlag = ETextureCreateFlags::DepthStencilTargetable;
        G.DepthTargetLoadAction = G.StencilTargetLoadAction = ERenderTargetLoadAction::ELoad;
        G.DepthTargetStoreAction = G.StencilTargetStoreAction = ERenderTargetStoreAction::EStore;
    }
    G.StatePrecachePSOHash = RHIComputeStatePrecachePSOHash(G);
    PipelineStateCache::PrecacheGraphicsPipelineState(G, Params);
}

static void Request()
{
    if (RHIGetInterfaceType() != ERHIInterfaceType::D3D12) return;
    FPSOPrecacheRequestParams Params;
    Params.CollectorName = TEXT("HavenContact");
    Params.InMemoryMode = EPSOPrecacheInMemoryMode::Cached;
    Prepare(Params, EPass::Strip,   0x221cfea5a3fd56c9ULL, 0x0b47d34c2ebe855fULL);
    Prepare(Params, EPass::Quad,    0x4db4f1c49b1398c9ULL, 0xf366eef430a537b0ULL);
    Prepare(Params, EPass::Outside, 0x92fd96b04cd5244cULL, 0xd27718c4cdcfbff0ULL);
    Prepare(Params, EPass::Inside,  0x92fd96b04cd5244cULL, 0xd27718c4cdcfbff0ULL);
    Prepare(Params, EPass::Stencil, 0x586c0f122c1ccfb2ULL, 0x9f516b4eb3634febULL);
}
}
'''


def install(change):
    old = '0x3784c1543a01c84eULL'
    include = '#include "ShaderCodeLibrary.h"'
    keys = '    constexpr uint64 Keys[] = {'
    base = '        Paths.AddUnique(FSoftObjectPath(TEXT("/Game/FirstHaulLocks/SM_HavenDock.SM_HavenDock")));'
    glass = '/Game/K01HelmNative/Materials/M_K01_FootwellWindowTransmission.M_K01_FootwellWindowTransmission'
    change('NearStations.cpp',
           (include, include + '\n' + DRAWS),
           ('static void RequestHavenCompute461()', 'static void RequestHavenPipelines464()'),
           ('        RequestHavenCompute461();', '        RequestHavenPipelines464();'),
           (keys, '    HavenContact464::Request();\n' + keys),
           (old, old + ',\n        0x6faca67c399c5278ULL, 0x63cc0c28689e933bULL, 0x0f11a4577e8c2593ULL'),
           (base, base + '\n        Paths.AddUnique(FSoftObjectPath(TEXT("' + glass + '")));'))
