"""Mount only the author's full-pad material pair on the MAIN701 Shipping baseline."""
import os
import shutil
import sys
from pathlib import Path

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve
from Workflow.builds import write

out = game.lab/'Automation/Evidence/Berth711/textures'
art = game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1/candidate-berth-floor-textures-p0'
slot = Path('World428/PadSurface577/MI_W14_Berth')
deps = ['/Game/World428/PadSurface577/'+n for n in ('M_W14_BerthLayout','T_W14_BerthLayout_BC','T_W14_BerthLayout_ORM')]
release = game.lab/'Automation/Evidence/YardBoom701/normal-r2'


def prepare():
    out.mkdir(parents=True, exist_ok=True)
    manifest = art/'SHA256SUMS.txt'
    assert game.digest(manifest) == '62effaf0fb679ffe4f1bea365f70ef71c83dfc56f431a72da917f564acb879d1'
    hashes = {name: sha for sha,name in (line.split(maxsplit=1) for line in manifest.read_text('utf-8-sig').splitlines())}
    script = art/'apply/berth_layout_material.py'
    for file in [script, *[art/'textures'/(Path(p).name+'.png') for p in deps[1:]]]:
        assert hashes[file.relative_to(art).as_posix()] == game.digest(file)
    table = game.read(release/'packaged-world/review.json')['actual']
    assert game.digest(Path(table['path'])) == table['sha256']
    installed = game.lab/'Content'/slot.with_suffix('.uasset')
    original = game.host/'Content'/slot.with_suffix('.uasset')
    candidate = out/original.name
    baseline = game.digest(installed)
    assert baseline == 'adffc07c1ae341b32ce634053a70f4d5fddf118c996c42bd4a103ceff31abdf8'
    assert game.digest(original) == baseline and original.stat().st_nlink == 1
    game.guard.idle(game.host)
    try:
        if (out/'reopen.json').is_file() and candidate.is_file():
            shutil.copy2(candidate,original)
        else:
            for phase in ('stage','reopen'):
                env = dict(os.environ, WF_BERTH_LAB=str(game.lab), WF_BERTH_OUT=str(out),
                           WF_BERTH_TEXTURES=str(art/'textures'), WF_BERTH_PHASE=phase, WAYFARER_COMMANDLET='1')
                args = [str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                        '-script='+str(script),*game.guard.FLAGS]
                with reserve('texture'):
                    game.run_tool(args,game.host,phase,out,env)
                assert game.read(out/(phase+'.json'))['isolated']
            shutil.copy2(original,candidate)
        game.write(out/'asset.json',dict(asset='/Game/'+slot.as_posix()))
        if not (out/'bundle/files.json').exists():
            game.bundle(out,slot,'Berth711TexturesCook',assembly=game.read(Path(table['path'])),extra_assets=deps)
    finally:
        assert game.digest(installed) == baseline
        if game.digest(original) != baseline:
            shutil.copy2(installed,original)
    assert game.digest(original) == baseline and game.read(out/'bundle/assembly.json') == game.read(Path(table['path']))
    game.write(out/'restore.json',dict(baseline=baseline,candidate=game.digest(candidate),hostRestored=True))


def capture(height):
    assert game.read(out/'restore.json')['hostRestored']
    folder = out/str(height)
    if not (folder/'captures.json').is_file():
        game.capture('Cavern615', folder=folder, bundle_dir=out/'bundle', height=height, base_version=701)
    base = game.lab/'Automation/Evidence/Bench706/baseline'/str(height)
    pair = []
    for directory in (base,folder):
        report = game.read(directory/'captures.json')
        assert report['clientSha256'] == game.read(release/'plan.json')['normalExecutableSHA']
        if directory == base:
            assert report['images']['berth-wide.png'] == game.digest(directory/'berth-wide.png')
        phase = game.read(directory/'phase-108.json')
        assert phase['passed'] and phase['presentationMetrics']['normalEntry']
        pair.append(next(s for s in phase['presentationMetrics']['samples'] if s['file']=='berth-wide.png'))
    assert all(pair[0][k]==pair[1][k] for k in ('camera','siteCameraCm','siteRoot','rotation','fov','phase','exposure','external','seated'))
    safety = game.read(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    game.write(folder/'comparison.json',dict(reference=str(base/'berth-wide.png'),
               referenceSHA=game.digest(base/'berth-wide.png'),candidateSHA=game.digest(folder/'berth-wide.png'),sameView=True))


def integrate():
    """Install dependencies before switching the project MI, preserving its old bytes."""
    review = game.read(out/'visual-review.json')
    assert review['acceptedForRelease']
    for height, receipt in review['captures'].items():
        assert game.digest(out/height/'berth-wide.png') == receipt['candidateSHA']
    game.guard.idle(game.lab)
    restore = game.read(out/'restore.json')
    previous = out/'rollback'/slot.with_suffix('.uasset').name
    previous.parent.mkdir(exist_ok=True)
    target = game.lab/'Content'/slot.with_suffix('.uasset')
    candidate = out/target.name
    assert game.digest(candidate) == restore['candidate']
    if not previous.exists():
        assert game.digest(target) == restore['baseline']
        shutil.copy2(target,previous)
    assert game.digest(previous) == restore['baseline']
    sources = [(game.host/'Content'/(path[6:]+'.uasset'),game.lab/'Content'/(path[6:]+'.uasset')) for path in deps]
    assert all(source.is_file() and (not dest.exists() or game.digest(dest)==game.digest(source)) for source,dest in sources)
    assert game.digest(target) in (restore['baseline'],restore['candidate'])
    for source,dest in sources+[(candidate,target)]:
        if dest.exists() and game.digest(dest)==game.digest(source):
            continue
        import tempfile
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as stream:
            temporary=Path(stream.name)
        try:
            shutil.copy2(source,temporary)
            assert game.digest(temporary)==game.digest(source)
            if dest == target:
                assert game.digest(dest)==restore['baseline']
                os.replace(temporary,dest)
            else:
                os.rename(temporary,dest)
        finally:
            temporary.unlink(missing_ok=True)
    write(out/'project-assets.json',{'rollbackMI':str(previous),'rollbackSHA':restore['baseline'],
          'assets':{p.relative_to(game.lab).as_posix():game.digest(p) for _,p in sources+[(candidate,target)]}})


if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1] == 'prepare':
        prepare()
    elif sys.argv[1] == 'integrate':
        integrate()
    else:
        capture(int(sys.argv[1]))
