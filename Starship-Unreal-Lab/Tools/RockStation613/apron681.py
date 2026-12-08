"""Cook a pad-only overlay, then fly the released client in an independent save."""
import os
import shutil
import sys
from pathlib import Path
from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out = game.lab / 'Automation/Evidence/Apron681'
release = out.parent / 'Foreground665'
slot = Path('World428/PadSurface577/MI_W14_Berth')
private = '/Game/World428/Apron681/'
deps = [private + n for n in ('M_W11_Apron', 'T_W11_Apron_BC', 'T_W11_Apron_ORM', 'T_W11_Apron_N')]

def prepare():
    ref = game.read(release/'normal/packaged-world/review.json')['actual']
    table = Path(ref['path'])
    assert game.digest(table) == ref['sha256']
    original = game.host/'Content'/slot.with_suffix('.uasset')
    before = game.lab/'Content'/slot.with_suffix('.uasset')
    baseline = game.digest(before)
    assert baseline == 'adffc07c1ae341b32ce634053a70f4d5fddf118c996c42bd4a103ceff31abdf8'
    assert game.digest(original) == baseline
    for suffix in ('BC','ORM','N'):
        assert (out/'art'/('T_W11_Apron_'+suffix+'.png')).is_file()
    candidate = out/'candidate-MI_W14_Berth.uasset'
    game.guard.idle(game.host)
    try:
        for phase in ('stage','reopen'):
            env = dict(os.environ, WF_APRON_LAB=str(game.lab), WF_APRON_PHASE=phase, WAYFARER_COMMANDLET='1')
            args = [str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript', '-script='+str(Path(__file__).with_name('apron681_material.py')), *game.guard.FLAGS]
            with reserve('texture'):
                game.run_tool(args, game.host, phase, out, env)
            assert game.read(out/(phase+'.json'))['isolated']
        shutil.copy2(original, candidate)
        game.write(out/'asset.json', {'asset': '/Game/'+slot.as_posix()})
        game.bundle(out, slot, 'Apron681Cook', assembly=game.read(table), extra_assets=deps)
    finally:
        assert game.digest(before) == baseline
        if game.digest(original) != baseline:
            if (out/'stage.json').exists() and candidate.exists():
                assert game.digest(original) == game.digest(candidate)
            shutil.copy2(before,original)
    assert game.digest(original) == baseline and game.read(out/'bundle/assembly.json') == game.read(table)
    game.write(out/'restore.json', {'hostRestored': True, 'installedSHA': baseline, 'candidateSHA': game.digest(candidate)})

def capture(h):
    from desktop_capture import metrics
    from mouth624_review import same_view
    assert game.read(out/'restore.json')['hostRestored']
    s = game.read(release/'normal/static.json')
    exe = Path(s['exe'])
    assert game.digest(exe) == s['hashes'][game.exe.as_posix()]
    folder = out/'shipping'/str(h)
    game.capture('Cavern615', binary=exe, folder=folder, bundle_dir=out/'bundle', height=h, base_version=665)
    old = release/'terminal/shipping'/str(h)
    def frame(path):
        route = game.read(path/'phase-108.json')['presentationMetrics']
        metrics(route)
        return next(s for s in route['samples'] if s['file']=='berth-wide.png')
    same_view(frame(old),frame(folder))
    game.write(folder/'comparison.json', {'sameView':True, 'baseline':str(old/'berth-wide.png'), 'baselineSHA':game.digest(old/'berth-wide.png'), 'candidateSHA':game.digest(folder/'berth-wide.png')})

def measure(h):
    """Estimate the size of a lit tie-down opening at the real camera pose."""
    import numpy as np
    from PIL import Image
    from beacon664_compare import ue_basis, xyz
    folder = out/'shipping'/str(h)
    shot = next(s for s in game.read(folder/'phase-108.json')['presentationMetrics']['samples'] if s['file']=='berth-wide.png')
    w = h*16//9
    eye = xyz(shot['siteCameraCm'])/100
    basis = ue_basis(xyz(shot['rotation'])) @ ue_basis(xyz(shot['siteRoot'].split('|')[1])).T
    def px(x, y):
        v = (np.array([x,y,-1.65])-eye) @ basis.T
        return np.array([w/2,h/2]) + w*.5/np.tan(np.deg2rad(shot['fov']/2))*v[1:]*[1,-1]/v[0]
    openings=[]
    for x in np.arange(-66.5,70,7):
        for y in (-35,35):
            p=px(x,y)
            if not (w*.05<p[0]<w*.42 and h*.43<p[1]<h*.65):
                continue
            axis=px(x+.8,y)-px(x-.8,y)
            cross=px(x,y+.33)-px(x,y-.33)
            depth=abs(axis[0]*cross[1]-axis[1]*cross[0])/np.linalg.norm(axis)
            openings.append({'stationMetres':[float(x),y], 'pixelCentre':p.round(1).tolist(),
                             'longAxisPx':round(float(np.linalg.norm(axis)),2),
                             'perpendicularWidthPx':round(float(depth),2)})
    ref=game.read(folder/'comparison.json')
    left=np.asarray(Image.open(ref['baseline']).convert('RGB')).astype(float)
    right=np.asarray(Image.open(folder/'berth-wide.png').convert('RGB')).astype(float)
    sample=np.s_[round(400*h/720):round(480*h/720),round(210*h/720):round(400*h/720)]
    luma=np.array([.2126,.7152,.0722])
    game.write(folder/'material-review.json',{'visibleBandSample':openings,'clearDeckMeanLumaBeforeAfter':[round(float((a[sample]@luma).mean()),2) for a in (left,right)]})

if __name__ == '__main__':
    observe_stop_request()
    if sys.argv[1] == 'prepare':
        prepare()
    elif sys.argv[1] == 'measure':
        measure(int(sys.argv[2]))
    else:
        capture(int(sys.argv[1]))
