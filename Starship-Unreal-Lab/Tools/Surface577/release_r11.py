"""Restore the omitted already-approved world rows; no runtime source edits."""
import ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/UI298'),str(L/'Tools/Workflow')]
import release
ctypes.windll.kernel32.SetErrorMode(0x8003)
release.OUT=L/'Automation/Evidence/Surface577/normal-r11'
release.DEST=L/'Builds/Wayfarer-Playable-577-r11'
if sys.argv[1]=='build':release.build(577)
elif sys.argv[1]=='install':
    prior=L/'Automation/Evidence/Surface577/normal-r10/installed.json'
    old=release.read(prior);assert old['installed']
    c=release.playable;c.OUT,c.DEST,c.paths,c.OLD=release.OUT,release.DEST,release.paths,prior
    c.install(old['version'],577)
else:raise ValueError(sys.argv[1])
