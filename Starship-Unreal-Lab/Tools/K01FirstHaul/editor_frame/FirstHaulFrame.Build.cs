using UnrealBuildTool;
public class FirstHaulFrame : ModuleRules
{
    public FirstHaulFrame(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine"});
        PrivateDependencyModuleNames.AddRange(new[]{"MeshDescription","StaticMeshDescription"});
    }
}
