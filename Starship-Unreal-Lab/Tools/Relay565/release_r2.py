"""Fixed MAIN567 r2 build/install; prior program and evidence remain untouched."""
import ctypes,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];O=L/'Automation/Evidence/Relay567/normal-r2'
sys.path.insert(0,str(L/'Tools/UI298'))
import release
release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-567-r2'
ctypes.windll.kernel32.SetErrorMode(0x8003)
if sys.argv[1]=='build':release.build(567)
elif sys.argv[1]=='install':
    client=release.playable
    prior=L/'Automation/Evidence/Mine566/normal/installed.json'
    assert json.loads(prior.read_bytes())['installed']
    client.OUT,client.DEST,client.paths,client.OLD=O,release.DEST,release.paths,prior
    client.install(566,567)
else:raise SystemExit('build | install')
