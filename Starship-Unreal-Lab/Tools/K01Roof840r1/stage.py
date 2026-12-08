"""Stage the roof cover corner correction on the tested MAIN840 package."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Roof840.stage import EVIDENCE, background_scope, stage, use_host_shell

PREV=EVIDENCE/'K01Roof840'
SOURCE=PREV/'assets/f9d6481eb44c'
OUT=EVIDENCE/'K01Roof840r1'
CONTAINER='zzzzK01Roof840r1_8_P'


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT/'assets',task='K01 MAIN840r1 isolated cover corner import, reopen and cook'):
        print(stage(HERE,PREV,SOURCE,CONTAINER,OUT),flush=True)
