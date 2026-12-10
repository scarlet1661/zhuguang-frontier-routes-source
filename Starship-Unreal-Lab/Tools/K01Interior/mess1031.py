"""Keep the shipped sources frozen; generate the private 1031 overlays at build time."""
import shutil

def stage(here,out,source,cpp,dest=None):
    dest=dest or out/"client"/"runtime"
    dest.mkdir(exist_ok=True)
    for name in ("WayfarerLighting.cpp","WayfarerKestrelHelm.cpp","HelmInstallAudit.inl"):
        shutil.copyfile(source/name,dest/name)
    h="WayfarerCabinPresentation.h"
    s=(source/h).read_text(encoding="utf8")
    for key,add in (("class SWayfarerDevice226;","class SK01Mess1031;\n"),
                    ("    TWeakObjectPtr<UWidgetComponent> LockerDisplay;","    TWeakObjectPtr<UWidgetComponent> MessGlass;\n    TSharedPtr<SK01Mess1031> MessPanel;\n")):
        assert s.count(key)==1
        s=s.replace(key,add+key)
    (dest/h).write_text(s,encoding="utf8")
    widget,apply=(here/"mess_display.inl").read_text(encoding="utf8").split("// INSERT AT DEVICE UPDATE")
    s=cpp.read_text(encoding="utf8")
    for key,add in (("using namespace WFData;",widget),("    DeviceClock+=",apply)):
        assert s.count(key)==1
        s=s.replace(key,add+key)
    cpp.write_text(s,encoding="utf8")
    # Reject malformed bindings before retiring or mounting anything in a compartment.
    path=dest/"WayfarerKestrelHelm.cpp"
    body=path.read_text()
    anchor="            Meshes.Add(Mesh);"
    assert body.count(anchor)==1
    body=body.replace(anchor,(here/"preflight1031.inl").read_text()+anchor)
    path.write_text(body,encoding="utf8")
    body=cpp.read_text()
    assert body.count("const bool BayOnBoard=")==1
    body=body.replace("const bool BayOnBoard=","const bool BayOnBoard=!Game.Cargo.Visible[Bind.Slot].Upper && ")
    body=body.replace("const bool bFore=Case.Position.Z>0.f;", "if(Case.Position.Z==0.f)continue;const bool bFore=Case.Position.Z>0.f;")
    cpp.write_text(body,encoding="utf8")
    # Optional single-bay fixtures; commercial cases still come from the real Profile.
    path=dest/"HelmInstallAudit.inl"
    body=path.read_text()
    assert body.count("const int32 Fill[5]={8,6,0,4,0};")==1
    body=body.replace('auto Ledger=Clone(SyntheticHold);','const int32 Single=D->HasField(TEXT("singleBay"))?FMath::Clamp(WFData::I(D,"singleBay"),0,8):-1;auto Ledger=Clone(SyntheticHold);')
    body=body.replace('?18:0);','?(Single>=0?Single:18):0);')
    body=body.replace("const int32 Fill[5]={8,6,0,4,0};","const int32 Fill[5]={Single>=0?Single:8,Single>=0?0:6,0,Single>=0?0:4,0};")
    path.write_text(body,encoding='utf8')
    return dest
