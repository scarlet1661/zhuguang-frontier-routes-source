// Additional photo positions within the existing pump-ready service state.
// The ordinary observer continues the cartridge removal, install and retest afterwards.
static int SideStep=0, SideWarm=0;
static FString SidePath;
static List SideImages;
if (SideStep<2)
{
    if (SideWarm==0)
    {
        const bool New=SideStep==1;
        if (SideStep==0)
        {
            if (!Need(WheelMount.Web && WheelMount.Gland &&
                WheelMount.Gland->GetAttachParent()==WheelMount.Pipe &&
                WheelMount.Web->GetAttachParent()==WheelMount.Rim->GetAttachParent() &&
                WheelMount.Gland->GetRelativeTransform().Equals(GlandNormal,.02),
                TEXT("pipe-mounted gland stays at its normal pose during pump isolation"))) return FinishCoreReview(false);
            const FQuat Turn=WheelNormal.Inverse()*WheelMount.Web->GetAttachParent()->GetRelativeRotation().Quaternion();
            WheelAngle=FMath::RadiansToDegrees(Turn.GetAngle());
            if (!Need(FMath::IsNearlyEqual(WheelAngle,45.,.05),TEXT("three-spoke casting follows original 45 degree valve motion"))) return FinishCoreReview(false);
        }
        if (!Need(WFHandwheelB::Set(WheelMount,New),TEXT("select aperture photography version"))) return FinishCoreReview(false);
    }
    const FVector SideEye(-770,-122,153), SideTarget(-811,-174,136);
    const auto Ship=R.Ship->GetActorTransform();
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(SideEye),
        Ship.TransformRotation((SideTarget-SideEye).Rotation().Quaternion()));
    Pilot.Camera->SetFieldOfView(76);
    PC->PlayerCameraManager->UpdateCamera(0);
    if (++SideWarm<40) return {};
    if (SidePath.IsEmpty())
    {
        const FString File=SideStep==0 ? TEXT("wheel-angle-before.png") : TEXT("wheel-angle-after.png");
        SidePath=Directory/File;
        SideImages.Add(V(Make({{"file",File},{"eye",SideEye.ToString()},{"target",SideTarget.ToString()},
            {"fov",76},{"mesh",WheelMount.Web->GetStaticMesh()->GetPathName()},
            {"mount",WheelMount.Gland->GetStaticMesh()->GetPathName()},
            {"rim",WheelMount.Rim->GetStaticMesh()->GetPathName()},
            {"glandOnPipe",WheelMount.Gland->GetAttachParent()==WheelMount.Pipe},
            {"collisionOff",WheelMount.Web->GetCollisionEnabled()==ECollisionEnabled::NoCollision &&
                             WheelMount.Gland->GetCollisionEnabled()==ECollisionEnabled::NoCollision}})).Data);
        FScreenshotRequest::RequestScreenshot(SidePath,true,false);
        return {};
    }
    if(IFileManager::Get().FileSize(*SidePath)<=1024) return {};
    SidePath.Empty();
    ++SideStep;SideWarm=0;
    if (SideStep==2)
    {
        auto Proof=Make({{"samples",SideImages},{"isolatedTurnDegrees",WheelAngle},
                         {"normalGlandPipeRelative",GlandNormal.ToHumanReadableString()},
                         {"isolatedGlandPipeRelative",WheelMount.Gland->GetRelativeTransform().ToHumanReadableString()}});
        if (!FFileHelper::SaveStringToFile(Json(Proof),*(Directory/TEXT("wheel-witness.json")),
            FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)) return FinishCoreReview(false);
    }
    return {};
}
if (SideWarm++<40)
{
    const auto T=R.Ship->GetActorTransform();
    Pilot.Camera->SetWorldLocationAndRotation(T.TransformPosition(BayEye),T.TransformRotation((BayTarget-BayEye).Rotation().Quaternion()));
    PC->PlayerCameraManager->UpdateCamera(0);
    return {};
}
