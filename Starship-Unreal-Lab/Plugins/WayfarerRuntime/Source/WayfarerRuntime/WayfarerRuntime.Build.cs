using UnrealBuildTool;
public class WayfarerRuntime : ModuleRules
{
    public WayfarerRuntime(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","InputCore","Json","SlateCore","Slate","UMG","ApplicationCore"});
        PrivateDependencyModuleNames.AddRange(new[]{"RenderCore","RHI","ProceduralMeshComponent"});
        if (Target.bBuildEditor) PrivateDependencyModuleNames.AddRange(new[]{"UnrealEd","SlateNullRenderer"});
    }
}
