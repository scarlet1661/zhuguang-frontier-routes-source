"""Retire owned FirstHaul measurement binaries, obsolete captures and superseded staging only.

All deletions are receipt and hash constrained. Never walk a live install to
delete files. Active, referenced and unresolved tests are excluded. Keep the
build inputs, ledgers, audit evidence and the playable and fallback editions.
"""
import sys, stat, re, hashlib, shutil, ctypes
from pathlib import Path
from isolate import OUT, LAB, HERE, EXE, digest, load, store
from swap_edition import inventory, private_root, APP, DST

CURRENT='crossing123'
SUFFIX='-fixture'
FOLDER=OUT/'tests'
HISTORY=OUT/(CURRENT+'-play')
BINARY=Path(EXE).name
keep=set('tour1 through9 path5 cochain4 original pasture16 level123 passage36 passage41 passage42 passage64 market47 market64 pilot114 silent114 full116b full117 full118 full119 passage120'.split())

def pinned():
    texts=[p.read_text('utf-8') for p in HERE.glob('*.py')]
    texts.extend(p.read_text('utf-8') for p in [LAB/'Docs/开发交接/当前.md',LAB/'Docs/美术资源与优化清单.md',LAB.parent/'Starship-Interior/docs/并行开发.md'] if p.is_file())
    keep.update(re.findall(r"""(?:\btests[/\\]|['"]tests['"]\s*/\s*['"])([a-z0-9_-]+)""",'\n'.join(texts)))
    for f in (OUT/'review').rglob('*.json'):
        if f.stat().st_size<3000000:
            # Preserve original frames behind player-facing boards.
            src=f.read_text('utf8').replace('\\\\','/')
            keep.update(re.findall(r"""(?:/tests/|"run":\s*")([a-z0-9_-]+)""",src))
    for f in (LAB/'Automation/WorkRelay/issued').glob('*FIRSTHAUL*json'):
        s=f.read_text('utf8').replace('\\\\','/')
        keep.update(re.findall(r'/tests/([a-z0-9_-]+)',s))
    lines='\n'.join(texts)
    keep.update(re.findall(r"""['"]([a-z_-]+[0-9]+(?:[a-z]|-[0-9])?)['"]""",lines))
    return keep

def own(p):
    if not p.is_absolute() or not p.is_relative_to(OUT) or p==OUT or p.resolve(strict=True)!=p:
        raise RuntimeError(str(p))
    info=p.lstat()
    if (info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT or not stat.S_ISREG(info.st_mode)
            or any(q.is_symlink() or q.is_junction() for q in p.parents if q.is_relative_to(OUT))):
        raise ValueError('not a private regular file '+str(p))
    return info

def eligible_media():
    private_root(FOLDER)
    pinned()
    # Individual frames compared by the desktop artist travel with the review
    # ticket. Do not retire them when another movie supersedes their session.
    reviewed = set()
    for job in (LAB/'Automation/WorkRelay/desktop/jobs').glob('*FIRSTHAUL*REVIEW*.json'):
        for name in load(job).get('images', {}):
            reviewed.add(LAB.parent / name)
    for d in FOLDER.iterdir():
        if not d.is_dir() or d.name in keep or not re.fullmatch(r'[a-z0-9_-]+',d.name):continue
        private_root(d)
        if not all((d/f).is_file() for f in ('start.json','end.json','events.json')):continue
        a,b=load(d/'start.json'),load(d/'end.json')
        if a.get('screenCaptured') is not False or a.get('osInput') is not False or b.get('exit')!=0 or b.get('exception') or not b.get('normalWindowChecks'):continue
        if a.get('programme')==load(OUT/(CURRENT+SUFFIX)/'inputs.json')['gameSourceHash']:continue
        if Path(a['user']).parent!=OUT/'profiles' or '-RenderOffScreen' not in a.get('args',[]):continue
        events=load(d/'events.json')
        # Older multi-leg tests sometimes use a name twice. Preserve the
        # entire run if provenance cannot be derived from a unique key.
        keys=[e['photo'].casefold() for e in events if e.get('photo')]
        if len(set(keys))!=len(keys):continue
        for e in events:
            k=e.get('photo')
            if k and re.fullmatch(r'[a-zA-Z0-9_-]+',k) and e.get('hash'):
                path=d/(k+'.png')
                if path.exists() and path not in reviewed:yield 'image',path,e['hash']
        path=d/'continuous.mp4'
        if path.exists() and (d/'capture.json').is_file():
            cap=load(d/'capture.json')
            if cap.get('sha256') and b.get('videoFrames')==cap.get('source') and cap['source']>0:
                yield 'movie',path,cap['sha256']

def eligible_bins():
    # Test-only executables are self-contained builds. No dependencies are removed.
    for d in OUT.glob('*'+SUFFIX):
        if d.name in [CURRENT+SUFFIX,'meter123-fixture','original-fixture','orbit67-fixture']:continue
        if not re.fullmatch(r'[a-z][a-z0-9_-]+-fixture',d.name):continue
        private_root(d)
        if not all((d/f).is_file() for f in ['inputs.json','build.json',BINARY]):continue
        a,b=load(d/'inputs.json'),load(d/'build.json')
        if a.get('observer') is not True or a.get('version','')+SUFFIX!=d.name or b.get('binary')!=BINARY:continue
        if a.get('exe')==b.get('sha256') and b.get('forbiddenPathGuardPassed'):
            yield 'test-exe',d/BINARY,b['sha256']

def packages():
    for tag in ('promenade36','bridge42'):
        slot=OUT/(tag+'-play')
        base=slot/'staged-private'
        if not base.exists():continue
        private_root(slot)
        old=load(slot/'installed.json')
        if old['tag']!=tag or Path(old['root'])!=DST or Path(old['binary'])!=DST/APP:
            raise RuntimeError(tag)
        inventory(base,old,strict=False)
        for k,h in old['files'].items():yield 'retired-install',base/k,h

def cold():
    evidence=HISTORY/'drive.json'
    if not evidence.exists():return
    for item in load(evidence):
        p=Path(item['file'])
        if p not in (HISTORY/'逐光-首趟货运.zip',OUT/'首趟货运-红隼与三港美术原件.zip'):continue
        if not p.is_file():continue
        if (item['ok'] and item['shared'] is False and item['id'] and p.stat().st_size==item['bytes']
                and p.name.endswith('.zip')):
            with p.open('rb') as f:
                if hashlib.file_digest(f,'md5').hexdigest()!=item['md5']:raise ValueError(p.name)
            yield 'archive',p,item['sha256']

def fresh(p):
    st=own(p)
    return [str(st.st_dev),str(st.st_ino),st.st_size,st.st_mtime_ns,st.st_nlink]

def manifest(groups):
    roots=[OUT, FOLDER, HISTORY]
    for p in roots:private_root(p)
    assert (OUT==LAB/'Automation/Evidence/K01FirstHaul' and
            HERE==LAB/'Tools/K01FirstHaul' and LAB==Path.cwd().resolve())
    paths={}
    for key in groups:
        for kind,path,h in {'captures':eligible_media,'binaries':eligible_bins,
                            'installs':packages,'archives':cold}[key]():
            sig=fresh(path)
            if not re.fullmatch('[0-9a-f]{64}',h):raise ValueError(path)
            rel=path.relative_to(OUT).as_posix()
            if rel in paths:
                assert paths[rel]['sha256']==h
            paths[rel]=dict(sha256=h,kind=kind,signature=sig)
    return dict(sorted(paths.items()))

def physical(p):
    api=ctypes.WinDLL('kernel32',use_last_error=True).GetCompressedFileSizeW
    api.restype=ctypes.c_uint32
    api.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_uint32)]
    high=ctypes.c_uint32()
    lo=api(str(p),ctypes.byref(high))
    if lo==4294967295 and ctypes.get_last_error():raise ctypes.WinError()
    return (high.value<<32)+lo

def retire(groups,mode):
    assert mode in ['preview','apply'] and groups in ('captures,binaries','installs,archives')
    record=HISTORY/('tidy-'+groups.split(',')[0]+'.json')
    todo=manifest(groups.split(','))
    print('candidate set',len(todo),'links; private source and profile paths excluded',flush=True)
    if mode=='preview':
        verified={}
        for k,row in todo.items():
            p=OUT/k
            if digest(p)!=row['sha256'] or fresh(p)!=row['signature']:
                raise RuntimeError('unrecognised or changed file '+k)
            verified[k]={**row,'bytes':physical(p)}
        summary={}
        for k,row in verified.items():
            t=summary.setdefault(row['kind'],dict(links=0,bytes=0))
            t['links']+=1
            if row['signature'][-1]==1:t['bytes']+=row['bytes']
        store(record,dict(summary=summary,checked=verified))
        print('one-link allocation, bytes',summary);return

    audited=load(record)
    verified=audited['checked']
    if set(todo)!=set(verified) or any(todo[k] != {key:x[key] for key in todo[k]} for k,x in verified.items()):
        raise RuntimeError('preview changed')
    if not all((HISTORY/f).exists() for f in ('installed.json','acceptance.json')):raise RuntimeError('staging incomplete')
    # The freshly validated playable folder plus its active records stay entirely outside the allowed set.
    rec=load(HISTORY/'installed.json')
    assert rec['tag']==CURRENT and rec['source']==load(OUT/(CURRENT+SUFFIX)/'inputs.json')['gameSourceHash']
    assert Path(rec['root'])==DST and (DST/APP).is_file() and digest(DST/APP)==rec['files'][APP]
    before=shutil.disk_usage(OUT).free
    removed=allocation=0
    lastlinks={}
    for k,row in verified.items():
        path=OUT/k
        sig=fresh(path)
        key=tuple(sig[:2])
        original=row['signature']
        if sig[:-1]!=original[:-1] or sig[-1]!=original[-1]-lastlinks.get(key,0):
            raise RuntimeError('identity changed '+k)
        if digest(path)!=row['sha256'] or fresh(path)!=sig:
            raise RuntimeError('data changed '+k)
        path.unlink()
        lastlinks[key]=lastlinks.get(key,0)+1
        if sig[-1]==1:allocation+=row['bytes']
        removed+=1
    # Remove empty programme dirs from exactly two old, inventoried candidates.
    if 'installs' in groups:
        for tag in ('promenade36','bridge42'):
            root=OUT/(tag+'-play')/'staged-private'
            if not root.exists():continue
            private_root(root)
            for d,dirs,files in root.walk(top_down=False,follow_symlinks=False):
                private_root(d)
                d.rmdir()
    free=shutil.disk_usage(OUT).free
    result=dict(before=before,after=free,delta=free-before,netBytes=allocation,removed=removed)
    store(record.with_suffix('.finished.json'),result)
    print(result)

if __name__=='__main__':
    if not __debug__:raise RuntimeError('strict checks required')
    retire(*sys.argv[1:3])
