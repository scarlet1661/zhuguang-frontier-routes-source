"""Verify the isolated build from the original views and leave it playable."""
import os
import shutil
from contextlib import ExitStack
from pathlib import Path
import raking as r
from fair_sheets import stage
import lift_review
import review_geometry

def main():
    if shell:=shutil.which('pwsh.exe'):os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    r.rig.art.use_host_shell()
    with r.rig.art.background_scope(r.OUT,task='Verify final geometry against registered hull photographs'),r.acceptance_session():
        stage()
        target=Path(r.game.read(r.OUT/'selected-assets.json')['directory'])
        close=r.game.read(r.OUT/'details.json')
        # The belly is checked with the established tracked flight cameras.
        order={name:close[name] for name in ('side-heel','far-aft-return','near-aft-return')}
        order.update((name,r.CASES[name]) for name in ('opposite','boarding','stern','top'))
        r.capture(target,order)
    lift_review.run()
    review_geometry.run()
if __name__=='__main__':main()
