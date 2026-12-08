"""Isolate the Qinghe-only service desk with the installed port materials and sockets."""
import os
import shutil
import sys
import ctypes
import json
import tempfile
import uuid
from pathlib import Path

if __name__=='__main__' and sys.argv[1:] in (['build'],['build-close']):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'RockStation613'))
from candidate_review import game,observe_stop_request
from Workflow.resource_budget import reserve

lab=game.lab
out=lab/'Automation/Evidence/DeskShelter719'
art=lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-005-desk-shelter-main718'
package=art/'candidate-desk-shelter-p0'
read,write,sha=game.read,game.write,game.digest
base=lab/'Automation/Evidence/Mechanisms718/normal-r1'


def native():
    out.mkdir(exist_ok=True)
    manifest=package/'SHA256SUMS.txt'
    record=read(art/'handoff-main718-desk-shelter.json')['deliver']
    assert sha(manifest)==record['sha256sums']
    checked={manifest}
    for line in manifest.read_text('utf-8-sig').splitlines():
        digest,name=line.split(maxsplit=1)
        p=(package/name).resolve()
        assert p.is_relative_to(package) and p not in checked and sha(p)==digest,name
        checked.add(p)
    assert len(checked)==record['files'] and checked==set(p for p in package.rglob('*') if p.is_file())
    snap='c03-surface-arrival.png'
    assert sha(base/'shipping/720'/snap)==sha(package/'views/c03-surface-arrival_before_720.png')
    game.guard.idle(game.host)
    agri=lab/'Content/Wayfarer/Runtime/SurfacePorts162/AGP005'
    for p in [agri/'Meshes/SM_AGP005_ServiceDesk.uasset',*(agri/'Materials').glob('*.uasset')]:
        dest=game.host/p.relative_to(lab)
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists():shutil.copyfile(p,dest)
        assert sha(dest)==sha(p)
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                '-script='+str(Path(__file__).with_name('desk_native.py')),*game.guard.FLAGS],game.host,phase,out,
                dict(os.environ,WF496_LAB=str(lab),WF496_OUT=str(out),WF496_PHASE=phase,WAYFARER_COMMANDLET='1'))
    a=read(out/'reopen.json')
    assert a==read(out/'create.json') and a['simpleCollision']==0
    write(out/'asset.json',dict(asset=a['asset'],meshInput=sha(package/'fbx/SM_AGP005_ServiceDeskShelter.fbx')))


def cook():
    asset=read(out/'asset.json')['asset']
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'DeskShelter719Cook',assets_only=True)

def build_candidate(close=False):
    from beacon_distance671 import build
    hashes=read(base/'static.json')['sourceHashes']
    pinned=Path(read(out.parent/'Mechanisms717/source-and-package-audit.json')['sourceRoot'])
    source=lab/'Plugins/WayfarerRuntime/Source'
    overrides={}
    for name,digest in hashes.items():
        if sha(source/name)!=digest:
            assert sha(pinned/name)==digest,name
            overrides[name]=pinned/name
    key='WayfarerRuntime/Private/WayfarerSurfaceArt.cpp'
    text=overrides.get(key,source/key).read_text('utf8')
    old='FString MeshPath(int P,int N){return FString::Printf'
    assert text.count(old)==1
    asset=read(out/'asset.json')['asset']
    qualified=asset+'.'+asset.rsplit('/',1)[1]
    staged=out/'source/WayfarerSurfaceArt.cpp'
    staged.parent.mkdir(exist_ok=True)
    staged.write_bytes(text.replace(old,'FString MeshPath(int P,int N){\n    if(P==0 && N==5)return TEXT("'+qualified+'");\n    return FString::Printf').encode('utf8'))
    overrides[key]=staged
    expected=hashes|{key:sha(staged)}
    build_dir=out/('observer' if close else 'build')
    if close:
        audit='WayfarerRuntime/Private/WayfarerVessel464Audit.inl'
        audit_text=overrides.get(audit,source/audit).read_text('utf8')
        anchor='return Fail(TEXT("landed C03 and carried water survive independent reopen"));'
        end='    if(Stage==12)'
        assert audit_text.count(anchor)==audit_text.count(end)==1
        audit_text=audit_text.replace(anchor,anchor+'''
            if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDesk719"))){
                FVector Point,Normal;
                if(!R.Stations->SurfaceServicePoint(TEXT("agri_surface"),Point,Normal))return Fail(TEXT("missing desk"));
                G.ClosePanel();Pilot.SetExternal(false);G.External=false;
                Pilot.SetActorLocation(Point+Normal*133-FVector(0,0,175-92),false,nullptr,ETeleportType::TeleportPhysics);
                Pilot.Camera->bUsePawnControlRotation=true;
                auto Facing=(Point-Pilot.Camera->GetComponentLocation()).Rotation();
                PC->SetControlRotation(Facing);Pilot.Camera->SetWorldRotation(Facing);SyncView();R.RefreshInput();
                Capture(TEXT("qinghe-desk-service"),13);return {};
            }''').replace(end,'''    if(Stage==14){
        if(R.InteractionTarget()!=TEXT("surface_service"))return Fail(TEXT("normal service point must be actionable at eye height"));
        R.Interact();
        return End(Pilot.External && G.External && !G.Aboard());
    }
'''+end)
        observer=staged.with_name('WayfarerVessel464Audit.inl')
        observer.write_bytes(audit_text.encode('utf8'))
        overrides[audit]=observer
        expected[audit]=sha(observer)
    if not (build_dir/'build.json').exists():
        with reserve('build'):
            build(build_dir,718,isolated_sources=overrides)
    assert read(build_dir/'build.json')['sourceHashes']==expected

def encoded_checkpoint(state):
    dll=game.engine.parent/'DotNET/UnrealBuildTool/runtimes/win-x64/native/blake3_dotnet.dll'
    hash_bytes=ctypes.CDLL(str(dll)).blake3_hash
    hash_bytes.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
    hash_bytes.restype=None
    def checksum(payload):
        raw=payload.encode('utf8')
        result=ctypes.create_string_buffer(32)
        hash_bytes(raw,len(raw),result)
        return result.raw.hex()
    prior=read(out.parent/'Vessel464/terminal-r3/shipping/720/campaign-unreal.json')
    assert checksum(prior['payload'])==prior['blake3']
    assert state['state_schema']==20
    payload=json.dumps(state,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    return dict(engine='unreal',version=29,payload=payload,blake3=checksum(payload))

def capture(height,close=False,*,build_dir=None,dest=None,desk_switch=True):
    static=read(base/'static.json')
    build_dir=build_dir or out/('observer' if close else 'build')
    build=read(build_dir/'build.json')
    binary=build_dir/build['binary']
    assert build['hostRestored'] and sha(binary)==build['sha256']
    dest=dest or out/('close' if close else 'shipping')/str(height)
    dest.mkdir(exist_ok=True,parents=True)
    reference=base/'shipping'/str(height)
    state=read(reference/'phase-125.json')['presentationMetrics']['finalState']
    assert state==read(reference/'phase-126.json')['presentationMetrics']['loadedState']
    phase=127 if close else 126
    if close:state=read(out/'shipping'/str(height)/'phase-126.json')['presentationMetrics']['finalState']
    with tempfile.TemporaryDirectory(dir=lab/'Builds',prefix='QingheDesk719-audit-') as temp:
        clone=Path(temp)
        for name,wanted in static['hashes'].items():
            rel=Path(name)
            assert not rel.is_absolute() and '..' not in rel.parts and not {'saved','userdata','playerdata'}&{x.lower() for x in rel.parts}
            if len(rel.parts)==1:continue
            dst=clone/rel
            dst.parent.mkdir(exist_ok=True,parents=True)
            if rel==game.exe:
                shutil.copyfile(binary,dst)
            else:
                src=Path(static['root'])/rel
                assert sha(src)==wanted,name
                os.link(src,dst)
        for name,wanted in read(out/'bundle/files.json').items():
            src=out/'bundle'/name
            assert sha(src)==wanted
            os.link(src,clone/'WayfarerCandidate/Content/Paks'/('DeskShelter719_6_P'+src.suffix))
        key=uuid.uuid4().hex
        fixture=clone/'WayfarerCandidate/Automation/Verification'/('save_package_'+key)
        user=fixture/'UserData'
        cfg=user/'Saved/Config/Windows'
        cfg.mkdir(parents=True)
        (cfg/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
        write(fixture/'campaign-unreal.json',encoded_checkpoint(state))
        args=[str(clone/game.exe),'-WayfarerPackageAudit','-WayfarerVessel464',f'-WayfarerAuditPhase={phase}','-WayfarerAuditId='+key,
              '-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={height*16//9}',f'-ResY={height}',
              '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver']
        if close and desk_switch:args.append('-WayfarerDesk719')
        game.run_tool(args,clone,'landing',dest)
        d=read(fixture/f'phase-{phase}.json')
        write(dest/f'phase-{phase}.json',d)
        m=d['presentationMetrics']
        assert d['passed'] and d['actualPackagedClient'] and not any(d[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
        assert m['loadedState']==state and m['passed'] and m['flightHandoff'] and m['finalState']['flight']['dock']=='agri_surface'
        safe=read(dest/'landing-safety.json')
        assert safe['samples']>0 and safe['windows']==safe['endpoints']==safe['exitCode']==0
        if close and not desk_switch:
            assert m['normalEntry'] and not m['samples'] and not (fixture/'qinghe-desk-service.png').exists()
            write(dest/'capture.json',dict(binarySHA=sha(binary),ordinaryReopenWithoutProbe=True))
            return
        shot='qinghe-desk-service.png' if close else 'c03-surface-arrival.png'
        shutil.copyfile(fixture/shot,dest/shot)
        write(dest/'capture.json',dict(binarySHA=sha(binary),baselineSHA=None if close else sha(reference/shot),frameSHA=sha(dest/shot),phase=phase,height=height))


if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1]
    if action in ('720','1080'):capture(int(action))
    elif action=='close':capture(720,True)
    elif action=='build-close':build_candidate(True)
    else:{'native':native,'cook':cook,'build':build_candidate}[action]()
