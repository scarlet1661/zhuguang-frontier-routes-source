"""Generate and reopen the one updated game material; preserve the QA host baseline."""
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'World279'))
import native

LAB = HERE.parents[1]
OUT = LAB/'Automation/Evidence/Flight292-20261101'
REL = Path('Content/Flight237/Materials/M_FX_Streak.uasset')
BEFORE = 'b09d47e5f6f088a86d819c0b3bb9c40bcfefea3d0cf41259f2e6a2b059ebf331'

def generate():
    h = native.HOST
    native.idle(h)
    source, game = h/REL, LAB/REL
    assert native.sha(source) == native.sha(game) == BEFORE
    OUT.mkdir(parents=True,exist_ok=True)
    folder = OUT/'material'
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='streak292-') as temp:
        backup = Path(temp)/game.name
        shutil.copy2(source,backup)
        try:
            for phase in ('write','reopen'):
                report = folder/(phase+'.json')
                if report.exists(): report.unlink()
                env = dict(os.environ,WF292_PHASE=phase,WF292_REPORT=str(report),WAYFARER_COMMANDLET='1')
                args = [str(native.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'), str(h/'HostProject.uproject'),
                        '-run=pythonscript','-script='+str(HERE/'material.py'),*native.FLAGS]
                assert native.hidden(args,h,env,phase,folder)==0 and native.read(report)['connected'],folder
            assert native.sha(source) != BEFORE
            # Only install if no editor or teammate changed the live input meanwhile.
            native.idle(LAB)
            assert native.sha(game)==BEFORE
            with tempfile.NamedTemporaryFile(dir=game.parent,delete=False) as dest:
                dest.write(source.read_bytes())
            os.replace(dest.name,game)
            native.write(folder/'installed.json',dict(original=BEFORE,installed=native.sha(game),asset=REL.as_posix()))
        finally:
            shutil.copy2(backup,source)
            assert native.sha(source)==BEFORE
if __name__=='__main__':generate()
