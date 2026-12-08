// Private K-01 sample. The stock rim and its isolation pivot remain in use.
namespace WFHandwheelB
{
    struct FMount
    {
        UStaticMeshComponent* Rim = nullptr;
        UStaticMeshComponent* Web = nullptr;
        UStaticMeshComponent* Gland = nullptr;
        UStaticMeshComponent* Pipe = nullptr;
    };

    inline FMount Find(UWorld* World)
    {
        FMount M;
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            UStaticMeshComponent** Slot = nullptr;
            if (It->ActorHasTag(TEXT("part_01720"))) Slot = &M.Rim;
            else if (It->ActorHasTag(TEXT("part_01721"))) Slot = &M.Web;
            else if (It->ActorHasTag(TEXT("part_01722"))) Slot = &M.Gland;
            else if (It->ActorHasTag(TEXT("part_01701"))) Slot = &M.Pipe;
            if (Slot)
            {
                if (*Slot) return {};
                *Slot = Cast<UStaticMeshComponent>(It->GetRootComponent());
            }
        }
        return M;
    }

    inline bool Set(const FMount& M, bool Enabled)
    {
        if (!M.Rim || !M.Web || !M.Gland || !M.Pipe || !M.Rim->GetAttachParent() ||
            M.Web->GetAttachParent() != M.Rim->GetAttachParent() ||
            M.Web->GetCollisionEnabled()!=ECollisionEnabled::NoCollision ||
            M.Gland->GetCollisionEnabled()!=ECollisionEnabled::NoCollision ||
            M.Web->OverrideMaterials.Num() || M.Gland->OverrideMaterials.Num()) return false;
        const TCHAR* WebPath = Enabled
            ? TEXT("/Game/Wayfarer/Inspection739/HandwheelB/SM_K01_C02_HandwheelB.SM_K01_C02_HandwheelB")
            : TEXT("/Game/Wayfarer/Meshes/batch_009_part_01721.batch_009_part_01721");
        const TCHAR* GlandPath = Enabled
            ? TEXT("/Game/Wayfarer/Inspection739/HandwheelB/SM_K01_C02_ValveGlandB.SM_K01_C02_ValveGlandB")
            : TEXT("/Game/Wayfarer/Meshes/batch_009_part_01722.batch_009_part_01722");
        UStaticMesh* WebMesh = LoadObject<UStaticMesh>(nullptr,WebPath);
        UStaticMesh* GlandMesh = LoadObject<UStaticMesh>(nullptr,GlandPath);
        if (!WebMesh || !GlandMesh) return false;
        USceneComponent* Parent = Enabled ? M.Pipe : M.Rim->GetAttachParent();
        if (M.Gland->GetAttachParent()!=Parent &&
            !M.Gland->AttachToComponent(Parent,FAttachmentTransformRules::KeepWorldTransform)) return false;
        if (Enabled)
            M.Gland->SetWorldTransform(FTransform(M.Pipe->GetComponentQuat(),
                M.Web->GetComponentLocation(), M.Web->GetComponentScale()));
        else
            M.Gland->SetRelativeTransform(M.Web->GetRelativeTransform());
        M.Web->SetStaticMesh(WebMesh);
        M.Gland->SetStaticMesh(GlandMesh);
        return M.Web->GetStaticMesh()==WebMesh && M.Gland->GetStaticMesh()==GlandMesh;
    }
}
