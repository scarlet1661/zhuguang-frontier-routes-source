from pathlib import Path
import os
import shutil
import sys

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleEdge996 import client as frame
pipeline=frame.pipeline
out=pipeline.camera.ev/here.name
base=Path(pipeline.game.read(frame.out/'selected-assets.json')['directory'])

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    pipeline.art.use_host_shell()
    with pipeline.art.background_scope(out,task='Shoulder pump and keeper edge relief'):
        pipeline.build(here,out,base,frame.out/'shipping'/base.name,frame.out,
                       'z'*170+'ShingleSeal996_159_P','K01-ShingleSeal996-')
