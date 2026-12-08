"""Native-import the broad panel normal corrections and photograph all reviewed sides."""
import os
import shutil
from pathlib import Path
import whole as w
from planes import ROOT,BASE,g
from Workflow.resource_budget import acceptance_session

def run():
    rows=g.read(ROOT/'model/rows.json')
    source=w.f.camera.ev/'K01Spine983/native_import.py'
    native=ROOT/'native-planes.py'
    text=source.read_text('utf-8')
    line=next(x for x in text.splitlines() if x.strip().startswith('assert path=='))
    allowed={k:r['asset'] for k,r in rows.items()}
    native.write_text(text.replace(line,'    assert path=='+repr(allowed)+'[name]'),encoding='utf-8')
    deps=sorted({p for r in rows.values() for p in r['slotAssets'].values()})
    ancestors=(*w.f.camera.mounted_parents(BASE),w.f.camera.ev/'K01NoseSkid976/legacy-materials')
    mount=w.f.camera.stage(prior=BASE,out=ROOT,here=Path(__file__).parent,layer='z'*174+'K01FlatSheets_163_P',
                ancestors=ancestors,packages=list(allowed.values()),dependencies=deps,extra_recipe={'rows':rows},
                native_script=native)
    w.captures(mount)

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    w.f.prior.art.use_host_shell()
    with w.f.prior.art.background_scope(ROOT,task='K01 existing hull plane corrections'),acceptance_session():run()

