import sys,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from UI298 import release
# Original writer invalidates compiled units by mtime. Do not reuse the newer
# wrapper which restored old source mtimes against an untracked object cache.
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=L/'Automation/Evidence/Review500/normal';release.DEST=L/'Builds/Wayfarer-Playable-501';release.build(501)
