"""In-engine silhouette review. Compiles only for the lab. No release entry."""
def enable(read,write,unit,patch,version):
    f='WayfarerHangarSigns.cpp'
    s=read(f)
    hook='UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,USceneComponent* Base){'
    revised=version!='orbit66'
    s=patch(s,hook,unit('orbital_pier.inl' if revised else 'orbital_sketch.inl')+'\n'+hook)
    if revised:
        first=s.index('    UMaterialInterface* Paint[Count]',s.index(hook))
        s=patch(s,s[first:s.index('    for(auto I:Paint)',first)],unit('orbit_finish.inl'))
    hook='    radiator(M);receivingBridge(M);relayCabin(M);'
    s=patch(s,hook,hook+"""
    int32 Profile=0;
    FParse::Value(FCommandLine::Get(),TEXT("DockStudy="),Profile);
    OrbitPier Study(M);
    if(Profile==1)Study.spindle();
    else if(Profile==2)Study.arc();
    else if(Profile==3)Study.cluster();""")
    if revised:
        s=patch(s,'    OrbitPier Study(M);','''    int32 Starts[Count];
    for(int32 k=0;k<Count;++k)Starts[k]=M.Sections[k].Face.Num();
    OrbitPier Study(M);if(Profile>0)Study.backplane();''')
        s=patch(s,'    else if(Profile==3)Study.cluster();','    else if(Profile==3)Study.cluster();\n'+unit('harbour_scan.inl'))
        s='#include "Misc/FileHelper.h"\n'+s
    write(f,s)

def camera(hud,unit,patch):
    hud=patch(hud,'#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "Camera/CameraActor.h"\n#include "Camera/CameraComponent.h"')
    hook='        else if(Op==TEXT("exit")){'
    return patch(hud,hook,unit('orbit_rig.inl')+'\n'+hook)
