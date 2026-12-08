"""Stage the single seat mesh and the existing TL-26 dependencies."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from TL26HelmSeatB7R1.scope import BASE, HERE, HOST, OUT, PART, prepare, read

sys.path.insert(0, str(HERE.parent / "K01Bedding"))
from galley_upper_client import use_host_shell
from service_wall_b3_client import background_scope

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    use_host_shell()
    with background_scope(OUT, task="TL26 B7 R1 isolated seat import, reopen and cook"):
        from TL26Survey.batch03.stage import stage
        prepare()
        stage(OUT, BASE, HOST, HERE, "TL26HelmSeatB7R1Cook", "zzzzzzzzzTL26HelmSeatB7R1_P", prepare)
        reopened, = read(OUT / "native-reopen.json").values()
        assert reopened["triangles"] == 1778 and reopened["slots"] == ["MI_TL26_Surface"]
        assert reopened["uvChannels"] == 2 and reopened["simpleCollision"] == 0
