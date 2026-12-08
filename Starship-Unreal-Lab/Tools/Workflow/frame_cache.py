"""Blender preload for the FLIGHT-02 objects pass; author recipes and frozen files stay intact."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

BASELINES={'fm_chase_bl.py':'e2065f245a591f4efbc7af1c1bc46feadc7b8d76fbb0bc370558bce741ea8be3',
           'fm_frameplan.py':'70689694811ac434d04cfe85cc7a57dc1a5b927398d0b06e06082c63559140ed'}

def install(src):
    sys.path.insert(0,str(src))
    import fm_frameplan as fp
    import numpy as np
    actual={n:hashlib.sha256((src/n).read_bytes()).hexdigest() for n in BASELINES}
    original=fp.fingerprint
    def key(spec):
        if actual==BASELINES:return original(spec)
        return original({'inputs':spec,'code':actual})
    def valid(path):
        try:
            with np.load(path,allow_pickle=False) as z:
                plan=json.loads(str(z['plan'])); w,h=plan['camera']['size']
                rgba=z['rgba']; depth=z['depth']  # Decode payloads; np.load alone only reads the ZIP directory.
                if rgba.shape!=(h,w,4) or depth.shape!=(h,w) or rgba.dtype!=np.float16 or depth.dtype!=np.float32:return None
                return str(z['fingerprint'])
        except (ValueError,KeyError,TypeError,OSError,EOFError,zipfile.BadZipFile):return None
    fp.fingerprint=key;fp.stored_fingerprint=valid
    return fp

if __name__=='__main__':
    install(Path(sys.argv[sys.argv.index('--')+1]))
