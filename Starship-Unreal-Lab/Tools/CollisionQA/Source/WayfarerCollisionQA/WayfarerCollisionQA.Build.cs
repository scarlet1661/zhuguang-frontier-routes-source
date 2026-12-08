using UnrealBuildTool;
public class WayfarerCollisionQA : ModuleRules
{
    public WayfarerCollisionQA(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Json","PhysicsCore","Chaos","ChaosCore","UnrealEd","AssetTools","MeshDescription","StaticMeshDescription","UMG","RenderCore","RHI","TargetPlatform"});
    }
}
