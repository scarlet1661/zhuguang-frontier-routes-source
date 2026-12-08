"""Stage the two close lights for a normal Shipping candidate and capture an independent C03 trip."""
import sys
from pathlib import Path

from beacon666 import game, asset, ids, out
from Session370 import capture as shipping
from Workflow import plan
from Workflow.builds import write, load, digest

normal = out/'normal'
states = [name+suffix for name in ('approach-far','approach-near','mouth') for suffix in ('','-stock')]
seed = game.lab/'Automation/Evidence/Vessel459/native/20261111-155234-985967/snowowl.json'


def prepare():
    baseline=game.lab/'Automation/Evidence/Foreground665/normal'
    candidate=out/'assembly-candidate.json'
    installed=game.lab/'Content/World428/Data/assembly.json'
    assert digest(installed)==load(baseline/'packaged-world/review.json')['actual']['sha256']
    table=load(installed)
    selected=[r for r in table['pieces'] if r['id'] in ids]
    assert len(selected)==2 and all('nearVisualAsset' not in r for r in selected)
    for r in selected:
        r['nearVisualAsset']=asset
    write(candidate,table)
    private=game.host/'Content'/(asset[6:]+'.uasset')
    assert digest(private)==load(out/'import-asset.json')['sha256']
    assert load(out/'import.json')==load(out/'reopen.json')
    source=game.lab/plan.SOURCE/'WayfarerRuntime/Private'
    paths=[source/'WayfarerOuterArt.cpp',source/'WayfarerCavern613Audit.inl',private,candidate,
           game.lab/'Tools/UI298/release.py',game.lab/'Tools/Session370/capture.py',Path(__file__)]
    scope=plan.create(paths,task='MAIN668',publish=True,impacts=['visual','audit'],surfaces=2,
        baseline=baseline/'static.json',scope_review='Private visual pair enabled only in this candidate table. '
        'Original shared collider and distant mesh, same-pose stock and candidate frames in one normal Shipping trip.')
    write(normal/'acceptance-plan.json',scope)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])


def capture(height):
    shipping.SHOTS={108:states}
    shipping.OUT=out/'terminal'
    shipping.OUT.mkdir(exist_ok=True)
    shipping.native_identity=lambda:seed
    r=shipping.capture(height,normal=normal)
    assert r['passed'] and not r['testOnly']
    folder=shipping.OUT/f'shipping/{height}'
    assert shipping.accepted(folder,r['sha256'],height)
    write(normal/f'client{height}.json',dict(r,normalEntry=True,output=str(folder),resolution=[height*16//9,height]))


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare()
    else:
        capture(int(sys.argv[1]))
