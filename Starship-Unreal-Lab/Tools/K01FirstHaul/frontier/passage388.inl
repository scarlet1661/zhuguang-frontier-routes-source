// One ship-space transfer function. The route owns time and motion, never the camera.
// X is the forward tangent of the navigation frame. The two existing wake layers
// sample cot(theta) along that axis. Never slide a card across the player's view.
#ifndef WF_PASSAGE_RESPONSE_388
#define WF_PASSAGE_RESPONSE_388
namespace WFPassage388 {
struct FResponse {
    float Pressure=0, Slip=0, Travel=0, ReturnLoad=0;
};
inline FResponse Read(const WFTransitPresentation::FSnapshot& T,bool Visual){
    FResponse R;
    if(!T.Valid||!T.ShowQuantum)return R;
    const auto& A=T.Passage;
    const float D=FMath::Clamp(A.Distance,0.f,1.f);
    // Spread the first and last few tenths of a percent of a long flight.
    // This remapping stays monotonic through braking, pauses and a restored leg.
    const auto Shoulder=[](float V){return FMath::Sqrt(FMath::Sqrt(V+.000001f));};
    R.Travel=.48f*D+.26f*(1.f+(Shoulder(D)-Shoulder(1.f-D))/(Shoulder(1.f)-Shoulder(0.f)));
    const float Speed=FMath::Sqrt(FMath::Clamp(A.Rate,0.f,1.f));
    const float Load=Speed*(1.8f-.8f*Speed);
    const float Take=FMath::SmoothStep(0.f,.125f,float(T.PhaseSeconds));
    // The coupling preloads before the ship accelerates. No false movement on charge.
    if(T.QuantumPhase==TEXT("charge")){
        R.Pressure=.145f*Take+.155f*FMath::Clamp(A.Coupling/.222f,0.f,1.f);
    }else if(T.QuantumPhase==TEXT("exit")){
        R.Pressure=(.49f-.29f*Take)*FMath::Clamp(A.Coupling/.222f,0.f,1.f);
        R.ReturnLoad=1.f;
    }else{
        const float Engage=T.Phase==TEXT("cruise")?Take:1.f;
        R.Pressure=.30f+.19f*Engage+.51f*Load;
        R.Slip=.34f*Speed+.66f*Load;
        R.ReturnLoad=FMath::SmoothStep(.52f,.89f,D)*(1.f-.7f*Load);
    }
    if(Visual){
        bool Calm=false;
        if(GConfig&&!GGameUserSettingsIni.IsEmpty())
            GConfig->GetBool(TEXT("WayfarerInterface"),TEXT("ReducedMotion"),Calm,GGameUserSettingsIni);
        // Attenuate angular displacement, exposed streaks and the matching
        // reflections. Keep the same physical crossing time and audio bus.
        if(Calm){R.Pressure*=.34f;R.Slip*=.28f;}
    }
    return R;
}
}
#endif
