"""Preserve a matched pair of game-written files at the real process-restart boundary."""
import hashlib, json, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parents[2]
OUT=HERE/'Automation/Evidence/Dock288-20261101/shipping'
def main():
    meta=OUT/'external-1080-brake/shipping-1080.json'
    run=json.loads(meta.read_bytes())
    root=Path(run['fixture']).resolve()
    assert Path(run['candidate']).resolve().parent==HERE/'Builds'
    assert root.parent==Path(run['candidate'])/'Windows/WayfarerCandidate/Automation/Verification'
    assert run['task']=='MAIN288' and root.name.startswith('save_package_') and len(root.name)==45
    files=('campaign-unreal.json','flight275-state.json')
    dest=OUT/'midflight'
    until=time.monotonic()+165
    while time.monotonic()<until:
        if json.loads(meta.read_bytes())['state']=='stopped':raise RuntimeError('Capture stopped before checkpoint')
        try:
            snapshot={name:(root/name).read_bytes() for name in files}
        except (FileNotFoundError,PermissionError):time.sleep(.1);continue
        envelope=json.loads(snapshot[files[0]])
        if json.loads(envelope['payload'])!=json.loads(snapshot[files[1]]):
            time.sleep(.1);continue
        dest.mkdir(exist_ok=False)
        for name,data in snapshot.items():(dest/name).write_bytes(data)
        (dest/'receipt.json').write_text(json.dumps(dict(source=str(root),phase35=str(Path(run['output'])/'phase-35.json'),
            hashes={n:hashlib.sha256(b).hexdigest() for n,b in snapshot.items()}),indent=2),'utf-8')
        print('Captured matching native midflight checkpoint');return
    raise RuntimeError('No matching native checkpoint within capture window')
if __name__=='__main__':main()
