"""Replace only a *never opened*, receipt-identical isolated edition.

Prepare and hash the replacement in an adjacent folder before taking the old
entry out of service. Never merge a profile, remove files or touch installed
editions. A different location requires a new, explicit staging operation.
"""
import os,stat,sys
from pathlib import Path
from edition import load,LAB,DST,OUT,APP,store,verify,clean_name
import edition

def private_root(base):
    if base.resolve(strict=True)!=base or not base.is_dir() or base.is_symlink() or base.is_junction():
        raise ValueError(str(base))

def inventory(base,receipt,*,strict=True):
    private_root(base)
    expected=receipt['files']
    files=set(expected)
    dirs={q.as_posix() for f in files for q in Path(f).parents if q!=Path('.')}
    def die(e):raise e
    found=set()
    for root,folders,items in base.walk(on_error=die,follow_symlinks=False):
        for leaf in folders+items:
            p=root/leaf
            rel=p.relative_to(base).as_posix()
            info=p.lstat()
            if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT or p.resolve()!=p:
                raise ValueError('redirect '+rel)
            if p.is_dir() and rel in dirs:continue
            if not (rel in files and stat.S_ISREG(info.st_mode)):
                raise ValueError('unexpected data under isolated install '+rel)
            found.add(rel)
    if files!=found or APP not in files:raise ValueError('content mismatch')
    if strict:verify(base,expected)
    return len(files)

def old(version):
    folder=OUT/(version+'-play')
    private_root(folder)
    rec=load(folder/'installed.json')
    if DST!=LAB/'Builds'/'首趟货运' or rec['tag']!=version or Path(rec['root'])!=DST or Path(rec['binary'])!=DST/APP:
        raise ValueError('not the known private launcher')
    keep=folder/'staged-private'
    if os.path.lexists(keep) or keep.resolve()!=keep:raise FileExistsError(str(keep))
    return rec,keep

def swap(old_v,new_v):
    previous,keep=old(old_v)
    print('verified unopened',inventory(DST,previous))
    receipt=OUT/(new_v+'-play')/'installed.json'
    pending=OUT/(new_v+'-play')/'staged-new'
    if receipt.exists() or os.path.lexists(pending) or pending.resolve()!=pending:raise FileExistsError(str(pending))
    try:
        edition.DST=pending
        edition.assemble(new_v)
    finally:edition.DST=DST
    spec=load(receipt)
    inventory(pending,spec,strict=False)
    inventory(DST,previous,strict=False)
    DST.rename(keep)
    try:
        inventory(keep,previous,strict=False)
        pending.rename(DST)
    except BaseException:
        if not os.path.lexists(DST):keep.rename(DST)
        raise
    spec['root']=str(DST)
    spec['binary']=str(DST/APP)
    store(receipt,spec)
    print('replaced',old_v,new_v,inventory(DST,spec),spec['binary'])

if __name__=='__main__':
    if not __debug__:raise RuntimeError('requires checked assembly')
    if len(sys.argv)==3 and sys.argv[1]=='inspect':
        receipt,keep=old(clean_name(sys.argv[2]))
        print('verified unopened',inventory(DST,receipt))
    elif len(sys.argv)==4 and sys.argv[1]=='swap':
        swap(clean_name(sys.argv[2]),clean_name(sys.argv[3]))
    else:raise SystemExit('inspect FROM or swap FROM TO')
