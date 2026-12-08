"""Use the common checked installer for the accepted r4 ordinary client."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/UI298'))
import release
release.OUT=LAB/'Automation/Evidence/Quantum441/normal-r4'
release.DEST=LAB/'Builds/Wayfarer-Playable-441-r4'
c=release.playable
c.OUT,c.DEST,c.paths,c.OLD=release.OUT,release.DEST,release.paths,LAB/'Automation/Evidence/Specialization437/normal-review/installed.json'
ctypes.windll.kernel32.SetErrorMode(0x8003)
c.install(437,441)
