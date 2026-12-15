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

def vessel_photos(hud,unit,patch):
    """Fixture only. Convert the display sheet's eye and target to actor cm."""
    import re, math
    data=unit('keelroom.html')
    poses=data.split('const shots={')[1].split('};')[0]
    angle=float(re.search(r'new T.PerspectiveCamera\((\d+),',data)[1])
    fov=math.degrees(2*math.atan(math.tan(math.radians(angle*.5))*16./9.))
    def xyz(v,s=100.):return 'FVector(%.7f,%.7f,%.7f)'%(-s*v[2],s*v[0],s*v[1])
    row=[]
    for q in 'fore aft pier port leaves beam lift nacelle drive bus joint pump gear cap top stencil stairfoot threshold servicewell'.split():
        coords=re.search(r'\b'+q+r":\['[^']+',([0-9e+\-., ]+)\]",poses)[1]
        a=[float(c)for c in coords.split(',')]
        assert len(a) in (3,6)
        row.append('                {TEXT("%s"),%s,%s},'%(q,xyz(a,89.3 if len(a)==3 else 100),xyz(a[3:] or [0,1.35,.7])))
    rig="""
        else if(Op==TEXT("redFrame") && Runtime->Ship && !G.Flight.State.Dock.IsEmpty()){
            struct FRFView { const TCHAR* Code;FVector P,Aim; };
            static const FRFView RFViews[]={
%s
            };
            if(Arg==TEXT("pilot")){PC->SetViewTarget(Pawn);FirstHaulAck=Op;}
            else for(const FRFView& RFPoint:RFViews)if(Arg==RFPoint.Code){
                const FTransform RFHull=Runtime->Ship->GetActorTransform();
                const FVector RFEye=RFHull.TransformPosition(RFPoint.P);
                const FVector RFAim=RFHull.TransformPosition(RFPoint.Aim);
                auto* RFCamera=Runtime->GetWorld()->SpawnActor<ACameraActor>(RFEye,(RFAim-RFEye).Rotation());
                if(RFCamera){
                    RFCamera->GetCameraComponent()->SetFieldOfView((Arg==TEXT("stairfoot")||Arg==TEXT("threshold"))?76.f:%.7ff);
                    RFCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
                    PC->SetViewTarget(RFCamera);
                    FirstHaulAck=Op;
                }
                break;
            }
        }
"""%('\n'.join(row),fov)
    hook='        else if(Op==TEXT("exit")){'
    return patch(hud,hook,rig+hook)
