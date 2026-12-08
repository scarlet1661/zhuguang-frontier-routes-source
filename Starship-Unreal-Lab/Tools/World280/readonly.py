"""Deny file mutations under the author project in this validation process."""
import os,sys
from pathlib import Path
ART=Path(__file__).resolve().parents[3]/'Starship-Interior'
def check(path):
    if isinstance(path,(str,bytes,os.PathLike)):
        p=Path(os.fsdecode(path)).resolve()
        if p==ART or p.is_relative_to(ART):
            raise PermissionError('MAIN280 read-only author tree: '+str(p))
def audit(event,args):
    if event=='open':
        path,mode,flags=args
        if (mode and any(x in mode for x in 'wax+')) or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):check(path)
    elif event in ('os.remove','os.rmdir','os.mkdir','os.chmod','os.utime','os.truncate'):check(args[0])
    elif event in ('os.rename','os.link','os.symlink'):check(args[0]);check(args[1])
    elif event in ('shutil.copyfile','shutil.copymode','shutil.copystat'):check(args[1])
def install():sys.addaudithook(audit)
