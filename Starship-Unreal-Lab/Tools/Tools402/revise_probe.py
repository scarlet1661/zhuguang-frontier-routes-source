from pathlib import Path
p=Path(__file__).resolve().parent/'tools.inl'
s=p.read_text('utf-8-sig')
s=s.replace('static Map Loaded;', 'static Map Loaded;')
s=s.replace('const bool CPU=FParse::Param(FCommandLine::Get(),TEXT("WayfarerTools402CPU"));','')
s=s.replace('  const FVector Relative[]={FVector(-885,177,1.67),FVector(0,-11.70,6.65),FVector(-7,4.85,4.15),FVector(-5,-5.6,5.25)};', '  TArray<UStaticMeshComponent*> InstalledParts;R.Cabin->GetComponents(InstalledParts);')
a=s.index('   auto* C=NewObject<UStaticMeshComponent>')
b=s.index('\n   for(int J=0;',a)
s=s[:a]+'''   UStaticMeshComponent* C=nullptr;for(auto* Existing:InstalledParts)if(Existing->GetName()==FString(TEXT("ServiceTools402_"))+Names[I])C=Existing;
   if(!Need(C&&C->GetStaticMesh()==M,TEXT("tools402 production presentation components")))return Result(false);Parts.Add(C);'''+s[b:]
s=s.replace('  // Actual existing collision;', '''  TArray<UBoxComponent*> Contacts;R.Cabin->GetComponents(Contacts);int ContactCount=0;
  for(auto* C:Contacts)if(C->GetName().StartsWith(TEXT("ServiceTools402_Contact"))){++ContactCount;
   if(!Need(C->GetCollisionEnabled()==ECollisionEnabled::QueryOnly&&C->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block&&C->CanCharacterStepUpOn==ECB_No,TEXT("tools402 capsule contacts")))return Result(false);
   for(int Channel=0;Channel<ECC_MAX;++Channel)if(Channel!=ECC_Pawn&&!Need(C->GetCollisionResponseToChannel(ECollisionChannel(Channel))==ECR_Ignore,TEXT("tools402 other channels unchanged")))return Result(false);
  }
  if(!Need(ContactCount==2,TEXT("tools402 body and lid contacts only")))return Result(false);
  TArray<FVector> ClosedStops;
  // Actual existing collision;''')
s=s.replace('    double Gap=DBL_MAX;', '    if(Angle==0)ClosedStops.Add(Stop);\n    double Gap=DBL_MAX;')
s=s.replace('  Configure(105);Pilot.SetActorLocation', '''  // A player stopped by the closed kit must also remain outside the opening lid.
  for(int Angle=0;Angle<=105;Angle+=5){Configure(Angle);for(const FVector& Stop:ClosedStops){
   const FVector A=Stop-FVector(0,0,Half-Radius),B=Stop+FVector(0,0,Half-Radius);
   for(const FVector& V:Vertices()){const double Gap=FVector::Dist(V,FMath::ClosestPointOnSegment(V,A,B))-Radius;MinPlayerGap=FMath::Min(MinPlayerGap,Gap);if(Gap<-.05)Placement=false;}
  }}
  if(!Need(Placement,TEXT("tools402 closed open and moving lid clear player capsule")))return Result(false);
  Configure(105);Pilot.SetActorLocation''')
s=s.replace('  if(CPU){Worker->Destroy();for(auto* C:Parts)C->DestroyComponent();Pilot.SetActorLocation(OriginalPilot,false);return Result(true);}', '  if(!Need(Placement,TEXT("tools402 robot route and return clear tools")))return Result(false);')
s=s.replace('R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();', 'R.Cabin->Apply(G,0,R.Ship->GetExtension());Configure(Step==0?0:105);R.RefreshInput();')
s=s.replace('Worker->Destroy();for(auto* C:Parts)C->DestroyComponent();Pilot.SetActorLocation', 'Worker->Destroy();Pilot.SetActorLocation')
s=s.replace('tools402 candidate removed and no save writes','tools402 complete and no save writes')
p.write_text(s,encoding='utf-8')
p=Path(__file__).resolve().parent/'capture.py';s=p.read_text('utf-8-sig')
s=s.replace('BUILD_DIR=\'shipping\'', 'BUILD_DIR=\'shipping-r2\'')
s=s.replace("INPUT_FILE='audit-inputs.json'", "INPUT_FILE='audit-inputs-r2.json'")
s=s.replace('return b\'#include "Components/PoseableMeshComponent.h"\\n\'+raw', 'return b\'#include "Components/PoseableMeshComponent.h"\\n#include "Components/BoxComponent.h"\\n\'+raw')
s=s.replace("'build', 'capture','cpu'", "'build', 'capture'")
s=s.replace("assert report['passed'] and report['phase']==phase and report['actualPackagedClient']", "assert report['passed'] and report['phase']==phase and report['actualPackagedClient']\n        assert report['presentationMetrics']['placementPassed']")
p.write_text(s,encoding='utf-8')
