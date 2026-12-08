"""Build the public ZIP from an accepted normal release receipt. Keep its symbols locally."""
import argparse
import ctypes as C
import importlib.util
import os
import sys
import tempfile
import zipfile
from ctypes import wintypes as W
from pathlib import Path
from builds import BUILDS, EV, LAB, NORMAL, OUT, digest, load, safe, write

SHARE=BUILDS/'Distribution'
SMOKE=BUILDS/'Workflow290-share-smoke'
QA=OUT/'share-qa'

def package(receipt, version):
    from plan import suites
    static=load(receipt)
    source=safe(Path(static['root']),BUILDS)
    assert static['purpose']=='standalone-playable-preview' and static['testOnly'] is False
    assert static['version']==version
    if version>=394:
        from acceptance import verify
        accepted=verify(receipt.parent,version)
        required=load(receipt.with_name('acceptance-plan.json'))['suites']
        review={'normalExecutableSHA':accepted['exeSHA256']}
    else:
        required=suites(['shipping-release'],publish=True,test_only=static['testOnly'])
        review=load(receipt.with_name('visual-review.json'))
        assert review['passed']
        for height in (720,1080):
            play=load(receipt.with_name(f'flight{height}.json'))
            assert play['passed'] and play['pid'] is None and play['sha256']==review['normalExecutableSHA']
            assert len(play['phases'])>=2 and play['personalSaveAccessed'] is False
        assert review.get('berthViewsAccepted') or review.get('crossProcessFreightAccepted'), 'Missing freight acceptance'
    files=static['hashes']
    shipping='WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping'
    symbols=source/(shipping+'.pdb')
    assert files[shipping+'.exe']==review['normalExecutableSHA']
    allowed=set(load(NORMAL/'installed.json')['hashes'])
    assert set(files)==allowed
    SHARE.mkdir(exist_ok=True)
    archive=SHARE/f'Wayfarer-{version}-Windows.zip'
    total=payload=0
    with tempfile.NamedTemporaryFile(dir=SHARE,delete=False,suffix='.writing') as tmp:
        temp=Path(tmp.name)
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as out:
            for rel,sha in sorted(files.items()):
                p=safe(source/rel,BUILDS)
                if digest(p)!=sha:raise ValueError(f'stale release: {rel}')
                total+=p.stat().st_size
                if p.suffix.lower()=='.pdb' or p.name=='Manifest_DebugFiles_Win64.txt':continue
                out.write(p,'Windows/'+rel)
                payload+=p.stat().st_size
        os.replace(temp,archive)
    finally:temp.unlink(missing_ok=True)
    write(OUT/f'share-{version}.json',dict(zip=str(archive),archiveSHA=digest(archive),sourceReceipt=str(receipt),
         sourceBytes=total,playerBytes=payload,archiveBytes=archive.stat().st_size,pdb=str(symbols),pdbSHA=digest(symbols),requiredSuites=required))
    from versions import generate
    generate()
    return archive

def verify_symbols(exe,pdb):
    # Resolve a real game symbol by name, then look its address up as a crash report would.
    api=C.WinDLL('dbghelp',use_last_error=True)
    proc=C.c_void_p(-1)
    api.SymSetOptions(0x400|0x800|0x200|0x1000|0x80000)
    api.SymInitializeW.argtypes=[C.c_void_p,W.LPCWSTR,W.BOOL]
    if not api.SymInitializeW(proc,str(pdb.parent),False):raise C.WinError(C.get_last_error())
    try:
        api.SymLoadModuleExW.argtypes=[C.c_void_p,C.c_void_p,W.LPCWSTR,W.LPCWSTR,C.c_ulonglong,W.DWORD,C.c_void_p,W.DWORD]
        api.SymLoadModuleExW.restype=C.c_ulonglong
        base=api.SymLoadModuleExW(proc,None,str(exe),None,0,0,None,0)
        if not base:raise C.WinError(C.get_last_error())
        class Symbol(C.Structure):
            _fields_=[('SizeOfStruct',W.ULONG),('TypeIndex',W.ULONG),('Reserved',C.c_ulonglong*2),
                ('Index',W.ULONG),('Size',W.ULONG),('ModBase',C.c_ulonglong),('Flags',W.ULONG),
                ('Value',C.c_ulonglong),('Address',C.c_ulonglong),('Register',W.ULONG),
                ('Scope',W.ULONG),('Tag',W.ULONG),('NameLen',W.ULONG),('MaxNameLen',W.ULONG),('Name',C.c_wchar*1)]
        callback=C.WINFUNCTYPE(W.BOOL,C.POINTER(Symbol),W.ULONG,C.c_void_p)
        found=[]
        @callback
        def collect(ptr,size,ctx):
            if ptr.contents.Address and ptr.contents.Tag in (5,10):
                found.append(ptr.contents.Address)
                return False
            return True
        api.SymEnumSymbolsW.argtypes=[C.c_void_p,C.c_ulonglong,W.LPCWSTR,callback,C.c_void_p]
        api.SymEnumSymbolsW(proc,base,'*Wayfarer*',collect,None)
        if not found:raise RuntimeError('Matching local PDB did not resolve game symbols')
        buf=C.create_string_buffer(C.sizeof(Symbol)+4096)
        obj=Symbol.from_buffer(buf);obj.SizeOfStruct=C.sizeof(Symbol);obj.MaxNameLen=1900
        api.SymFromAddrW.argtypes=[C.c_void_p,C.c_ulonglong,C.POINTER(C.c_ulonglong),C.POINTER(Symbol)]
        offset=C.c_ulonglong()
        if not api.SymFromAddrW(proc,found[0],C.byref(offset),C.byref(obj)):raise C.WinError(C.get_last_error())
        return dict(name=C.wstring_at(C.addressof(obj)+Symbol.Name.offset,obj.NameLen),rva=found[0]-base,displacement=offset.value)
    finally:api.SymCleanup(proc)

def materialize(version):
    summary=load(OUT/f'share-{version}.json')
    archive=Path(summary['zip'])
    assert digest(archive)==summary['archiveSHA']
    static=load(Path(summary['sourceReceipt']))
    assert static['version']==version and static['testOnly'] is False
    dest=SMOKE if version==288 else BUILDS/f'Workflow-share-smoke-{version}'
    qa=QA if version==288 else OUT/f'share-qa-{version}'
    root=dest/'Windows'
    with zipfile.ZipFile(archive) as z:
        expected={k:v for k,v in static['hashes'].items() if not k.endswith('.pdb') and not k.startswith('Manifest_Debug')}
        assert set(z.namelist())=={'Windows/'+k for k in expected}
        for k in expected:
            p=safe(root/k,BUILDS)
            if not p.exists():
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f, z.open('Windows/'+k) as src:
                    import shutil
                    shutil.copyfileobj(src,f)
    assert all(digest(root/k)==v for k,v in expected.items())
    orig=Path(static['root'])
    exe=root/Path(static['exe']).relative_to(orig)
    write(qa/'static.json',dict(static,root=str(root),exe=str(exe),hashes=expected,auditSource=f'extracted player ZIP {version}'))
    return dest,qa,exe

def prepare():
    package(NORMAL/'static.json',288)
    static=load(NORMAL/'static.json')
    dest,qa,exe=materialize(288)
    symbol=verify_symbols(exe,Path(static['exe']).with_suffix('.pdb'))
    write(qa/'symbols.json',symbol)
    print(symbol)

def smoke(height=720,version=288):
    dest,qa,exe=materialize(version)
    path=LAB/'Tools/Mining274/flight.py'
    spec=importlib.util.spec_from_file_location('share290audit',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.OUT=module.PREVIEW=qa;module.DEST=dest;module.paths=lambda:(None,dest)
    argv=sys.argv
    try:
        sys.argv=[str(path),str(height)]
        module.main()
    finally:sys.argv=argv
    r=load(qa/f'flight{height}.json')
    assert r['passed'] and r['phases']==[28,29] and not r['personalSaveAccessed']
    print(r['output'])
    return r

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['prepare','check','pack']);a.add_argument('--receipt',type=Path);a.add_argument('--version',type=int)
    opts=a.parse_args()
    if opts.action=='prepare':prepare()
    elif opts.action=='check':smoke()
    else:print(package(opts.receipt,opts.version))
