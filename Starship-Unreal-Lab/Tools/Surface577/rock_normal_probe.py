"""Reuse the guarded diagnostic runner; two 720p images, never installed."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,ref
import glass_probe as g

g.O=E/'rock-normal-probe-r2'
g.P=Path(__file__).with_name('rock_normal_observer.inl')
g.STATIC=E/'normal-r1/static.json'
g.SEED=L/'Automation/Evidence/Relay435/native/20261110-190919-990478/online-at-hub.json'
g.NAMES=['rock-p2-normal','rock-flat-normal']
H=E/'release-r7-before/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerExteriorPresentation411.h'
PORTS=E/'pad-material/before/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterPorts.cpp'

def identity():
    s=read(g.STATIC)
    assert s['passed'] and s['version']==577 and not s['testOnly']
    assert Path(s['root']).resolve()==(L/'Builds/Wayfarer-Playable-577-r1/Windows').resolve()
    return dict(task='MAIN577 rock normal diagnostic',testOnly=True,base=ref(g.STATIC),
        probe=ref(g.P),driver=ref(Path(__file__)),runner=ref(Path(g.__file__)),seed=ref(g.SEED),
        retainedShipBindings=ref(H),retainedOuterPorts=ref(PORTS),variants=['rejected-p2-normal','engine-flat-normal'],
        scope='Immutable r1 P2 geometry/BC/ORM/light/exposure; only transient MI Normal changes during held near-approach pair.',
        captureBudget=2,personalSaveAccessed=False,installed=False)

def edit(name,raw):
    if name=='WayfarerSurface577Audit.inl':return g.P.read_bytes()
    if name=='WayfarerExteriorPresentation411.h':return H.read_bytes()
    if name=='WayfarerOuterPorts.cpp':return PORTS.read_bytes()
    assert name=='WayfarerPackageAudit.cpp'
    return b'#include "Materials/MaterialInstanceDynamic.h"\n#include "Engine/Texture.h"\n'+raw

def check(p):
    m=p['presentationMetrics']
    assert p['passed'] and m['passed'] and m['testOnly'] and m['rockNormalProbe']
    assert m['normalEntry'] and m['restored'] and m['sessionHeldForPair']
    assert not p['personalSaveAccessed'] and not p['nativeWindow'] and not p['osInput']
    assert [x['file'] for x in m['samples']]==[n+'.png' for n in g.NAMES]
    a,b=m['samples'];assert not a['flat'] and b['flat']
    assert a['normal']=='/Game/World428/Surface577R1/Textures/T_W14_RockFace_N.T_W14_RockFace_N'
    assert b['normal']=='/Engine/EngineMaterials/FlatNormal.FlatNormal'
    for k in ('baseColor','orm','mesh','transform','collision','camera','rotation','fov','exposure','state'):
        assert a[k]==b[k],k

def build():
    g.O.mkdir(parents=True,exist_ok=True);out=g.O/'build';out.mkdir(exist_ok=True)
    assert not (out/'build.json').exists()
    write(g.O/'inputs.json',identity())
    sys.path.insert(0,str(L/'Tools/Patrol334'));import flight_audit as b
    b.OUT=out
    b.build(prepare=identity,audit=L/g.SOURCE/'Private/WayfarerPatch323Audit.inl',
        edit_names={'WayfarerSurface577Audit.inl','WayfarerPackageAudit.cpp','WayfarerExteriorPresentation411.h','WayfarerOuterPorts.cpp'},
        edit_source=edit,marker='normal577 single texture switch')

g.identity=identity;g.check=check
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='capture':
        assert sys.argv[2]=='720','One diagnostic resolution; no redundant 1080 run.'
        g.capture(720)
    else:raise ValueError(sys.argv[1])
