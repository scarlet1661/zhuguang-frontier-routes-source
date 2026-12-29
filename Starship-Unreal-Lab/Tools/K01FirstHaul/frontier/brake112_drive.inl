// ZG-DESK-112. One ship, one drive, one braking distance.
// ManualImpulse says how this ship answers: 1 is the bare hull with an empty hold, 20 m/s2.
// Grade in WayfarerGameplay.cpp takes it from the hold and the outfit. It used to count for
// speeding up by hand only, every stop was reckoned and flown at 20 m/s2.
namespace WFDrive112 {
constexpr float Full=20.f;  // m/s2 at 1
constexpr float Share=.8f;  // What a planned stop may ask of the drive. The rest is for corrections.
static float Own(const FWayfarerFlight& F){return Full*F.ManualImpulse;}
// The automatic pilot keeps the pace it has always had, and gives way to a heavier ship only.
static float Weak(const FWayfarerFlight& F){return FMath::Min(1.f,F.ManualImpulse);}
// Metres from this speed to rest. The ship's screen, the doorway and the automatic pilot all ask here.
template<class T> static T Metres(T Speed,T Drive){return Speed*Speed/(T(2)*Drive);}
}