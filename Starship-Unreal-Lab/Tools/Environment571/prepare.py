"""Prepare read-only source/space constraints for MAIN571; never edits game assets."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
A = L.parent / 'Starship-Interior'
E = L / 'Automation/Evidence/Environment571'
P = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
AUTHOR = A / 'artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1'
CONTRACT = L / 'Docs/ArtContracts/ART-WORLD-14-belt-environment-main571.json'


def read(p):
    return json.loads(p.read_bytes())


def ref(p):
    return dict(path=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def write(p, value):
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def normal(v):
    length = math.sqrt(dot(v, v))
    return [x/length for x in v]


def cross(a, b):
    return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]


def main():
    assert not CONTRACT.exists(), 'Existing contract is immutable; inspect its current state.'
    E.mkdir(parents=True, exist_ok=True)
    stellar = (P/'WayfarerStellar.cpp').read_text('utf-8-sig')
    m = re.search(r'Add\(TEXT\("belt_mine"\),TEXT\(""\),FVector3d\(([^)]+)\),FVector3d\(([^)]+)\)', stellar)
    assert m
    origin, up = ([float(x) for x in group.split(',')] for group in m.groups())
    up = normal(up)
    seed = [0., 0., 1.] if abs(up[2]) < .9 else [1., 0., 0.]
    back = normal([seed[i] - up[i]*dot(seed, up) for i in range(3)])
    right = normal(cross(up, back))
    assert abs(dot(right, up)) < 1e-10 and abs(dot(cross(right, up), back)-1) < 1e-10
    fpath = (P/'WayfarerFlightPath.cpp').read_text('utf-8-sig')
    qnav = (P/'WayfarerQuantumNavigation.cpp').read_text('utf-8-sig')
    assert 'Gate=Position-LocalFrame.Back*50000.' in stellar
    assert 'FVector3d(0,0,-300)' in qnav
    assert 'Curve(B->QuantumGate,B->Frame.ToSystem(Legacy.Exit),{}, {}' in fpath
    # Both zero-velocity endpoint curves are collinear; the Bezier hull proves
    # the entire automatic arrival lies on this chord, not merely sampled points.
    route = dict(originSystemMetres=origin, right=right, up=up, back=back,
                 systemToSite='UE cm = 100 * (-dot(delta,Back), dot(delta,Right), dot(delta,Up))',
                 incomingChordUeCm=[[5000000, 0, 0], [30000, 0, 0]],
                 incomingSide='+X', oldFixedArrivalSide='-X',
                 proof='WayfarerFlightPath::Curve: V0=V1=0; six Bezier controls lie on the endpoint chord.',
                 localBerthing='Original MAIN425 keepClear boxes retained; new nearby support geometry still requires native vessel/rover sweep.',
                 validity='Source-derived automatic route. Manual deviations and final vessel-specific sweeps are not certified by this preparation.')
    write(E/'route-and-frame.json', route)

    reference = (P/'WayfarerWorldReference.cpp').read_text('utf-8-sig')
    bodies = []
    pattern = r'\{TEXT\("(agri_world|mining_moon|warm_giant)"\),\{([^}]+)\},\{\{.*?\}\},([0-9.]+)\}'
    for name, center_text, radius in re.findall(pattern, reference):
        center = [float(x) for x in center_text.split(',')]
        delta = [center[i]-origin[i] for i in range(3)]
        distance = math.sqrt(dot(delta, delta))
        diameter = 2*math.degrees(math.asin(float(radius)/distance))
        bodies.append(dict(id=name, distanceMetres=distance, angularDiameterDegrees=diameter,
                           projectedDiameterPixelsAt1080HFov76=1920*math.tan(math.radians(diameter/2))/math.tan(math.radians(38)),
                           siteDirection=normal([-dot(delta,back),dot(delta,right),dot(delta,up)])))
    assert len(bodies) == 3
    star = re.search(r':FVector3d\(([^)]+)\);', reference)
    assert star
    sun = [float(x) for x in star.group(1).split(',')]
    delta = [sun[i]-origin[i] for i in range(3)]
    sky = dict(bodies=bodies, starCenterSystemMetres=sun,
               siteDirectionToStar=normal([-dot(delta,back),dot(delta,right),dot(delta,up)]),
               note='现有坐标推算的视径，不是实拍亮度/可见性。不得把远天体放大成巨型背景；远景空间层次主要来自本站岩群。')
    write(E/'sky-reference.json', sky)

    assembly = L/'Content/World428/Data/assembly.json'
    pieces = [x for x in read(assembly)['pieces'] if x['site']=='belt_mine']
    old = read(L/'Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json')
    protected = dict(originalKeepClearCm=old['keepClearCm'],
        originalAssemblyBounds=[dict(id=x['id'],boundsUeCm=x['boundsUeCm']) for x in pieces],
        addedSceneryOnly=dict(transitAxisUeCm=[[-5000000,0,0],[5000000,0,0]],
             radiusCm=30000, role='New detached middle/far rocks only; preserves 300m lane-reference sections and ordinary camera space. This is an author exclusion buffer, not a replacement flight collider.'),
        nearAttachments=dict(scope='Original decks/rock surfaces within worksite, no moved base pieces',
             rule='Keep original approach/pad boxes and all current asset volumes clear. Intentional attachment penetration must be explicitly listed with triangle/contact points; no guessed anchors.'),
        warning='Existing original rocks may lie within the wider author scenery buffer; they are grandfathered, not to be moved. Buffers do not replace exact hull, cargo, or occlusion admission.')
    write(E/'protection.json', protected)
    write(E/'existing-scene.json', dict(source=ref(assembly), pieces=pieces,
          actorTransformConvention='Same as World428 assembly: location/basis in site-local UE cm. Engine applies imported mesh +90 yaw once after authored basis. Do not convert twice.',
          boundsSource='Existing released assembly; MAIN568 UV-only replacements keep bounds.'))

    assets = []
    src = A/'artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0'
    for mesh, triangles in [('RockMain',1280),('RockB',320),('RockC',320),('Boulder',80)]:
        name='SM_W04_Mine_'+mesh
        assets.append(dict(id=mesh, triangles=triangles, nativeAsset='/Game/World428/Finish568/Meshes/'+name,
                           native=ref(L/'Content/World428/Finish568/Meshes'/f'{name}.uasset'),
                           source=ref(src/'fbx'/f'{name}.fbx')))
    sources = [assembly,P/'WayfarerOuterArt.cpp',P/'WayfarerWorldReference.cpp',P/'WayfarerWorldStellar.cpp',
               P/'WayfarerStellar.cpp',P/'WayfarerQuantumNavigation.cpp',P/'WayfarerFlightPath.cpp',
               P/'WayfarerGameplayStellar.cpp',P/'WayfarerFlightSpace.cpp',
               L/'Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json',
               L/'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main570-review.json',
               src/'source/t3_scene.py',src/'SHA256SUMS.txt']
    source_rows=[ref(p) for p in sources]
    images=[]
    for rel in ('Automation/Evidence/Rock570/originals-for-claude.json',
                'Automation/Evidence/Framing569/normal-r1/visual-review.json'):
        path=L/rel;r=read(path)
        rows=r['images']
        if isinstance(rows,dict):rows=[dict(path=k,sha256=v) for k,v in rows.items()]
        for row in rows:
            p=Path(row['path']);assert ref(p)['sha256']==row['sha256']
            images.append(dict(path=str(p),sha256=row['sha256'],sourceIndex=ref(path),
                               role='fixed paired material camera' if 'Rock570' in rel else 'ordinary exterior flight framing, MAIN569'))
    write(E/'references.json',dict(assets=assets,sources=source_rows,images=images,
        reuse=dict(rockMaterial='/Game/World428/Finish568/MI_W13_RockMass',
                   looseMaterial='/Game/World428/Finish568/MI_W13_RockLoose',
                   authorTextureDirectory=str(src/'textures'),newTexturesAllowed=0)))

    views=read(L/'Docs/ArtContracts/ART-WORLD-13-belt-mine-rocks-main568.json')['references']['views']
    views=[x for x in views if x['id']!='overview']
    views.insert(0,dict(id='incoming-positive-x',eyeUeCm=[200000,0,1800],targetUeCm=[0,9000,800],fovH=76,
                  role='Source-derived incoming side composition camera, not a measured pilot camera; clearly label CPU proposal. Runtime default cockpit/exterior must still be inspected.'))
    layout_schema=dict(id='unique string',asset='one of four installed nativeAsset paths',
                       sourceSHA='matching source FBX SHA',locationUeCm='[x,y,z]',
                       xAxisUe='unit vector',yAxisUe='unit vector',zAxisUe='unit vector',
                       scale='positive uniform scalar',layer='middle|far',
                       boundsUeCm='transformed mesh AABB',role='one short author-only composition purpose',
                       proximity='approachable|background; engineering decides new collider/visibility policy')
    contract=dict(task='MAIN571',status='author-ready layout proposal; no runtime installation authorized by CPU result alone',
        goal='砾环完整环境样段：设施有依托，中景有区域，远景有层次；不能只给孤立大块模型加纹理。',
        baseline=dict(release=570,receipt=ref(L/'Automation/Evidence/Rock570/desktop-installation.json')),
        sourcePack=str(E),sourcePackHashes=[ref(E/n) for n in ('route-and-frame.json','sky-reference.json','protection.json','existing-scene.json','references.json')],
        authorDirectory=str(AUTHOR),main=dict(
            scope='One preferred layout of two to four uneven asteroid groups around belt_mine, using installed rocks. Keep negative-X material view AND actual positive-X incoming side readable.',
            budget=dict(newInstancesMax=64,visibleLOD0TrianglesMax=80000,newFBX=0,newTextures=0,newMaterials=0,uniformScaleRange=[.15,5.]),
            rangesMetres=dict(middle=[400,2000],far=[2000,12000]),
            delivery=['layout.json with all instance transforms, sources, SHA and bounds','one labelled plan with scale and original protected areas','two 720p before/after pairs: incoming-positive-x and berth-north; maximum four CPU rendered frames','readme with whole-scene benefit, instance/triangle budget, limits and author flags'],
            schema=layout_schema,views=views,
            appearance=['uneven clusters with clear gaps and different depths, not uniform scatter or a surrounding sphere',
                        'keep station destination and gate sightlines open; retain recognizable installed yellow machinery',
                        'distant rocks have actual positions; no camera-locked billboard belt, fake planet, extra sun, fog blanket or baked lighting',
                        'preserve existing scene; no extra light/exposure changes to claim benefit']),
        backup=dict(scope='DeckNorth and DeckSouth to existing mother-rock/support attachment feasibility, independent of new clusters',
                    delivery=['two-deck contact/gap table from actual triangle geometry','one preferred connection plan with endpoint triangles, span, clearances, reusable source and minimum missing pieces'],
                    noMeshThisRound=True,note='AABB gaps are leads only, not proof of surface contact. No arbitrary foundations or struts through existing solids.'),
        runtimeResponsibilities=['Codex owns actual route/vessel/rover sweep and manual reachable-geometry collision policy; no game changes by author',
                                 'Codex owns site activation and distance/LOD/culling; World428 legacy placement cap is 2km, do not relax it globally for 12km proposal',
                                 'Far/background geometry must not float with camera or pop at context switches; no save fields',
                                 'Final ordinary cockpit/exterior representative arrival/berth and unchanged lights/exposure, 720/1080, scoped screenshots <=12'],
        invariants=['ship and installed structure silhouettes/poses unchanged','original collider/berth/route/markers unchanged','private player saves never accessed','Unity and all frozen packages read-only','no retest/rework MAIN562-570 unchanged scope'],
        stop=dict(attemptsMax=2,longVideo=False,afterDelivery='Stop; engineering admission and proposed near supports are separate next decisions.',noBenefit='Report failure with same-view evidence rather than adding detail or brighter lighting.'),
        authorFlags=dict(installed=False,unrealVerified=False,gpuVerified=False))
    write(CONTRACT,contract)
    write(E/'preparation.json',dict(passed=True,contract=ref(CONTRACT),sourcePackFiles=contract['sourcePackHashes'],
          checks=['existing source/ordinary-image SHA verified','released four-rock identity reused','automatic arrival positive-X derived from source with collinear-control proof','coordinate basis orthonormal','three body angular sizes computed from actual definitions'],
          noCandidateYet=True,unrealRun=False,gpuRun=False,gameSourceChanged=False,personalSaveAccessed=False))
    print(json.dumps(dict(contract=str(CONTRACT),sha256=ref(CONTRACT)['sha256'],sources=len(source_rows),referenceImages=len(images),
                          bodies=[dict(id=x['id'],diameterDegrees=round(x['angularDiameterDegrees'],6)) for x in bodies]),ensure_ascii=False))


if __name__ == '__main__':
    main()
