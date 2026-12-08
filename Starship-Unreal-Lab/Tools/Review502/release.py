import sys,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from UI298 import release
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=L/'Automation/Evidence/Review502/normal';release.DEST=L/'Builds/Wayfarer-Playable-502';release.build(502)
