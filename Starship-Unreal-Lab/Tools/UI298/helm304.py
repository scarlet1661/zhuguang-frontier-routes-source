"""Verify the P1 approach cues using the existing gated client and isolated native pilot."""
import ctypes
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ctypes.windll.kernel32.SetErrorMode(0x8003)
if __name__=='__main__' and sys.argv[1:]:
    import release
    release.OUT=release.E/'Helm304/normal'
    release.DEST=release.LAB/'Builds/Wayfarer-Preview-304'
    if sys.argv[1:]==['build']:
        release.build(304,desktop_candidate=False)
    elif len(sys.argv)==2 and sys.argv[1] in ('yaw720','yaw1080','overspeed720','overspeed1080','flow'):
        release.smoke(sys.argv[1])
    else:
        raise SystemExit('helm304.py [build | yaw720 | yaw1080 | overspeed720 | overspeed1080 | flow]')
    raise SystemExit(0)

sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards
trade=guards.trade
SOURCES=guards.SOURCES
WIDGET=guards.WIDGET
OUT=trade.E/'Helm304/stability'
CAPTURE=False
CAPTURE_REASON='Both complete-client views are captured separately.'
BUILD_WAIT=600
validate_native=guards.validate_native

def instrument(hud,sales):
    hud,sales=guards.instrument(hud,sales)
    anchor='Measurements=Widget->Measure296();'
    return hud,trade.one(sales,anchor,anchor+r'''
        FWayfarerFlight Probe=R.Game->Flight;Probe.State.Dock.Empty();Probe.State.StellarTransfer.Reset();
        Probe.OriginPort=TEXT("haven");Probe.Destination=Probe.State.SceneContext=TEXT("relay");Probe.Leg=TEXT("arrive");
        Probe.SaveFailed=Probe.ReadOnly=Probe.Cruise=Probe.Docking=false;Probe.State.Pitch=0;
        auto At=[&](float X,float Z,float Yaw){
            Probe.State.Position=Probe.Port(Probe.Destination)+FVector3f(X,0,Z);Probe.State.Yaw=Yaw;
            return WFApproach::Read(Probe,true);
        };
        auto Left=At(8,-275,PI),Right=At(8,275,0),Across=At(8,-275,PI/2);
        auto Inside=At(5.99f,-275,PI),Edge=At(6,-275,PI),Close=At(8,-89,PI);
        Probe.Cruise=true;
        const bool Signs=Left.OffsetSide==-1&&Right.OffsetSide==1&&Across.OffsetSide==0;
        const bool Marks=Left.Alignment.Valid&&Right.Alignment.Valid&&Edge.OffCentre&&Edge.Alignment.Valid&&
            !Inside.OffCentre&&!Inside.Alignment.Valid&&!Close.Alignment.Valid&&!WFApproach::Read(Probe,true).StationBerth;
        Set(Measurements,"pilotRelativeSides",Signs);Set(Measurements,"outerGateAndBand",Marks);
        if(!Signs||!Marks)return {};
''')

if __name__=='__main__':
    guards.NEGATIVE=False
    guards.suite296.OUT=Path('helm304')
    guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
