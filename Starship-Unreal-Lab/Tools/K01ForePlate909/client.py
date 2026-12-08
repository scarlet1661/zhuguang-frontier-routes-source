from pathlib import Path
import sys,os,math,re
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import client as prev
from K01ForeFootShip899.stage import client,art,game,setup
OUT=art.EVIDENCE/HERE.name

def build():
    base=prev.OUT/'observer'
    old=game.read(base/'build.json')
    owner=prev.lamp.basis.observe.OWNER
    code=base/'WayfarerMechanisms.cpp'
    assert game.digest(code)==old['sourceHashes']['WayfarerRuntime/Private/WayfarerMechanisms.cpp']
    observer=base/Path(owner).name
    assert game.digest(observer)==old['sourceHashes'][owner]
    src=code.read_text('utf8')
    old_expr='-FVector2D(38.,0.);'
    assert src.count(old_expr)==1
    src=src.replace(old_expr,'-FVector2D(38.,0.)+FVector2D(0.,1.5*Phase(Landing,.74,1.));')
    dest=OUT/'observer'/code.name;dest.parent.mkdir(exist_ok=True)
    dest.write_text(src,encoding='utf8')
    with art.background_scope(OUT,task='Build isolated shoe endpoint compensation'):
        prev.lamp.build_observer(observer.read_text('utf8'),dest.parent,dest)

def stage():
    base=Path(game.read(prev.OUT/'selected-assets.json')['directory'])/'mounted'
    assert base.parent.name==game.read(prev.OUT/'result.json')['bundle']
    with art.background_scope(OUT,task='Import, reopen and cook trapezoidal sole'):
        client.stage_rows(game.read(HERE/'model/manifest.json')['parts'],HERE/'model',OUT,base,'z'*78+'K01ForePlate909_77_P')

def film():
    os.environ.update(WF_GEAR907_PASS='motion',WF_GEAR907_FRONT='1',WF_GEAR907_BAY='0')
    old=Path(game.read(prev.OUT/'result.json')['directory'])
    samples=game.read(old/'phase-110.json')['presentationMetrics']['samples']
    files=[s['file'] for s in samples]
    asset=game.read(HERE/'model/manifest.json')['parts']['SM_K01_Box_Shoe']
    poses=game.read(OUT/'expected-poses.json')
    def vec(s):return [float(x) for x in re.findall(r'=([-\d.]+)',s)]
    def verify(m):
        assert m['passed'] and m['normalEntry'] and m['normalSessionUnchanged']
        for s,b in zip(m['samples'],samples,strict=True):
            for k in ('file','camera','rotation','fov','exposure','landing','lightCd','frontCd','bayCd','frontPos','bayPos','vpWidth','vpHeight'):
                assert s[k]==b[k],(s['file'],k)
            assert set(s['meshParts'])==set(b['meshParts'])
            for name,row in s['meshParts'].items():
                original=b['meshParts'][name]
                key=name.removeprefix('BayGear')
                if key=='Shoe':assert row['triangles']==asset['triangles']!=original['triangles']
                else:assert row['triangles']==original['triangles']
                dynamic={'triangles','location','rotation'}
                assert all(row[k]==original[k] for k in row.keys()-dynamic)
                if key not in ('Shoe','Box','Fork','Brace','BraceSlide','Rocker','SlideBlock') or s['landing']<=.74:
                    assert all(row[k]==original[k] for k in ('location','rotation'))
                else:
                    target=poses[str(round(s['landing']*200))][key]
                    assert math.dist(vec(row['location']),target['loc'])<.055
                    pitch,yaw,roll=map(math.radians,vec(row['rotation']))
                    cp,cy,cr=map(math.cos,(pitch,yaw,roll));sp,sy,sr=map(math.sin,(pitch,yaw,roll))
                    assert math.dist((cp*cy,cp*sy,sp),target['forward'])<.0004,(key,s['file'])
                    assert math.dist((-cr*sp*cy-sr*sy,cy*sr-cr*sp*sy,cr*cp),target['up'])<.0004
    dest=Path(game.read(OUT/'selected-assets.json')['directory'])/'mounted'
    report=game.read(OUT/'observer/build.json');binary=OUT/'observer'/report['binary']
    assert game.digest(binary)==report['sha256']
    folder=OUT/'shipping'/dest.parent.name/'720'
    symbols=Path(game.read(prev.BASE/'playable.json')['executable']).with_suffix('.pdb')
    with art.background_scope(OUT,task='Capture the new landing plate with matched lighting and motion'):
        if not (folder/'phase-110.json').exists():
            game.capture('Distribution725',binary=binary,folder=folder,bundle_dir=dest,seed=art.SEED,base_version=821,
                height=720,fixed_step=True,expected_images=files,distribution_check=verify,shipping_symbols=symbols)
        ph=game.read(folder/'phase-110.json');verify(ph['presentationMetrics'])
        assert ph['passed'] and ph['actualPackagedClient'] and not any(ph[k] for k in ('nativeWindow','osInput','personalSaveAccessed'))
        assert {p.name for p in folder.glob('*.png')}==set(files)
        game.write(OUT/'result.json',dict(directory=str(folder),before=str(old),frames=len(files),bundle=dest.parent.name))

if __name__=='__main__':
    setup()
    {'build':build,'stage':stage,'film':film}[sys.argv[1]]()
