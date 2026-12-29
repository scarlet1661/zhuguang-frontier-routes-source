        // R34 side reading lights, not the radios, switches, or cabin lamps.
        // Shield their grazing rays from the overhead return. Preserve their
        // authored positions, relative warm/cool balance and inboard reach.
        const auto Mount385=Coordinates(P);
        if(FMath::Abs(Mount385.X-701.)<.2&&FMath::Abs(FMath::Abs(Mount385.Y)-134.)<.2&&
           FMath::Abs(Mount385.Z-241.1)<.2&&FMath::Abs(N(D,"width")-36.)<.2){
            Lamp->SetBarnDoorAngle(39.f);
            Lamp->SetBarnDoorLength(12.f);
            Lamp->SetIntensity(FMath::Min(float(N(D,"cd"))*.30f,9.f));
        }
