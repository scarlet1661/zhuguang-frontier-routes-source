"""MAIN186: read-only CPU review of delivered concept packages. No engine/GUI/save access."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ctypes
import hashlib
import importlib.util
import itertools
import json
import math
from pathlib import Path
import sys
from datetime import datetime
sys.dont_write_bytecode = True
if os.name == 'nt':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if ctypes.windll.shell32.IsUserAnAdmin():
        raise SystemExit('Refusing elevated token')
import numpy as np
from PIL import Image

LAB = Path(__file__).resolve().parents[1]
ROOT = LAB.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art'
OUT = LAB / 'Automation/Evidence/ConceptReview186-20261026'
GP = ART / 'ART-GP-007-interceptor-concept/staging'
WORLD = ART / 'ART-FUT-WORLD-01-proposal/staging'
EXPECTED = {
    GP: ('1758b58224f1bc386185ec3a8a7cc69a5b1d0e55b30c20ab9ec9ddae0e282f14', 72),
    WORLD: ('5f6a0f451141e3154e3d0d78f3f71cfbf144dd3882120255107e91da51814f60', 10),
}

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def package(p):
    expected_hash, count = EXPECTED[p]
    assert sha(p/'SHA256SUMS.txt') == expected_hash
    entries = {}
    for row in (p/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        digest, rel = row.split(maxsplit=1)
        rel = rel.lstrip('*')
        target = (p/rel).resolve()
        assert target.is_relative_to(p.resolve()) and rel not in entries
        assert sha(target) == digest, rel
        entries[rel] = digest
    actual = {str(x.relative_to(p)).replace('\\','/') for x in p.rglob('*') if x.is_file()}
    assert len(entries) == count and actual == set(entries) | {'SHA256SUMS.txt'}
    fl = read(p/'FILELIST.json')
    assert fl['count'] == len(fl['files']) == count-1
    for item in fl['files']:
        assert entries[item['file']] == item['sha256']
        assert (p/item['file']).stat().st_size == item['bytes']
    assert {i['file'] for i in fl['files']} == set(entries)-{'FILELIST.json'}
    m = read(p/'manifest.json')
    assert m['conceptOnly'] is True and m['installable'] is False and m['unrealVerified'] is False
    forbidden = {'.uasset','.umap','.fbx','.blend','.dll','.exe'}
    assert not any(Path(n).suffix.lower() in forbidden for n in actual)
    return dict(path=str(p.relative_to(ROOT)), sha256Sums=expected_hash, shaEntries=count,
                actualFiles=len(actual), filelistEntries=fl['count'], inventoryMatches=True,
                conceptOnly=True, installable=False, unrealVerified=False, fileHashes=entries)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT/'review.json').exists():
        raise RuntimeError('Completed receipt exists; do not overwrite prior evidence')
    packs = {p.parent.name: package(p) for p in EXPECTED}
    print('package integrity checked', flush=True)
    deps = []
    for d in read(GP/'manifest.json')['dependencies']:
        p = ROOT/d['path']
        if d['path'].startswith('Starship-Unity-Lab/'):
            deps.append(dict(id=d['id'], status='not-read-protected-Unity-backup', declared=d['sha256']))
            continue
        actual = sha(p)
        assert actual == d['sha256'], d['id']
        deps.append(dict(id=d['id'], status='hash-matched', sha256=actual))
    # Explicit dependency resolution; keep shorthand and rolling docs separate.
    wm = read(WORLD/'manifest.json')
    world_dependencies = []
    q = ART/'ART-GP-006D-qinghe-terrain-material'
    known = {
        'ART-GP-006D .../staging/data/texture-stats.json': q/'staging/data/texture-stats.json',
        'ART-GP-006D .../staging-r4/data/glass-water-params.json (G1)': q/'staging-r4/data/glass-water-params.json',
        'ART-GP-006D .../staging-r4/SHA256SUMS.txt': q/'staging-r4/SHA256SUMS.txt',
        'msyh.ttc': Path('C:/Windows/Fonts/msyh.ttc'),
    }
    for group, entries in wm['dependencies'].items():
        for name, digest in entries.items():
            p = known.get(name, ROOT/name)
            current = sha(p)
            rolling = group.startswith('design')
            assert rolling or current == digest, name
            world_dependencies.append(dict(declaredPath=name, resolvedPath=str(p), declared=digest,
                actual=current, matches=current==digest, rollingDocument=rolling))
    spec = importlib.util.spec_from_file_location('gp007_review_helper', GP/'source/gp007_common.py')
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)  # Reviewed pure definitions/constants; no main, writes or process launch.
    work = ART/'ART-FUT-TRANSIT-01-concept/work'
    k = c.k01(str(work/'k01_tris.npz'), str(work/'k01.json'))
    model, tags = c.soup(c.interceptor())
    bounds = np.ptp(model.reshape(-1,3), axis=0).tolist()
    assert np.allclose(bounds,[9.6,17.35,3.92])
    ladder = read(GP/'data/id-ladder.json')
    rows = list(ladder['distanceM'].values())
    ladder_results=[]
    for (tri,v),row in zip([(model,(.75,.55,.45)),(model,'front'),(model,'rear'),(k,(.75,.55,.45))], rows):
        projected=tri.reshape(-1,3)@c.view(v).T
        extent=max(np.ptp(projected[:,0]),np.ptp(projected[:,1]))
        calculated={str(px):round(extent*960/px) for px in [128,64,32,16,8]}
        assert calculated==row
        ladder_results.append(dict(projectedExtentM=extent, distanceM=calculated))
    icons = read(GP/'icons/icons.json')
    keys=[i['key'] for i in icons]
    assert len(set(keys))==len(keys)==26
    icon_results={}
    for size in [48,64]:
        alphas={}; edges={}
        for key in keys:
            im=Image.open(GP/f'icons/{size}/{key}.png')
            assert im.mode=='RGBA' and im.size==(size,size)
            a=np.asarray(im.getchannel('A'))
            assert a.max()>0 and a.min()==0
            edge_max=int(max(a[[0,-1],:].max(),a[:,[0,-1]].max()))
            if edge_max: edges[key]=edge_max
            alphas[key]=a
        assert all(not np.array_equal(alphas[a],alphas[b]) for a,b in itertools.combinations(keys,2))
        icon_results[str(size)]=dict(count=len(alphas), uniqueAlphaMasks=True, edgeMaxAlphaNonzero=edges,
                    note='Nonzero edges are measured, not an import failure. Armed tips need padding before atlas/filtering use; alpha 3 tails alone are minor resampling residue.')
    print('icons and projected-size formula checked', flush=True)
    # Shared frame, shared camera: shape only, no darkening, no crop/scale confound.
    states={s:c.soup(c.interceptor(guns='stowed' if s=='disabled' else 'deployed',
            damage=None if s=='intact' else s))[0] for s in ['intact','damaged','disabled']}
    r=c.view((.75,.55,.45))
    proj=model.reshape(-1,3)@r.T
    scale=512/max(np.ptp(proj[:,0]),np.ptp(proj[:,1]))
    _,base,_,frame=c.render(states['intact'],r,scale,pad=4)
    masks={'intact':base}
    for state in ['damaged','disabled']:
        masks[state]=c.render(states[state],r,scale,frame=frame)[1]
    shape_evidence={}
    for px in [128,64,32,16]:
        size=(px, max(1,round(base.shape[0]*px/base.shape[1])))
        downs={s:np.asarray(Image.fromarray(a.astype(np.uint8)*255).resize(size,Image.Resampling.BOX),float)/255
               for s,a in masks.items()}
        shape_evidence[str(px)]={s:dict(absoluteCoverageDifferencePixelArea=float(np.abs(downs['intact']-downs[s]).sum()),
                    pixelsChangedAboveHalfAlpha=int(np.count_nonzero(np.abs(downs['intact']-downs[s])>.5)))
                    for s in ['damaged','disabled']}
    # Reproduce the explicitly approximate author top-map; then compare matched current reference.
    all_tri=np.load(work/'k01_tris.npz')['tris'].astype(np.float64)
    ob=read(work/'k01.json')['objects']
    membership=read(LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json')['objects']
    active={(o['referenceObject'],o['collection']) for o in membership if o['currentImportedAndBound']}
    ids=[];offset=0;omitted=[]
    for o in ob:
        n=o['triangles']
        if (o['name'],o['collections'][0]) in active:
            ids.extend(range(offset,offset+n))
            if o['collections'][0] not in c.KEEP:
                omitted.append(dict(name=o['name'],collection=o['collections'][0],triangles=n))
        offset+=n
    assert offset==len(all_tri)
    occ=read(GP/'data/turret-occlusion.json')
    turret={}
    for label,tri in [('authorExportOnly',k),('matchedCurrentReference',all_tri[ids])]:
        _,cov,z,(umin,vmax,_,_)=c.render(tri,c.view('top'),10,pad=0)
        ii,jj=np.nonzero(cov); y=umin+(jj+.5)/10; x=-(vmax-(ii+.5)/10); z=z[ii,jj]
        result={}
        for name,old in occ['candidates'].items():
            rad=np.hypot(x,y-old['yM']); seat=rad<=.8
            zmax=float(z[seat].max());zmin=float(z[seat].min()); pivot=zmax+1
            mask=np.full(180,-90.); keep=rad>.9
            az=np.degrees(np.arctan2(x[keep],y[keep]-old['yM']))%360
            elev=np.degrees(np.arctan2(z[keep]-pivot,rad[keep]))
            np.maximum.at(mask,(az//2).astype(int),elev)
            measured=dict(baseTopZM=round(zmax,3),baseUnevenM=round(zmax-zmin,3),pivotZM=round(pivot,3),
                          maxMaskDeg=round(float(mask.max()),1),maskElevationDeg=[round(float(v),1) for v in mask])
            if label=='authorExportOnly':
                assert all(measured[key]==old[key] for key in measured)
            result[name]=measured
        turret[label]=dict(triangles=len(tri),candidates=result)
        print('CPU top-map checked: '+label,flush=True)
    write(OUT/'gp007-missing-current-reference.json',omitted)
    # WORLD metric reproduction from delivered pixels, no procedural regeneration.
    board=Image.open(WORLD/'boards/WORLD-01-far-silhouettes.png').convert('RGB')
    wd=read(WORLD/'data/world-01-proposal.json')
    author=next(v for key,v in wd.items() if key.startswith('silhouetteDistinctness'))
    reduced={}
    for idx,region in enumerate(wd['regions']):
        if region['id']=='anomaly':continue
        crop=board.crop((12,44+idx*326,972,344+idx*326))
        reduced[region['id']]=np.asarray(crop.resize((64,20),Image.Resampling.BOX),float)/255
    metrics={}
    for a,b in itertools.combinations(reduced,2):
        diff=np.abs(reduced[a]-reduced[b]);key=a+'~'+b
        assert round(float(diff.mean()),3)==author[key]
        # Fixed upper 30% strip: intentionally sky-dominated, not a semantic object mask.
        metrics[key]=dict(meanAbsoluteRGBDifference=float(diff.mean()),
            upper30PercentStripContributionToTotalDifference=float(diff[:6].sum()/diff.sum()),
            upperStripMeanDifference=float(diff[:6].mean()))
    # All recorded production artifacts remain frozen; do not enumerate saves/Unity.
    baseline=read(LAB/'Automation/Evidence/QingheR5-20261026/20261026-222711-68c63f4a/production-after.json')
    changed=[rel for rel,digest in baseline.items() if not (LAB/rel).is_file() or sha(LAB/rel)!=digest]
    assert not changed, changed
    # Recheck source files after reviewed helper calls; no pycache permitted.
    for p in EXPECTED:
        assert package(p)==packs[p.parent.name]
    review=dict(task='MAIN186',time=datetime.now().astimezone().isoformat(),
        status='CPU review complete; concepts retained provisionally; focused evidence corrections required',
        packages=packs,dependencies=deps,worldDependencies=world_dependencies,
        gp007=dict(boundsXYZM=bounds,referenceTriangles=len(k),exampleFovOnly=True,projectedSizeFormula=ladder_results,
            iconChecks=icon_results,damageShapeSharedFrame=shape_evidence,turretApproximateTopMap=turret,
            omittedMatchedObjects=len(omitted),omissionDetail='gp007-missing-current-reference.json',
            oldJCAProjectedSweep=dict(t2AxisYM=-3,oldJcaFrontYM=-4.5,projectedGapM=1.5,barrelRadiusM=1.8,
                overlapInProjectionM=.3,scope='XY projection only; not a 3D collision result. Ring alone does not overlap.'),
            geometryScope='Read-only reference identities matched to SourceData; not native mesh equivalence, continuous sweep, firing arc or thermal clearance'),
        world=dict(metricReproduced=True,metric=metrics,
            interpretation='Whole-image RGB appearance difference, not shape-only recognition evidence. Upper strip is sky dominated, not semantic segmentation.'),
        protection=dict(productionFilesUnchanged=len(baseline),sourcePackagesUnchanged=True,
            unityAccessed=False,personalSaveAccessed=False,desktopChanged=False),
        engineRun=False,gpuUsed=False,artInstalled=False,newGameplayStageStarted=False,activeBackgroundTasks=[],
        findings=[],limitations=['CPU static concept only; no runtime HUD, TAA, depth or motion verification',
            'Current headless/native and full-game evidence belongs to MAIN184/MAIN183, not these concepts',
            'No weapons values, sockets, collisions or production dimensions frozen'])
    write(OUT/'review.json',review)
    compact_turret={label:{name:{f:values[f] for f in ['baseTopZM','baseUnevenM','maxMaskDeg']}
                   for name,values in result['candidates'].items()} for label,result in turret.items()}
    print(json.dumps(dict(result='CPU evidence written',path=str(OUT),productionUnchanged=len(baseline),
              damageShape=shape_evidence,turret=compact_turret),ensure_ascii=True),flush=True)

if __name__=='__main__':
    main()
