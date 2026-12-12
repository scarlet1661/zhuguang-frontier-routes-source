"""Build only the isolated interior client from the recorded production input set."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
PERF = LAB / "Tools/K01HelmIntegration/perf"
OUT = LAB / "Automation/Evidence/K01Interior1030" if os.getenv("K01_ROUND")=="1030" else LAB / "Automation/Evidence/K01Interior1029"
if os.getenv("K01_ROUND")=="1031":OUT=OUT.with_name("K01Interior1031")
if os.getenv("K01_ROUND")=="1032":OUT=OUT.with_name("K01Interior1032")
TEMP = Path(os.environ["LOCALAPPDATA"]) / "Temp"
sys.path.insert(0, str(PERF))
from build_perf_client import build_perf_exe

KITCHEN=os.getenv("K01_APPLIANCE")=="1"
CABINET=os.getenv("K01_CABINET")=="1"
CLIENT=OUT/("client1035d" if CABINET else "client1034" if KITCHEN else "client")
LIGHTLAB=os.getenv("K01_LIGHTLAB")=="1"
if LIGHTLAB:
    assert KITCHEN and CABINET and OUT.name=='K01Interior1032'
    CLIENT=OUT/{'A':'client1039','B':'client1039b','C':'client1039c','D':'client1042','E':'client1043'}[os.getenv('K01_LIGHT_PROFILE','A')]
DAMPED=os.getenv("K01_DAMPED")=="1"
if DAMPED:
    assert CLIENT.name=='client1042'
    CLIENT=OUT/'client1046'
SWAY=os.getenv('K01_SWAY')=='1'
if SWAY:
    assert DAMPED
    CLIENT=OUT/'client1048'
PLEATS=os.getenv('K01_PLEATS')=='1'
if PLEATS:
    assert SWAY
    CLIENT=OUT/'client1049'
MESS_SEAT=os.getenv('K01_MESS_SEAT')=='1'
if MESS_SEAT:
    assert PLEATS
    CLIENT=OUT/'client1051b'
TORSION=os.getenv('K01_FABRIC_TORSION')
if TORSION:
    assert MESS_SEAT and TORSION in ('1','B')
    CLIENT=OUT/('client1055b' if TORSION=='B' else 'client1055')
WALK=os.getenv('K01_MOVING_PERF')=='1'
if WALK:
    assert TORSION=='B'
    CLIENT=OUT/'client1056'
LAMP_PROBE=os.getenv('K01_LIGHT_SOURCE_PROBE')=='1'
if LAMP_PROBE:
    assert WALK
    CLIENT=OUT/'client1059'
RECESSED=os.getenv('K01_RECESSED_FIXTURE')=='1'
if RECESSED:
    assert LAMP_PROBE
    CLIENT=OUT/'client1060'
KEYS=os.getenv('K01_LOCAL_KEYS')=='1'
if KEYS:
    assert CLIENT.name=='client1060'
    CLIENT=OUT/'client1074'
ROUTE=os.getenv('K01_TOUR_PROBE')=='1'
if ROUTE:
    assert KEYS
    CLIENT=OUT/('client1077' if os.getenv('K01_HUMAN_REACH')=='1' else 'client1076')
POCKET=os.getenv("K01_LEAF_INSET")=="1"
if POCKET:
    assert CLIENT.name=='client1077'
    CLIENT=OUT/'client1081'
PORTLIGHT=os.getenv("K01_PORTLIGHT")=="1"
if PORTLIGHT:
    assert CLIENT.name=='client1081'
    CLIENT=OUT/'client1084'
KEYWELL=os.getenv('K01_KEYWELL')=='1'
if KEYWELL:
    assert CLIENT.name=='client1084'
    CLIENT=OUT/'client1086'
if __name__ == "__main__":
    source = HERE / ("runtime1030" if os.getenv("K01_ROUND") in ("1030","1031","1032") else "runtime")
    extra={}
    if source.name=="runtime1030":
        key="WayfarerRuntime/Private/WayfarerCabinPresentation.cpp"
        base=LAB/"Automation/Evidence/IntegratedDeparture/production-r9/source"/key
        import hashlib
        assert hashlib.sha256(base.read_bytes()).hexdigest()=="751d214d085a7357184a0160204c708c28587940af87076409b2ccb413091528"
        data=base.read_text(encoding="utf8")
        mark="    if(auto* Lid=ServiceToolsLid.Get()){"
        assert data.count(mark)==1
        extra[key]=CLIENT/base.name
        extra[key].parent.mkdir(exist_ok=True,parents=True)
        extra[key].write_text(data.replace(mark,(HERE/"cargo_update.inl").read_text()+mark),encoding="utf8")
    if OUT.name in ("K01Interior1031","K01Interior1032"):
        from mess1031 import stage
        source=stage(HERE,OUT,source,extra[key],dest=CLIENT/"runtime")
        if OUT.name=="K01Interior1032":
            import mess1032
            mess1032.stage(HERE,source,extra[key])
    if KITCHEN:
        import galley1034
        galley1034.stage(HERE,source,extra,key)
        if CABINET:
            import cabinet1035
            cabinet1035.stage(source)
            if LIGHTLAB:
                import lighting1039
                lighting1039.stage(source)
                if DAMPED:
                    import damping1046
                    damping1046.stage(source)
                    if SWAY:
                        import motion1048
                        motion1048.stage(source,extra[key],pleats=PLEATS)
                        if MESS_SEAT:
                            import stage1051
                            stage1051.stage(HERE,source,extra,extra[key])
                            if TORSION:
                                import torsion1055
                                torsion1055.stage(source,extra[key],clear_alpha=TORSION=='B')
    if WALK:
        import walk1056
        walk1056.stage(source)
    if LAMP_PROBE:
        import lamp1059
        lamp1059.stage(source)
    if RECESSED:
        import downlight1060
        downlight1060.stage(source)
    if KEYS:
        import stage1074
        stage1074.stage(HERE,source,extra[key])
    if ROUTE:
        import stage1076
        stage1076.stage(HERE,source,extra[key],CLIENT.name in ('client1077','client1081','client1084','client1086'))
    if POCKET:
        import stage1081
        stage1081.stage(HERE,source,extra[key])
    if PORTLIGHT:
        import stage1084
        stage1084.stage(source,extra[key])
        if KEYWELL:
            old=extra[key].read_text('utf8')
            a=old.index('const FLinearColor Day=J==1?')
            b=old.index('Inlay->SetVectorParameterValue',a)
            # Use the same daylight white in all three idle light pipes; colour tracks closure.
            extra[key].write_text(old[:a]+'''const FLinearColor Idle=J<3?FLinearColor(.68f,.809f,.747f):FLinearColor(1.f,.657f,.33f);
        const FLinearColor Day=J==1?FMath::Lerp(Idle,FLinearColor(1.f,.187f,.009f),Press):Idle;
        const float Floor=J<3?.065f:.016f;
        LegendDrive[J]=Floor+(J==1?.905f:J<3?.88f:1.24f)*Press;
        '''+old[b:],'utf8')
    result = build_perf_exe(
        LAB, source / "HelmInstallAudit.inl", Path("C:/Program Files/Epic Games/UE_5.8/Engine"),
        TEMP / "WayfarerPackaging/20261031-182805-0c5b8b53",
        TEMP / "ZGHelmPerfProbe", CLIENT,
        dry_run="--check" in sys.argv,
        extra={**extra,
            "WayfarerRuntime/Public/WayfarerCabinPresentation.h": source / "WayfarerCabinPresentation.h",
            "WayfarerRuntime/Private/WayfarerKestrelHelm.cpp": source / "WayfarerKestrelHelm.cpp",
            "WayfarerRuntime/Private/WayfarerCargoPresentation.cpp": PERF / "WayfarerCargoPresentation.nofloat.cpp",
            "WayfarerRuntime/Private/WayfarerLighting.cpp": source / "WayfarerLighting.cpp",
        })
    print(result["diffProof"]["onlyChangedFiles"], result.get("sha256"))
