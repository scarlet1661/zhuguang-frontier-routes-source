// Same ordinary synthetic session; uses bound input delegates, never OS input.
Map Framing539Inputs(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
 auto& G=*R.Game;auto* Root=R.VesselPlayerRoot.Get();Map Result=Make({});
 auto Record=[&](const char* Name,bool OK){Set(Result,Name,OK);Check(UTF8_TO_TCHAR(Name),OK);};
 const bool Outside=Pilot.External;Pilot.SetExternal(true);
 Record("c03Default4210",FMath::IsNearlyEqual(Pilot.OrbitDistance(),4210.f));
 auto Wheel=[&](float Delta){if(Pilot.InputComponent)for(auto& Binding:Pilot.InputComponent->AxisKeyBindings)
  if(Binding.AxisKey==EKeys::MouseWheelAxis){Binding.AxisDelegate.Execute(Delta);return true;}return false;};
 const bool Bound=Wheel(-1.f);const float Zoom=Pilot.OrbitDistance();
 Record("wheelUsesExistingBinding",Bound&&FMath::IsNearlyEqual(Zoom,4631.f,.01f));
 Pilot.ConfigureVesselSeat(Root);Record("sameRootPreservesZoom",FMath::IsNearlyEqual(Pilot.OrbitDistance(),Zoom));
 Pilot.SetExternal(false);Pilot.SetExternal(true);Record("viewHandoffPreservesZoom",FMath::IsNearlyEqual(Pilot.OrbitDistance(),Zoom));
 R.TogglePause();const bool Paused=G.Paused;Wheel(-1.f);
 Record("pausedWheelIgnored",Paused&&FMath::IsNearlyEqual(Pilot.OrbitDistance(),Zoom));
 R.TogglePause();Record("resumePreservesZoom",!G.Paused&&FMath::IsNearlyEqual(Pilot.OrbitDistance(),Zoom));
 const FVector Direction=Pilot.OrbitState().Direction;
 Pilot.ApplyLookDelta(3,2,true);const bool Dragged=Pilot.OrbitState().Manual&&!Pilot.OrbitState().Direction.Equals(Direction,.001);
 Pilot.ApplyLookDelta(-3,-2,true);Pilot.ResetOrbit();
 Record("orbitAndResetPreserveZoom",Dragged&&!Pilot.OrbitState().Manual&&FMath::IsNearlyEqual(Pilot.OrbitDistance(),Zoom));
 Wheel(-100.f);Record("zoomUpperLimitUnchanged",FMath::IsNearlyEqual(Pilot.OrbitDistance(),16000.f));
 Wheel(100.f);Record("zoomLowerLimitUnchanged",FMath::IsNearlyEqual(Pilot.OrbitDistance(),2200.f));
 Pilot.ConfigureVesselSeat(nullptr);Record("k01Default3100",FMath::IsNearlyEqual(Pilot.OrbitDistance(),3100.f));
 Pilot.ConfigureVesselSeat(Root);Record("switchBackC03Default",FMath::IsNearlyEqual(Pilot.OrbitDistance(),4210.f));
 Pilot.SetExternal(Outside);return Result;
}
