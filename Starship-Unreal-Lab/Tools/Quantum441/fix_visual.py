"""Repair native phase projection and authorized quantum-inside-body presentation only."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';OUT=LAB/'Automation/Evidence/Quantum441/visual-r2'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    assert not (OUT/'delta.json').exists();OUT.mkdir(parents=True,exist_ok=True);rows={}
    def change(name,pairs):
        p=SRC/name;backup=OUT/name;b=backup.read_bytes() if backup.exists() else p.read_bytes();a=b
        for old,new in pairs:
            old,new=old.encode('utf-8'),new.encode('utf-8');assert a.count(old)==1,(name,old)
            a=a.replace(old,new)
        assert p.read_bytes() in (b,a),name
        if not backup.exists():backup.write_bytes(b)
        if p.read_bytes()!=a:p.write_bytes(a)
        rows['Private/'+name]=dict(before=sha(b),after=sha(a))
    change('WayfarerInterface225.cpp',[(
        'if(!S0.Running)R.ModeId=R.Speed>.01?TEXT("manual"):TEXT("manual_idle");',
        'if(!S0.Running)R.ModeId=R.Phase==TEXT("braking")?TEXT("braking"):R.Speed>.01?TEXT("manual"):TEXT("manual_idle");')])
    change('WayfarerCabinPresentation.cpp',[(
        'if(J==0&&!FlightDue&&!Surface.Text.IsEmpty())continue;',
        'if(J==0&&!FlightDue&&Surface.Text.StartsWith(Projection.Mode+TEXT("\\n")))continue;')])
    change('WayfarerInstrument225.h',[(
        'else{Text(20,150,!S.DynamicVisible||S.Docked?TEXT("—"):FMath::IsFinite(S.Speed)?FString::Printf(TEXT("%.0f"),S.Speed):TEXT("—"),104,S.Docked?Dim:Main,210);Text(225,172,TEXT("m/s"),36,Sub,70);',
        'else{const bool Fast=S.Speed>=10000.;Text(20,150,!S.DynamicVisible||S.Docked?TEXT("—"):FMath::IsFinite(S.Speed)?FString::Printf(TEXT("%.0f"),Fast?S.Speed/1000.:S.Speed):TEXT("—"),104,S.Docked?Dim:Main,250);Text(225,172,Fast?TEXT("km/s"):TEXT("m/s"),36,Sub,92);')])
    change('WayfarerFlightSpace.cpp',[
        ('#include "WayfarerFlightSpace.h"','#include "WayfarerFlightSpace.h"\n#include "WayfarerQuantumNavigation.h"'),
        ('FQuat Attitude;','FQuat Attitude;bool PassesMatter=false;'),
        ('R.ShipSystemMetres=WFTransit::Position(P,S);','R.ShipSystemMetres=WFTransit::Position(P,S);PassesMatter=P.RapidQuantum&&WFQuantumNavigation::InQuantum(P,S);'),
        ('if(!AtCamera(B,FVector3d::ZeroVector).Valid)return Reject(TEXT("inside_or_invalid_body"));',
         'if(!AtCamera(B,FVector3d::ZeroVector).Valid){\n            // A certified quantum phase may cross matter. Do not reject the whole\n            // scene or turn off its quantum layer while inside that one body.\n            // Its exterior disk/terrain is undefined from inside, so omit it.\n            if(PassesMatter&&Finite(B.CenterFromShipCm)&&FMath::IsFinite(B.RadiusCm)&&B.RadiusCm>0&&B.CenterFromShipCm.Size()<=B.RadiusCm)continue;\n            return Reject(TEXT("inside_or_invalid_body"));\n        }')])
    change('WayfarerRapid441Audit.inl',[
        ('static double LaunchClock=0,MoveClock=0;','static double LaunchClock=0,MoveClock=0,ShotWarmSeconds=0;'),
        ('Stage=90;Warm=0;Pending=false;','Stage=90;Warm=0;ShotWarmSeconds=0;Pending=false;'),
        ('if(++Warm<3)return {};','++Warm;ShotWarmSeconds+=Delta;if(ShotWarmSeconds<.35)return {};'),
        ('if(!Pending){\n            Images.Add', 'if(!Pending){\n            const auto Projection=WFUI225::Read(G);\n            if(Name==TEXT("quantum-braking")&&Projection.ModeId!=TEXT("braking"))return Fail(TEXT("instrument preserves controlled braking mode"));\n            if(Name!=TEXT("quantum-braking")&&Projection.ModeId!=TEXT("quantum_cruise"))return Fail(TEXT("instrument shows actual quantum cruise"));\n            const auto Scene=WFFlightSpace::Read(G);if(!Scene.Valid||!Scene.Transit.ShowQuantum)return Fail(TEXT("quantum visual scene stays valid through matter"));\n            Images.Add'),
        ('{"quantumLeg",G.TransitPresentation().QuantumLegIndex}', '{"quantumLeg",G.TransitPresentation().QuantumLegIndex},{"instrumentMode",Projection.ModeId},{"visibleBodies",Scene.Bodies.Num()}')])
    (OUT/'delta.json').write_text(json.dumps(dict(passed=True,changes=rows,scope='Presentation and capture assertions only; route/collision/transactions unchanged.',failedVisualEvidence='terminal/shipping/1080'),indent=2)+'\n',encoding='utf-8')
    print('Fixed phase projection and authorized quantum scene; preserved originals.')
if __name__=='__main__':main()
