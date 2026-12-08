"""Select the photographed K-01 exterior stack and its ordinary runtime over MAIN826."""
from pathlib import Path
from hashlib import sha256
import json

EV = Path('Automation/Evidence')
OUT = EV/'K01Release1000'
BASE = EV/'K01Breakfast826/normal'
SOURCE = Path('Plugins/WayfarerRuntime/Source')
MOUNT = EV/'K01PlainOuterFrame998/assets/b0133de24184/mounted'
BUNDLE = '56e1c08299be0de9fc65270ac5d9d9ea4862d6a08bc1222e2e337bfb7bf2900b'
SELECTION = (OUT/'production-selection.json').as_posix()
PSO = 'WayfarerCandidate/Content/PipelineCaches/Windows/WayfarerCandidate_PCD3D_SM6.stable.upipelinecache'
PSO_SHA = '75c766ef3f7161256de9498e96320a7e71ac4591be79d109dc84d62542cc2e75'
PATCH_SHA = 'f3dd3d183ccc66c7ce8d985326a7a3b558029f3f3bc7d132cadef4d1e7c1ab1f'
AUDIT = {'WayfarerAssets382Audit.inl', 'WayfarerPackageAudit.cpp'}

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def digest(path):
    with path.open('rb') as f:
        import hashlib
        return hashlib.file_digest(f,'sha256').hexdigest()

def release_files(root, *, expected=BUNDLE):
    folder=root/MOUNT
    assert digest(folder/'files.json')==expected
    files=read(folder/'files.json')
    old=read(root/BASE/'installed.json')['hashes']
    result={}
    for name,h in files.items():
        p=Path(name)
        assert p.name==name and p.suffix in {'.pak','.ucas','.utoc'}
        key='WayfarerCandidate/Content/Paks/'+name
        if key in old:
            assert old[key]==h
        else:
            result[key]=(folder/name,h)
    assert len(files)==504 and len(result)==489
    groups={}
    for key in result:
        p=Path(key)
        groups.setdefault(p.stem,set()).add(p.suffix)
    assert len(groups)==163 and all(s=={'.pak','.ucas','.utoc'} for s in groups.values())
    pso=root/OUT/'cache'/PSO
    assert digest(pso)==PSO_SHA and PSO not in old
    result[PSO]=(pso,PSO_SHA)
    return result

def prepare_runtime(root):
    old=read(root/BASE/'static.json')['sourceHashes']
    tested=read(root/EV/'K01LiftDeck965/observer/build.json')['sourceHashes']
    archives=read(root/EV/'VesselSwitch821/normal/acceptance-plan.json')['options']['baseline_sources']
    dirs=list((root/EV).glob('K01*/observer'))
    pins={}
    want=old.copy()
    for name,h in tested.items():
        leaf=Path(name).name
        if h==old.get(name) or leaf in AUDIT:
            src=root/SOURCE/name
            if not src.is_file() or digest(src)!=old[name]:
                pins[name]=root/archives[name]
                assert digest(pins[name])==old[name]
            continue
        src=next((p for p in [root/SOURCE/name,*(d/leaf for d in dirs)] if p.is_file() and digest(p)==h),None)
        if src is None:
            raise ValueError('Missing reviewed runtime input '+name)
        data=src.read_bytes()
        if leaf=='WayfarerCargoPresentation.cpp':
            start=data.index(b'    if(Bay.Units==8 && FParse::Param(')
            end=data.index(b'    return Root;',start)
            assert b'WideFreight964' in data[start:end] and data[start:end].rstrip().endswith(b'}')
            data=data[:start]+data[end:]
        dest=root/OUT/'runtime'/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            dest.write_bytes(data)
        assert dest.read_bytes()==data
        pins[name]=dest
        want[name]=sha256(data).hexdigest()
    assert len([k for k in want if old.get(k)!=want[k]])==19 and old.keys()<=want.keys()
    return pins,want

def merge_performance(root,pins,want):
    import tempfile,subprocess,re,shutil
    delivery=root.parent/'交付包/Antigravity-逐光美术'
    patch=delivery/'59-启动优化适配当前工程/0001-lab-cabin-scan-and-vessel-single-parse.patch'
    assert digest(patch)==PATCH_SHA
    paths=re.findall(r'^diff --git a/(.*?) b/',patch.read_text('utf-8-sig'),re.M)
    assert len(set(paths))==len(paths)==12
    with tempfile.TemporaryDirectory() as tmp:
        for name in paths:
            key=Path(name).relative_to(SOURCE).as_posix()
            src=pins.get(key,root/SOURCE/key)
            assert digest(src)==want[key]
            target=Path(tmp)/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,target)
        subprocess.run(['git','apply','--whitespace=nowarn',str(patch)],cwd=tmp,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
        for name in paths:
            key=Path(name).relative_to(SOURCE).as_posix()
            dest=root/OUT/'combined-runtime'/key
            dest.parent.mkdir(parents=True,exist_ok=True)
            if not dest.exists():
                shutil.copyfile(Path(tmp)/name,dest)
            assert digest(dest)==digest(Path(tmp)/name)
            pins[key]=dest
            want[key]=digest(dest)
    pso=delivery/'K01-换船首显完整PSO缓存优化/bundled-pso-cache'/PSO
    assert digest(pso)==PSO_SHA
    dest=root/OUT/'cache'/PSO
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        shutil.copyfile(pso,dest)
    assert digest(dest)==PSO_SHA

def compile_release(root):
    import sys,os,shutil
    sys.path.insert(0,str(root/'Tools'))
    from VesselSwitch821.candidate import use_host_shell,background_scope,game,observe
    from Build516.benchmark import H
    from RockStation613.beacon_distance671 import build
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    pins,want=prepare_runtime(root)
    merge_performance(root,pins,want)
    out=root/OUT
    pin_paths={k:v.relative_to(root).as_posix() for k,v in sorted(pins.items())}
    record=dict(baselineVersion=826,bundleSHA256=BUNDLE,sourcePaths=pin_paths,sourceHashes=want,performancePatchSHA256=PATCH_SHA,psoSHA256=PSO_SHA)
    if (root/SELECTION).is_file():
        assert read(root/SELECTION)==record
    else:
        game.write(root/SELECTION,record)
    directory=out/'ordinary-combined'
    if not (directory/'build.json').exists():
        with background_scope(out,task='MAIN1000 ordinary Shipping build'),observe.exterior.reserve('build'):
            game.guard.idle(H)
            build(directory,809,isolated_sources=pins,include_symbols=True)
    proof=read(directory/'build.json')
    assert proof['sourceHashes']==want and proof['hostRestored'] and digest(directory/proof['binary'])==proof['sha256']
    print(proof['sha256'],flush=True)

if __name__=='__main__':
    compile_release(Path(__file__).resolve().parents[2])
