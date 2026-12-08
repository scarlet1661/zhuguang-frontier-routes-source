"""Preserve the first camera-audit failure; build/install the corrected observer."""
import ctypes,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];O=L/'Automation/Evidence/Framing569/normal-r1'
sys.path.insert(0,str(L/'Tools/UI298'))
import release
release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-569-r1'
ctypes.windll.kernel32.SetErrorMode(0x8003)
if sys.argv[1]=='build':release.build(569)
elif sys.argv[1]=='install':
 prior=L/'Automation/Evidence/Relay567/normal-r2/installed.json'
 assert json.loads(prior.read_bytes())['installed']
 client=release.playable
 client.OUT,client.DEST,client.paths,client.OLD=O,release.DEST,release.paths,prior
 client.install(567,569)
else:raise SystemExit('build | install')
