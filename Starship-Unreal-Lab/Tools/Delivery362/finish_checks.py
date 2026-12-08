"""Sequential fixed checks; each child owns its existing player/GPU/no-window gates."""
from pathlib import Path
import subprocess
import sys

LAB=Path(__file__).resolve().parents[2]
commands=[
    ['Tools/Delivery362/supplement.py','720','br4'],
    ['Tools/Delivery362/supplement.py','720','br3'],
    ['Tools/Delivery362/supplement.py','1080','br4'],
    ['Tools/Delivery362/supplement.py','1080','br3'],
    ['Tools/UI298/delivery362.py','delivery720'],
    ['Tools/UI298/delivery362.py','delivery1080'],
    ['Tools/UI298/delivery362.py','flow'],
    ['Tools/UI298/delivery362.py','720'],
    ['Tools/UI298/delivery362.py','1080'],
]
if __name__=='__main__':
    for args in commands:
        print('CHECK '+ ' '.join(args),flush=True)
        subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=LAB,
            creationflags=subprocess.CREATE_NO_WINDOW,check=True,stdin=subprocess.DEVNULL)
    print('All fixed same-client checks completed',flush=True)
