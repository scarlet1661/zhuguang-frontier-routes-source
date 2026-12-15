    // Lower flight. The new outer pair folds uphill past the original
    // inboard pivots. Move the grip as the cross-link of that parallelogram.
    {
        const float SlopeArc=FMath::Lerp(PI*.5f,-Angle,Guard);
        const FVector Span=FVector(109.,0.,2.5)+FQuat(FVector::RightVector,-SlopeArc).RotateVector(FVector::UpVector*80.);
        for(const FString& Prefix:{FString(TEXT("A31_L_Rail")),FString(TEXT("A31_R_Rail"))})
        {
            Axis(Nodes.FindRef(Prefix+TEXT("Upright0")),SlopeArc);
            Axis(Nodes.FindRef(Prefix+TEXT("Upright1")),SlopeArc);
            Pos(Nodes.FindRef(Prefix+TEXT("Grip")),Span);
        }
    }
