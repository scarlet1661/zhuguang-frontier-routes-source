"""Offscreen comparison with P2 and a single berth flood on the fixed yard crane post."""
import sys
from pathlib import Path

from PIL import Image
from statistics import median

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
import release
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from mouth624_review import same_view
from whole_rock_berth_shadow import REGIONS, scaled
from Workflow.resource_budget import reserve


def main(height, candela):
    observe_stop_request()
    lab=game.lab
    world=lab/'Automation/Evidence/DriftCut719/whole-motherrock'
    base=world/'shipping-723/44a345da8929482c'
    sha='d901df5053a168acdfbe4921982f56a597462bd8a9b8dafd2327f743815ddd35'
    mesh=world/'private-import'/sha
    out=world/('berth-crane-light' if candela == 125000 else f'berth-crane-light-{candela}')
    out.mkdir(exist_ok=True)
    normal=lab/'Automation/Evidence/RobotDispatch723/normal-r1'
    pins={k:lab/v for k,v in game.read(normal/'acceptance-plan.json')['options']['baseline_sources'].items()}
    ref=game.read(base/'build.json')
    expected=ref['sourceHashes'].copy()
    root=lab/'Plugins/WayfarerRuntime/Source'
    key='WayfarerRuntime/Private/WayfarerOuterArt.cpp'
    audit='WayfarerRuntime/Private/WayfarerCavern613Audit.inl'
    pins[key],pins[audit]=root/key,root/audit
    assert all(game.digest(pins.get(k,root/k))==v for k,v in expected.items())
    raw=pins[key].read_bytes()
    anchor=b'        ServiceLamp({10000,-12200,8494}'
    assert raw.count(anchor)==1
    added=('        ServiceLamp({-3140,-6980,3180},{0,0,110},'+str(candela)+',14500,12,21,{1.f,.94f,.84f});').encode('ascii')
    edit=out/'WayfarerOuterArt.cpp'
    edit.write_bytes(raw.replace(anchor,added+b'\n'+anchor))
    pins[key]=edit
    expected[key]=game.digest(edit)
    if not (out/'build.json').exists():
        with reserve('build'):
            build(out,723,isolated_sources=pins)
    proof=game.read(out/'build.json')
    assert proof['hostRestored'] and proof['sourceHashes']==expected
    seed=lab/'Automation/Evidence/BerthContact641/terminal/shipping/720/crew-seed.json'
    sample=out/f'on-{height}'
    before=base/'isolated-p2-berth' if height==720 else out/f'off-{height}'
    for folder,build_dir,record in ((before,base,ref),(sample,out,proof)):
        exe=build_dir/record['binary']
        assert game.digest(exe)==record['sha256']
        if not (folder/'captures.json').exists():
            game.capture('Cavern615',binary=exe,folder=folder,bundle_dir=mesh/'voyage/bundle',height=height,
                         base_version=723,seed=seed,expected_rock_triangles=14640)
    shots=[]
    images=[]
    levels=[]
    for folder in (before,sample):
        phase=game.read(folder/'phase-108.json')
        m=phase['presentationMetrics']
        assert phase['actualPackagedClient'] and phase['passed'] and m['berthRockTriangles']==14640 and m['reason']=='returned to hub'
        assert m['berthRockPath']==game.read(mesh/'reopen.json')['asset']+'.SM_MotherRock'
        shots.append(next(s for s in m['samples'] if s['file']=='berth-wide.png'))
        img=folder/'berth-wide.png'
        assert game.digest(img)==game.read(folder/'captures.json')['images'][img.name]
        with Image.open(img) as im:
            gray=im.convert('L')
            levels.append({k:median(gray.crop(scaled(r,height)).tobytes()) for k,r in REGIONS.items()})
            images.append(im.crop(scaled((480,270,800,460),height)).convert('RGB'))
    same_view(*shots)
    w,h=images[0].size
    board=Image.new('RGB',(2*w,h))
    for i,img in enumerate(images):board.paste(img,(i*w,0))
    board.save(sample/'ship-off-on.png')
    game.write(sample/'comparison.json',dict(candela=candela,mountCm=[-3140,-6980,3180],targetCm=[0,0,110],
               before=str(before/'berth-wide.png'),after=str(sample/'berth-wide.png'),medianOffOn=levels))
    print(levels)


if __name__=='__main__':
    for height in map(int,sys.argv[2:]):
        main(height,int(sys.argv[1]))
