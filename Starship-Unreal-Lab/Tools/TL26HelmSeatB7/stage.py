"""Run the established TL26 editor import/reopen and cook this one changed asset."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from TL26HelmSeatB7.scope import BASE, HOST, OUT, HERE, PART, prepare, read
sys.path.insert(0,str(HERE.parent/'K01Bedding'))
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope


if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='TL26 B7 isolated helm seat native import, reopen and cook'):
        from TL26Survey.batch03.stage import stage
        prepare()
        stage(OUT,BASE,HOST,HERE,'TL26HelmSeatB7Cook','zzzzzzzzTL26HelmSeatB7_P',prepare)
        mesh,=read(OUT/'native-reopen.json').values()
        assert mesh['triangles']==1598 and mesh['uvChannels']==2 and mesh['simpleCollision']==0
        files=(OUT/'bundle/io.txt').read_text('utf8')
        assert {line.split('Content/')[1].rstrip('"').rsplit('.',1)[0].split('/')[-1] for line in files.splitlines()}=={PART}
