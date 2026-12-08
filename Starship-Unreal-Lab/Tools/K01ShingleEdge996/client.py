from pathlib import Path
import os
import shutil
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleWrap995 import client as previous
pipeline = previous.pipeline
out = pipeline.camera.ev / here.name
base = Path(pipeline.game.read(previous.out/'selected-assets.json')['directory'])

if __name__=='__main__':
    if shell := shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    pipeline.art.use_host_shell()
    with pipeline.art.background_scope(out,task='K01 pressed shoulder panel perimeter'):
        pipeline.build(here,out,base,previous.out/'shipping'/base.name,previous.out,
                       'z'*169+'ShingleEdge996_158_P','K01-ShingleEdge996-')
