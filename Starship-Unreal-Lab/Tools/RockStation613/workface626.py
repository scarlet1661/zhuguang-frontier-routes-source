"""Check the delivered berth cut and import its private visual mesh in the isolated host."""
import sys
from pathlib import Path

from candidate_review import family, game, observe_stop_request
from crew_module_review import import_and_reopen
from workface_delta import inputs, unpack, verify
from Workflow import plan
from RockStation613 import desktop_capture

out = game.lab/'Automation/Evidence/Workface626'
baseline = out.parent/'Mouth624'
asset = '/Game/World428/Workface626/SM_NorthMouthGallery'
table = out/'assembly-candidate.json'
normal = out/'normal'

def prepare():
    handoff = game.read(family/'handoff-main624-berth-workface.json')['deliver']
    folder = game.lab.parent/handoff['package']
    manifest = folder/'SHA256SUMS.txt'
    assert game.digest(manifest)==handoff['sha256sums']=='7b2caab9056c1ff1ee9861fb8f914193cf0c2688c6fe33acc9c2c42dca861d48'
    checked = {manifest}
    for row in manifest.read_text('utf-8-sig').splitlines():
        sha, name = row.split(maxsplit=1)
        path = (folder/name.lstrip('*')).resolve()
        assert path.is_relative_to(folder) and path not in checked and game.digest(path)==sha
        checked.add(path)
    assert checked=={p for p in folder.rglob('*') if p.is_file()} and len(checked)==handoff['files']
    src = folder/handoff['fbx']['path']
    original, domain = inputs()
    mesh = unpack(src)
    delta = verify(original,mesh,domain)
    counts = [int((mesh['slots']==i).sum()) for i in range(len(mesh['names']))]
    assert counts==[906,320] and delta['newPatchFaces']==208
    prior = game.read(baseline/'admission.json')
    out.mkdir(exist_ok=True)
    game.write(out/'admission.json',dict(asset=asset,original=prior['original'],slots=mesh['names'],
        siteBoundsCm=prior['siteBoundsCm'],counts=counts,fbx=str(src),fbxSHA=game.digest(src),
        manifestSHA=game.digest(manifest),files=len(checked),delta=delta))
    game.guard.idle(game.host)
    import_and_reopen(out)

def assembly():
    live = game.lab/'Content/World428/Data/assembly.json'
    assert game.digest(live)==game.read(baseline/'desktop-installation.json')['installedAssemblySHA']
    old = game.read(baseline/'asset.json')['asset'].encode('ascii')
    contents = live.read_bytes()
    assert contents.count(old)==1
    table.write_bytes(contents.replace(old,asset.encode('ascii')))

def scope():
    paths = [plan.SOURCE/'WayfarerRuntime/Private'/name for name in ('WayfarerOuterArt.cpp','WayfarerCavern613Audit.inl')]
    paths += [table,game.host/'Content'/(asset[6:]+'.uasset'),Path(__file__),Path(__file__).with_name('crew_module_asset.py'),
              'Tools/UI298/release.py','Tools/Session370/capture.py','Tools/Workflow/plan.py']
    normal.mkdir(exist_ok=True)
    result=plan.create(paths,task='MAIN626',publish=True,impacts=['visual'],baseline=baseline/'normal/static.json',
        scope_review='One private, noncolliding berth visual replaces the old north wall. Original site transforms, two materials and collision owners are retained. Inspect on the installed route under its original exposure.')
    game.write(normal/'acceptance-plan.json',result)
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in desktop_capture.states])

def capture(height):
    desktop_capture.out,desktop_capture.normal=out,normal
    desktop_capture.capture(height)

if __name__=='__main__':
    observe_stop_request()
    action=sys.argv[1] if len(sys.argv)>1 else 'prepare'
    if action in ('720','1080'):capture(int(action))
    else:{'prepare':prepare,'assembly':assembly,'plan':scope}[action]()
