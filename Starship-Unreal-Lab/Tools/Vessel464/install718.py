"""Load the desktop installer before the historical observers import their shipping module."""
from pathlib import Path
import subprocess
import sys

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools'))
from UI298 import release
from Vessel464 import mechanism718 as m

if __name__=='__main__':
    m.observe_stop_request()
    if not (m.out/'installed.json').exists():
        m.install()
    receipt=m.out.parent/'desktop-installation.json'
    prior=m.read(m.base.parent/'desktop-installation.json')
    installed=m.read(m.out/'installed.json')
    exe=Path(prior['executable'])
    digest=m.sha(exe)
    assert installed['version']==718 and installed['installed'] and digest==m.sha(m.root/m.game.exe)
    assert installed['hashes'][m.game.exe.as_posix()]==digest
    assert all(m.sha(Path(row['path']))==row['sha256'] for row in prior['links'])
    m.write(receipt,dict(prior,version=718,task='MAIN718',executableSha256=digest,rollback=installed['rollback'],
                         addedDisplayFiles=[],addedMaterialFiles=[],installed=True))
    subprocess.run([sys.executable,'-B',str(lab/'Tools/Workflow/start.py'),'refresh'],check=True)
