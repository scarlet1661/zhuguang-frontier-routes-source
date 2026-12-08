"""Run the ordinary release tool in its own module namespace."""
import sys
from pathlib import Path

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/'Tools/UI298'))
import release

release.OUT=lab/'Automation/Evidence/BinBridge637/normal'
release.DEST=lab/'Builds/Wayfarer-Playable-637'
assert not (lab/'Automation/stop-shipping-acceptance').exists()
if sys.argv[1]=='build':
    release.build(637)
elif sys.argv[1]=='install':
    client=release.playable
    assert client.guard.normal_token(client.guard.kernel.GetCurrentProcess())
    client.OUT,client.DEST,client.paths=release.OUT,release.DEST,release.paths
    client.OLD=lab/'Automation/Evidence/Mouth624/normal/installed.json'
    client.install(624,637)
else:
    raise ValueError(sys.argv[1])
