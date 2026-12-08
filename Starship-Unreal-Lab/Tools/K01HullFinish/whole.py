"""Review the current K-01 from both sides, above and below on the same mount."""
import os
import shutil
import sys
from pathlib import Path
import finish as f
from Workflow.resource_budget import acceptance_session

OUT = f.camera.ev/'K01WholeHullFinish'
CASES = {
    'boarding': ([1266.192681,2310.751,515.187958],[-87.6,42.0142,123.3931],76),
    'stern': ([-3000,2100,1000],[-87.6,42.0142,123.3931],64),
    'far-side': ([1170,-1450,420],[0,-280,110],89),
    'roof-slope': ([-1350,1200,1080],[-90,0,260],83),
    'lower-hull': ([920,1240,-112],[-80,0,-90],87),
}
def captures(mount):
    import subprocess
    results = {}
    for name,(eye,aim,fov) in CASES.items():
        original=f.OUT/'shipping'/mount.name/name
        path=original if (original/'capture_summary.json').exists() else OUT/'shipping'/mount.name/name
        if not (path/'capture_summary.json').exists():
            subprocess.run([sys.executable,'-X','utf8',str(f.camera.ev/'K01LiftDeck960/capture.py'),'capture',
                '--obs',str(f.camera.ev/'K01LiftDeck965/observer'),'--mount',str(mount/'mounted'),
                '--eye',*map(str,eye),'--aim',*map(str,aim),'--fov',str(fov),'--height','720',
                '--poses','1:ground.png','--out',str(path)],check=True)
        report=f.game.read(path/'capture_summary.json')
        assert report['mountFilesSha256']==f.game.digest(mount/'mounted/files.json')
        assert f.game.read(path/'phase-110.json')['passed']
        results[name]=str(path/'ground.png')
    f.game.write(OUT/(mount.name+'-views.json'),results)

if __name__=='__main__':
    mount=Path(f.game.read(f.OUT/'selected-assets.json')['directory'])
    if len(sys.argv)>1: mount=Path(sys.argv[1])
    if shell:=shutil.which('pwsh.exe'): os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    f.prior.art.use_host_shell()
    with f.prior.art.background_scope(OUT,task='Review K-01 exterior all sides'), acceptance_session():
        captures(mount)
