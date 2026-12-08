"""Fixed MAIN174 CPU-only native cook/socket fixture; no live project assets.

Invoked only by Run-Headless.ps1. Fresh ASCII host, normal token, NullRHI,
no source saves, no runtime gameplay module or player data. Retain failures.
"""
from pathlib import Path
import ctypes, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, uuid

LAB = Path(__file__).resolve().parents[1]
ART = LAB.parent/'Starship-Interior/artifacts/gameplay-art'
OLD = ART/'ART-GP-006-hullfix-main171/staging'
FIX = ART/'ART-GP-006-main172-fix/staging'
CLOSE = ART/'ART-GP-006-main173-closeout/staging'
A3 = CLOSE/'ART-GP-006A-haven-r4'
B3 = CLOSE/'ART-GP-006B-haven-ring-r3'
A2 = OLD/'ART-GP-006A-haven-r2'
ENGINE = Path('C:/Program Files/Epic Games/UE_5.8/Engine')
OUT = LAB/'Automation/Evidence/NativeCollision-20261026'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()
def write(p, d): p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
def safe(root, rel):
    p=(root/rel).resolve()
    assert p.is_relative_to(root.resolve()) and p.is_file(), rel
    return p
def verify_package(root):
    rows={}
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        digest, rel=line.split('  ', 1)
        assert rel not in rows and len(digest)==64
        assert sha(safe(root,rel))==digest.lower(), rel
        rows[rel]=digest.lower()
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    assert actual==set(rows)|{'SHA256SUMS.txt'}, sorted(actual-set(rows))
    if (root/'FILELIST.json').exists():
        listed=read(root/'FILELIST.json'); files=listed['files']
        assert len(files)==listed['count']
        assert {r['file'] for r in files}==set(rows)-{'FILELIST.json'}
        for r in files:
            p=safe(root,r['file']); assert sha(p)==r['sha256'].lower() and p.stat().st_size==r['bytes']
    return dict(root=str(root), count=len(rows), hashes=rows)

def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin(), 'Normal Windows token only'
    assert os.environ.get('WAYFARER_COLLISION_FIXED')=='MAIN174', 'Use the fixed headless entry'
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    host=Path(tempfile.gettempdir())/'WayfarerCollisionQA'/stamp
    assert str(host).isascii() and not host.exists()
    evidence=OUT/stamp; evidence.mkdir(parents=True, exist_ok=False)
    host.mkdir(parents=True, exist_ok=False)
    status=dict(host=str(host),evidence=str(evidence),state='preparing',gpu=False,normalToken=True)
    def state(**kwargs): status.update(kwargs); write(evidence/'status.json',status)
    print(json.dumps(status),flush=True)
    try:
        # Whole delivery identity first. No author scripts are executed.
        packages=[verify_package(OLD),verify_package(FIX),verify_package(CLOSE),verify_package(A3),verify_package(B3)]
        write(evidence/'package-integrity.json',packages)
        marker='fbx/SM_AGP006_Haven_Berth07Marker_LOD0.fbx'
        unchanged=[]
        for folder in ('fbx','obj'):
            for p in (A3/folder).glob('*'):
                rel=p.relative_to(A3).as_posix()
                if rel!=marker:
                    assert sha(p)==sha(A2/rel),rel
                    unchanged.append(rel)
        assert sha(A3/'data/collision_proposals.json')==sha(A2/'data/collision_proposals.json')
        sources=[OLD/f'r4-concept/data/proxies_{site}.json' for site in ('haven_city','relay','meadow','mine')]
        sources += [A3/'data/collision_proposals.json',B3/'data/collision_proposals.json']
        hulls=[];counts={}
        for p in sources:
            key=p.relative_to(ART).as_posix(); rows=[r for r in read(p) if r['shape']=='convex'];counts[key]=len(rows)
            for r in rows:
                hulls.append(dict(id=key+'::'+r['id'],pointsSiteM=r['pointsSiteM'],hullFaces=r['hullFaces']))
        assert len(hulls)==181 and len({h['id'] for h in hulls})==181
        part=next(p for p in read(A3/'manifest.json')['parts'] if p['id']=='SM_AGP006_Haven_Berth07Marker')
        # UE strips the conventional SOCKET_ prefix while importing static mesh sockets.
        sockets={k.removeprefix('SOCKET_'):v for k,v in part['sockets'].items()}
        fixture=dict(scope='MAIN174-exact-hulls-and-marker',hulls=hulls,sockets=sockets)
        (host/'Input').mkdir();write(host/'Input/fixture.json',fixture)
        shutil.copy2(A2/marker,host/'Input/marker-before.fbx');shutil.copy2(A3/marker,host/'Input/marker-after.fbx')
        write(evidence/'fixture-identity.json',dict(counts=counts,unchangedMeshes=unchanged,fixtureSha256=sha(host/'Input/fixture.json'),
             beforeSha256=sha(host/'Input/marker-before.fbx'),afterSha256=sha(host/'Input/marker-after.fbx'),
             sourceHashes={str(p):sha(p) for p in sources},socketManifestSha256=sha(A3/'manifest.json')))
        plugin=host/'Plugins/WayfarerCollisionQA'; shutil.copytree(LAB/'Tools/CollisionQA',plugin)
        project=host/'HostProject.uproject'
        write(project,dict(FileVersion=3,Plugins=[dict(Name='WayfarerCollisionQA',Enabled=True)]+[dict(Name=n,Enabled=False) for n in ('UdpMessaging','TcpMessaging','TraceUtilities')]))
        env=os.environ.copy()
        for name in ('uebp_LogFolder','uebp_FinalLogFolder'):env.pop(name,None)
        env.update(WAYFARER_COMMANDLET='1',DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1')
        def run(args,name,timeout):
            state(state=name,command=args)
            with (host/(name+'.stdout.log')).open('wb') as f:
                p=subprocess.Popen(args,cwd=host,env=env,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
                state(pid=p.pid)
                try: code=p.wait(timeout=timeout)
                except BaseException:
                    p.kill();p.wait();raise
            shutil.copy2(host/(name+'.stdout.log'),evidence/(name+'.stdout.log'))
            return code
        dotnet=ENGINE/'Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe'
        build=[str(dotnet),str(ENGINE/'Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll'),'UnrealEditor','Win64','Development',
               '-Project='+str(project),'-Plugin='+str(plugin/'WayfarerCollisionQA.uplugin'),'-NoHotReload','-NoUBTMakefiles','-NoUBA','-NoXGE','-MaxParallelActions=8','-log='+str(host/'build.log')]
        code=run(build,'build',600)
        assert code==0,f'Native fixture build exit {code}'
        command=[str(ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(project),'-run=WayfarerCollisionQA','-nullrhi','-unattended',
                 '-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-notraceserver','-stdout','-FullStdOutLogOutput',
                 '-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-abslog='+str(host/'qa.log')]
        code=run(command,'native-qa',360)
        for name in ('native-collision-result.json','qa.log','build.log'):
            if (host/name).exists():shutil.copy2(host/name,evidence/name)
        if (host/'native-collision-result.json').exists():
            result=read(host/'native-collision-result.json');state(nativePassed=result['passed'])
        state(state='completed',exitCode=code)
        return code
    except BaseException as ex:
        state(state='failed',error=str(ex));raise

if __name__=='__main__':sys.exit(main())
