from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleReach994 import client as last
pipeline=last.previous
out=pipeline.camera.ev/here.name
base=Path(pipeline.game.read(last.out/'selected-assets.json')['directory'])
if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    pipeline.art.use_host_shell()
    with pipeline.art.background_scope(out,task='K01 complete shoulder tile surround'):
        pipeline.build(here,out,base,last.out/'shipping'/base.name,last.out,
                       'z'*168+'ShingleWrap995_157_P','K01-ShingleWrap995-')
