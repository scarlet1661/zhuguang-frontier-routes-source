"""Two standing-height review poses on a private copy of MAIN727."""
from pathlib import Path
import sys
lab=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(lab/'Tools/UI298'),str(lab/'Tools/RockStation613')]
import release
from candidate_review import game,observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve
out=lab/'Automation/Evidence/ServiceSillR2'
baseline=out.parent/'Circuit16/normal'
first=out.parent/'ServiceSill'
def prepare():
    hashes=game.read(baseline/'static.json')['sourceHashes'].copy()
    pins={}
    for key,sha in hashes.items():
        if game.digest(lab/'Plugins/WayfarerRuntime/Source'/key)!=sha:
            for plan in (baseline/'acceptance-plan.json',out.parent/'CabinetType726/normal/acceptance-plan.json',out.parent/'Distribution725/normal-r1/acceptance-plan.json',out.parent/'MotherRock724/normal/acceptance-plan.json'):
                ref=game.read(plan)['options'].get('baseline_sources',{}).get(key)
                if ref and game.digest(lab/ref)==sha:
                    pins[key]=lab/ref
                    break
            else: raise ValueError('Unmatched release source '+key)
    owner='WayfarerRuntime/Private/WayfarerAssets382Audit.inl'
    path=pins.get(owner,lab/'Plugins/WayfarerRuntime/Source'/owner)
    assert game.digest(path)==hashes[owner]
    code=path.read_text('utf8')
    for a,b in [('FVector(-780,0,168)','FVector(-604,46,166)'),('FVector(-952,0,140)-Eye','FVector(-695,0,3)-Eye')]:
        assert code.count(a)==1
        code=code.replace(a,b)
    dest=out/'observer-source'/path.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(code.encode())
    pins[owner]=dest
    hashes[owner]=game.digest(dest)
    if not (out/'observer/build.json').exists():
        with reserve('build'):build(out/'observer',727,isolated_sources=pins)
    record=game.read(out/'observer/build.json')
    assert record['sourceHashes']==hashes and record['hostRestored']
    return out/'observer'/record['binary']
if __name__=='__main__':
    observe_stop_request()
    exe=prepare()
    label=sys.argv[1]
    folder=out/label
    bundle=(first if label=='before' else out)/'bundle'
    if label=='edge-r3':
        folder=out.parent/'ServiceSillR3/after'
        bundle=folder.parent/'bundle'
    if not (folder/'captures.json').exists():
        game.capture('Distribution725',binary=exe,folder=folder,bundle_dir=bundle,height=720,base_version=727,seed=baseline/'shipping/720/crew-seed.json',fixed_step=True)
