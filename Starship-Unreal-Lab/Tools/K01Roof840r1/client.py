"""Revisit the same boarding and roof eyes using the existing MAIN839 observer."""
import os
from pathlib import Path
import shutil
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Roof840.client import BASE as OBSERVER_BASE, background_scope, capture, use_host_shell
from K01Roof840r1.stage import OUT, PREV


if __name__=='__main__':
    assets=Path(sys.argv[1]).resolve(strict=True)
    assert assets.parent==OUT/'assets'
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='K01 MAIN840r1 ordinary Shipping roof corner review'):
        capture(assets,base=PREV,output=OUT,observer=OBSERVER_BASE/'observer',build_name='K01-Roof-840r1-')
