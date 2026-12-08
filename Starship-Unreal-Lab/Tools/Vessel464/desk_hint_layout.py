"""Isolated surface-port interaction prompt placement, reusing the MAIN719 desk observer."""
import sys
from pathlib import Path

if __name__=='__main__' and sys.argv[1:] in (['build'],['build-normal']):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release

import desk_shelter as desk
from beacon_distance671 import build

out=desk.out/'hint-layout'
key='WayfarerRuntime/Private/WayfarerClientHUD.cpp'
audit='WayfarerRuntime/Private/WayfarerVessel464Audit.inl'


def prepare(observer):
    source=desk.lab/'Plugins/WayfarerRuntime/Source'
    pinned=Path(desk.read(desk.out.parent/'Mechanisms717/source-and-package-audit.json')['sourceRoot'])
    expected=desk.read(desk.out/'normal/static.json')['sourceHashes'].copy()
    overrides={}
    for name,digest in expected.items():
        if desk.sha(source/name)!=digest:
            assert desk.sha(pinned/name)==digest,name
            overrides[name]=pinned/name
    raw=overrides.get(key,source/key).read_bytes()
    before=b'Root->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Center).Padding(0,140,0,0)[SNew(SBorder)'
    assert raw.count(before)==1
    after=(b'const bool SurfaceWalk=!G.Aboard()&&WFCatalog::IsSurface(G.Flight.State.Dock);\n'
           b'            Root->AddSlot().HAlign(SurfaceWalk?HAlign_Left:HAlign_Center)'
           b'.VAlign(SurfaceWalk?VAlign_Bottom:VAlign_Center)'
           b'.Padding(SurfaceWalk?FMargin(32,0,0,32):FMargin(0,140,0,0))[SNew(SBorder)')
    if b'\r\n' in raw:
        after=after.replace(b'\n',b'\r\n')
    dst=out/'source/WayfarerClientHUD.cpp'
    dst.parent.mkdir(exist_ok=True,parents=True)
    dst.write_bytes(raw.replace(before,after))
    overrides[key]=dst
    if observer:
        overrides[audit]=desk.out/'source/WayfarerVessel464Audit.inl'
        assert desk.sha(overrides[audit])==desk.read(desk.out/'observer/build.json')['sourceHashes'][audit]
    expected.update({k:desk.sha(v) for k,v in overrides.items()})
    return expected,overrides


if __name__=='__main__':
    desk.observe_stop_request()
    cmd=sys.argv[1]
    if cmd in ('prepare','build','build-normal'):
        observer=cmd!='build-normal'
        expected,overrides=prepare(observer)
        folder=out/('observer' if observer else 'normal-build')
        if cmd!='prepare':
            if not (folder/'build.json').exists():
                with desk.reserve('build'):
                    build(folder,719,isolated_sources=overrides)
            assert desk.read(folder/'build.json')['sourceHashes']==expected
    elif cmd in ('720','1080'):
        desk.capture(int(cmd),True,build_dir=out/'observer',dest=out/cmd)
    else:
        raise ValueError(cmd)
