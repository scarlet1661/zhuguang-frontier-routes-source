"""Stage one isolated playable tree from the signed-off R34 list and the exact H86 mounts."""
import hashlib, json, os, shutil, sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
OUT=LAB/'Automation/Evidence/K01FirstHaul'
INT=OUT.with_name('K01Interior1032')
NATIVE=OUT.with_name('IntegratedDeparture')/'normal-r34'
HAB='H08R3DHab14F18K19B22C21C22DEF23E24B25AB47CD48B3R50A52A53B54A55B57A58A62F64B65A66A67B68A69A69B70C71A72A73D74B79B78A81A83A84B85A86A'
ZONES=('M02R2',HAB,'C02')
BASE_CLIENT=INT/'client1086'
ROOT=LAB/'Builds/K01-FirstHaul/Windows'
EXE='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
def digest(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def load(f):return json.loads(f.read_bytes())
def store(f,d):
    f.parent.mkdir(exist_ok=True,parents=True)
    temp=f.with_suffix(f.suffix+'.part')
    temp.write_text(json.dumps(d,ensure_ascii=False,indent=1)+'\n','utf-8')
    temp.replace(f)
def attested(tag='field82g'):
    frames=INT/('-'.join([tag,*ZONES]))/'haven/1080'
    check=load(frames/'mounted.json')
    assert check['before']==check['after'] and len(check['before'])==17
    assert load(frames/'verified.json')['passed']
    return check['before']
def verify(root,hashes):
    invalid=[p for p,h in hashes.items() if not (root/p).is_file() or digest(root/p)!=h]
    if invalid:raise RuntimeError('Programme mismatch: '+str(invalid[:5]))
def copy_fixed(src,dst,h):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():
        shutil.copyfile(src,dst)
    if digest(dst)!=h or dst.samefile(src):raise ValueError(dst.name)
def stage():
    # A single game root can be reused across rehearsals. -UserDir always points outside it.
    if not __debug__:raise RuntimeError('Keep verification enabled')
    os.environ.update({
    "K01_ROUND": "1032",
    "K01_APPLIANCE": "1",
    "K01_CABINET": "1",
    "K01_LIGHTLAB": "1",
    "K01_LIGHT_PROFILE": "D",
    "K01_DAMPED": "1",
    "K01_SWAY": "1",
    "K01_PLEATS": "1",
    "K01_MESS_SEAT": "1",
    "K01_FABRIC_TORSION": "B",
    "K01_MOVING_PERF": "1",
    "K01_LIGHT_SOURCE_PROBE": "1",
    "K01_RECESSED_FIXTURE": "1",
    "K01_DIFFUSE_RETURN": "cove82g",
    "K01_LOCAL_KEYS": "1",
    "K01_TOUR_PROBE": "1",
    "K01_HUMAN_REACH": "1",
    "K01_LEAF_INSET": "1",
    "K01_PORTLIGHT": "1",
    "K01_KEYWELL": "1"
})
    sys.path.insert(0,str(HERE.parent/'K01Interior'))
    from capture import mount, FLIGHT, CLIENT
    assert CLIENT==BASE_CLIENT
    spec=load(NATIVE/'static.json')
    source=Path(spec['root'])
    assert source!=ROOT and source.name=='Windows' and source.parent.name=='Wayfarer-Playable-1025'
    assert ROOT.resolve()==ROOT and len(spec['hashes'])==842
    mounts=attested()
    build=load(BASE_CLIENT/'build.json')
    assert build['sha256']==mounts[EXE]==digest((BASE_CLIENT/build['binary']))
    expected=dict(spec['hashes'])
    assert set(mounts).intersection(expected)=={EXE,FLIGHT,*[k for k in mounts if 'K01HelmNative_999_P.' in k]}
    assert all(mounts[k]==expected[k] for k in mounts if k in expected and k!=EXE)
    ROOT.mkdir(exist_ok=True,parents=True)
    if shutil.disk_usage(ROOT).free<7*1024**3:raise OSError('Need 7 GiB free to stage')
    for k,h in expected.items():
        if (ROOT/k).resolve()!=ROOT/k or '..' in Path(k).parts or Path(k).is_absolute() or 'playerdata' in k.lower() or '/saved/' in k.lower():raise ValueError(k)
        if k==EXE:continue
        copy_fixed(source/k,ROOT/k,h)
    copy_fixed((BASE_CLIENT/build['binary']),ROOT/EXE,mounts[EXE])
    with TemporaryDirectory(dir=OUT,prefix='pack-read-') as temp:
        scratch=Path(temp)
        (scratch/'WayfarerCandidate/Content/Paks').mkdir(parents=True)
        (scratch/FLIGHT).parent.mkdir(parents=True)
        payload={}
        for zone in ZONES:payload.update(mount(scratch,zone,load(ROOT/FLIGHT)['anchorOrigin'],'cove82g'))
        assert payload=={k:h for k,h in mounts.items() if k not in expected}
        for k,h in payload.items():copy_fixed(scratch/k,ROOT/k,h)
    expected.update(mounts)
    verify(ROOT,expected)
    assert len(expected)==854 and not {q.relative_to(ROOT).as_posix() for q in ROOT.rglob('*') if q.is_file()}-expected.keys()
    store(OUT/'H86-private.json',dict(root=str(ROOT),source=str(source),client=build['sha256'],zones=ZONES,hashes=expected,mounted=mounts,bytes=sum((ROOT/p).stat().st_size for p in expected)))
    print('Verified',len(expected),'files. No launch or user data copied.')
if __name__=='__main__':stage()
