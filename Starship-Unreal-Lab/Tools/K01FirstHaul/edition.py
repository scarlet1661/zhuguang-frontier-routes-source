"""Assemble the private first-haul edition with no controller, observer, or player progress."""
from isolate import *
from crossing import iteration
import district, re, subprocess, hashlib
from return_light import KEY,relight
from zipfile import ZipFile, ZIP_DEFLATED

TITLE='逐光：边境航线'
APP='逐光.exe'
DST=LAB/'Builds'/'首趟货运'
CSC=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'

def clean_name(v):
    if not re.fullmatch('[a-z0-9-]+',v):raise ValueError(v)
    return v

def destination(v):
    clean_name(v)
    if iteration(v)>=170:
        if not re.fullmatch(r'crossing[0-9]{3,4}',v):raise ValueError(v)
        if iteration(v)>=215:return LAB/'Builds'/('在边境立足·'+v[8:])
        return LAB/'Builds'/('首趟货运·红隼-'+v[8:])
    if v=='crossing152':return LAB/'Builds'/'首趟货运·远望'
    if v=='crossing157':return LAB/'Builds'/'首趟货运·启航'
    return DST

def matches(v):
    """Only the three telemetry injection sites may differ."""
    if iteration(v)>=170:
        from project59 import proven
        player,probe=proven(v,False),proven(v,True)
    else:player,probe=[load(OUT/(v+suffix)/'inputs.json') for suffix in ['-play','-fixture']]
    assert not player['observer'] and probe['observer']
    per_engine=('template','engine','targetEngine') if iteration(v)>=170 else ('district',)
    for k in ('version','gameSourceHash','returnLight','zones','playerInputs',*per_engine):
        assert player[k]==probe[k],k
    assert player['inputs']==player['playerInputs'] and len(player['inputs'])==488
    assert player['inputs'].keys()==probe['inputs'].keys()
    diff=[k for k,h in player['inputs'].items() if probe['inputs'][k]!=h]
    assert len(diff)==3 and {Path(k).name for k in diff}=={'WayfarerGameRuntime.cpp','WayfarerClientHUD.cpp','WayfarerRuntime.cpp'}
    assert tuple(player['zones'])==ZONES and player['version']==v
    for inp,suffix in ((player,'-play'),(probe,'-fixture')):
        src=OUT/(v+suffix)
        build=load(src/'build.json')
        assert digest(src/build['binary'])==inp['exe']==build['sha256']
    play=OUT/(v+'-play')
    binary=play/load(play/'build.json')['binary']
    b=binary.read_bytes()
    for key in ['FirstHaulTest','FirstHaulObserver','FirstHaulAck']:
        assert key.encode() not in b and key.encode('utf-16-le') not in b
    assert 'WayfarerDesktopProfile'.encode('utf-16-le') in b
    return player,binary,diff

def freeze_server(v,source,files):
    """Save only the actual authority sources next to this candidate's build evidence."""
    from frontier import lan,twin
    root=OUT/(v+'-play')
    target=root/'server-source'
    assert target.resolve()==target and not target.exists()
    with TemporaryDirectory(dir=root,prefix='server-staging-') as td:
        proof=Path(td)/target.name
        proof.mkdir()
        for name in (*lan.server_sources(iteration(v)>=271),*(s+'.py' for s in twin.SERVER)):
            src=source/name
            assert src.resolve()==src and src.is_file()
            data=src.read_bytes()
            assert hashlib.sha256(data).hexdigest()==files['Windows/server/'+name],name
            (proof/name).write_bytes(data)
        proof.rename(target)

def assemble(v):
    DST=destination(v)
    client,exe,diff=matches(v)
    ref=load(OUT/'H86-private.json')
    assert not DST.exists() and DST.resolve()==DST and ref['root']==str(ROOT)
    assert shutil.disk_usage(LAB).free>12*1024**3
    with TemporaryDirectory(prefix='edition-',dir=OUT) as folder:
        pack=Path(folder)/DST.name
        stage=pack/'Windows'
        stage.mkdir(parents=True)
        if iteration(v)>=170:
            import runtime59
            root,items=runtime59.certified(v,client)
            listing=runtime59.materialize(root,items,stage,exe,client['exe'])
            mounts=dict(listing)
        else:
            listing={}
            for k,h in ref['hashes'].items():
                if k==EXE or k.endswith('.pdb') or not (k=='NOTICES.txt' or k.startswith(('Engine/','WayfarerCandidate/'))):continue
                dst=stage/k
                if dst.resolve()!=dst or not dst.is_relative_to(stage) or (ROOT/k).is_symlink():raise ValueError(k)
                if set(k.lower().split('/')) & {'saved','playerdata','logs','crashes','config_backup'}:raise ValueError(k)
                dst.parent.mkdir(exist_ok=True,parents=True)
                if k==KEY:
                    assert digest(ROOT/k)==h
                    dst.write_bytes(relight(ROOT,client['returnLight']))
                    h=digest(dst)
                elif k.startswith(('Engine/','WayfarerCandidate/Content/')):os.link(ROOT/k,dst)
                else:copy_fixed(ROOT/k,dst,h)
                listing[k]=h
            assert KEY in listing and listing[KEY]!=ref['hashes'][KEY]
            copy_fixed(exe,stage/EXE,client['exe'])
            listing[EXE]=client['exe']
            for k,(src,h) in district.additions(v).items():
                assert k not in listing
                os.link(src,stage/k)
                listing[k]=h
            import player_changes
            if iteration(v)>=96:
                required={'WayfarerCandidate/Content/Paks/pakchunk%d-Windows.%s'%(n,kind)
                                                 for n in range(972 if iteration(v)>=166 else 973 if iteration(v)>=161 else 974 if iteration(v)>=147 else 975 if iteration(v)>=140 else 976 if iteration(v)>=137 else
                                                                977 if iteration(v)>=136 else 978 if iteration(v)>=132 else 979 if iteration(v)>=127 else
                                                                980 if iteration(v)>=105 else 981 if iteration(v)>=104 else 983 if iteration(v)>=103 else
                                                                984 if iteration(v)>=99 else 985 if iteration(v)>=97 else 986,996) if n!=984 or iteration(v)<166 for kind in ['pak','utoc','ucas']}
                if iteration(v)>=167:
                    from shipmark import MARK
                    required.add(MARK)
                assert set(client['district'])==required
                assert all(listing[k]==h for k,h in client['district'].items())
            else:
                assert len(client['district'])==(12 if player_changes.uses_lcd(v) else 9)
            mounts={k:listing[k] for k in (*ref['mounted'],*client['district'])}
        verify(stage,listing)
        src=HERE/'Departure.cs'
        from frontier.lan import profile_args
        profiles=iteration(v)==416
        subprocess.run([str(CSC),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
            '/r:System.Windows.Forms.dll','/out:'+str(pack/APP),str(src),*profile_args(profiles)],creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        files={'Windows/'+k:h for k,h in listing.items()}
        files[APP]=digest(pack/APP)
        if iteration(v)>=218:
            from frontier import twin
            files.update(twin.assemble(pack,CSC))
        if iteration(v)>=239:
            from frontier import lan
            files.update(lan.assemble(pack,CSC,client['gameSourceHash'],district=iteration(v)>=271,profiles=profiles))
        assert {p.relative_to(pack).as_posix() for p in pack.rglob('*') if p.is_file()}==set(files)
        assert not DST.exists()
        if iteration(v)>=241:
            freeze_server(v,LAB/'Server',files)
        pack.rename(DST)
    rec=dict(tag=v,root=str(DST),binary=str(DST/APP),launcherSource=digest(src),files=files,mounts=mounts,
              source=client['gameSourceHash'],observerDiff=diff,bytes=sum((DST/k).stat().st_size for k in files))
    store(OUT/(v+'-play')/'installed.json',rec)
    print(TITLE,len(files),rec['bytes'],len(mounts),client['exe'])

def validate(v,test=''):
    DST=destination(v)
    rec=load(OUT/(v+'-play')/'installed.json')
    assert rec['tag']==v and rec['root']==str(DST)
    verify(DST,rec['files'])
    sources=(OUT/(v+'-play')/'server-source') if iteration(v)>=240 else LAB/'Server'
    assert sources.resolve()==sources and sources.is_dir()
    if iteration(v)>=218:
        from frontier import twin
        assert rec['files'][twin.LAUNCHER]==digest(DST/twin.LAUNCHER)
        assert (DST/'Windows/server/local_pilots.py').read_bytes()==twin.shipping_source().encode('utf8')
        for stem in twin.SERVER:
            rel='Windows/server/'+stem+'.py'
            assert rec['files'][rel]==digest(sources/(stem+'.py')),rel
    if iteration(v)>=239:
        from frontier import lan
        if iteration(v)>=271:assert lan.SECTOR_EXE in rec['files']
        lan.validate(DST,rec['files'],rec['source'],sources)
    if test:
        start=load(OUT/'tests'/clean_name(test)/'start.json')
        stop=load(OUT/'tests'/test/'end.json')
        assert stop['exit']==0 and not stop['exception']
        assert start['programme']==rec['source']
        assert set(rec['mounts'])==set(start['mounts'])
        assert [k for k,h in rec['mounts'].items() if start['mounts'][k]!=h]==[EXE]
        print('Equivalent to',test,rec['source'])
    return rec

def compress(v,test):
    DST=destination(v)
    rec=validate(v,test)
    archive=OUT/(v+'-play')/'逐光-首趟货运.zip'
    assert shutil.disk_usage(OUT).free>rec['bytes']*1.1
    if not archive.exists():
        with TemporaryDirectory(dir=archive.parent) as path:
            draft=Path(path)/archive.name
            with ZipFile(draft,'x',compression=ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
                for k in rec['files']:z.write(DST/k,'逐光-首趟货运/'+k)
            draft.rename(archive)
    with ZipFile(archive) as z:
        expected={'逐光-首趟货运/'+k:h for k,h in rec['files'].items()}
        assert len(z.namelist())==len(expected) and set(z.namelist())==set(expected)
        for k,h in expected.items():
            with z.open(k) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,k
    print(archive,archive.stat().st_size,digest(archive))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('verification must be enabled')
    mode,v=sys.argv[1:3]
    clean_name(v)
    if mode=='stage':assemble(v)
    elif mode=='verify':validate(v,sys.argv[3])
    elif mode=='zip':compress(v,sys.argv[3])
    else:raise ValueError(mode)
