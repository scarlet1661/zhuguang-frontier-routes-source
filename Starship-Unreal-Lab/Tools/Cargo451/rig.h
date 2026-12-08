// Authored ship-local UE centimetres. Converted once by the transfer model.
// A track runs from receipt (negative time), through park (time 0), to the bay.
struct FWayfarerCargoKey
{
    float Time=0;
    FVector3f CaseCm=FVector3f::ZeroVector,RoverCm=FVector3f::ZeroVector;
    float LiftCm=0,GateCm=0,Door=0;
};
struct FWayfarerCargoTrack
{
    TArray<FWayfarerCargoKey> Keys;
};
