"""A temporary work light in the unchanged, parked MAIN903 Shipping scene."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootShip899.stage import setup,art,game
from K01RoofTurret841Scope import capture as basis
OUT=art.EVIDENCE/HERE.name
RIG=art.EVIDENCE/'K01ForeFootYoke903'
ORIGINAL_OBSERVER=art.EVIDENCE/'K01ForeFootBay900/shipping-build'
LEVELS=(2,7,22,70,180)
VIEWS=('side','toe','hinge')
FILES=['side-off.png']+[f'{view}-{cd}.png' for view in VIEWS for cd in LEVELS]
def observer():
    key=basis.observe.OWNER
    source=(ORIGINAL_OBSERVER/Path(key).name).read_text('utf8')
    start=source.index('        const int SampleCount=31;')
    end=source.index('        Pilot.Camera->bUsePawnControlRotation',start)
    code=(HERE/'shots.inl').read_text('utf8')
    source=source[:start]+code+'\n'+source[end:]
    start=source.index('            Name=Step<=20 ?')
    end=source.index('Images.Add(V(Make(',start)
    source=source[:start]+'''            Name=Step==0 ? TEXT("side-off.png") : FString::Printf(TEXT("%s-%d.png"),ViewNames[EyeId],int(Cd));
            '''+source[end:]
    source=source.replace('if (++Warm<(Step==0 ? 90 : 5))','if (++Warm<(Step==0 ? 90 : 24))')
    marker='{"exposure",Exposure},{"landing",LandingSample}'
    assert source.count(marker)==1
    source=source.replace(marker,marker+',{"lightCd",Lamp->Intensity},{"lampPosition",Lamp->GetComponentLocation().ToString()},{"lightShadows",Lamp->CastShadows!=0}')
    source=source.replace('if (++Step==SampleCount) {','if (++Step==SampleCount) {\n            Lamp->DestroyComponent();')
    return build_observer(source,OUT/'observer')

def build_observer(source,folder,mechanism=None):
    key=basis.observe.OWNER
    folder.mkdir(parents=True,exist_ok=True)
    srcroot=art.LAB/'Plugins/WayfarerRuntime/Source'
    pins={k:art.LAB/v for k,v in game.read(art.NORMAL/'acceptance-plan.json')['options']['baseline_sources'].items()}
    hdr='WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
    pins[hdr]=art.EVIDENCE/'K01Cowl834/observer'/Path(hdr).name
    owner='WayfarerRuntime/Private/WayfarerMechanisms.cpp'
    pins[owner]=RIG/'shipping-build'/Path(owner).name
    pins[key]=ORIGINAL_OBSERVER/Path(key).name
    hashes=game.read(RIG/'shipping-build/build.json')['sourceHashes'].copy()
    assert all(game.digest(pins.get(k,srcroot/k))==h for k,h in hashes.items())
    if mechanism is not None:
        pins[owner]=mechanism
        hashes[owner]=game.digest(mechanism)
    path=folder/Path(key).name
    path.write_bytes(source.encode('utf8'));pins[key]=path;hashes[key]=game.digest(path)
    report=folder/'build.json'
    if not report.exists() or game.read(report)['sourceHashes']!=hashes:
        game.guard.idle(basis.H)
        with art.exterior.reserve('build'):basis.observe.build(folder,809,isolated_sources=pins)
    built=game.read(report);assert built['hostRestored'] and built['sourceHashes']==hashes
    binary=folder/built['binary'];assert game.digest(binary)==built['sha256'];return binary
def main():
    bundle=Path(game.read(RIG/'selected-assets.json')['directory'])
    assert game.digest(bundle/'mounted/files.json')==game.read(RIG/'playable.json')['bundleSha256']
    old=game.read(RIG/'shipping'/bundle.name/'720/phase-110.json')['presentationMetrics']['samples'][0]
    def validate(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        rows=m['samples'];assert [r['file'] for r in rows]==FILES
        for i,r in enumerate(rows):
            assert r['lightCd']==(LEVELS[(i-1)%len(LEVELS)] if i else 0) and r['lightShadows']
            for k in ('exposure','landing','vpWidth','vpHeight','meshParts','dockedAt'):assert r[k]==old[k],k
            if i<=len(LEVELS):
                for k in ('camera','rotation','fov'):assert r[k]==old[k],k
    with art.background_scope(OUT,task='Photograph one temporary work light on the parked MAIN903 foreleg'):
        binary=observer();symbol=binary.with_suffix('.pdb')
        if not symbol.exists():symbol=Path(game.read(RIG/'playable.json')['executable']).with_suffix('.pdb')
        folder=OUT/'shipping'/game.digest(binary)[:12]/'720'
        if not (folder/'captures.json').is_file():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=bundle/'mounted',seed=art.SEED,base_version=821,height=720,fixed_step=True,expected_images=FILES,distribution_check=validate,shipping_symbols=symbol)
        ph=game.read(folder/'phase-110.json');validate(ph['presentationMetrics'])
        assert ph['actualPackagedClient'] and not any(ph[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        doc=game.read(folder/'captures.json');assert all(game.digest(folder/f)==doc['images'][f] for f in FILES)
        game.write(OUT/'result.json',dict(directory=str(folder),assetBundle=bundle.name,lightOnly=True))
if __name__=='__main__':setup();main()
