"""Read-only MAIN258 prep-p1 acceptance. No engine/GPU; evidence outside packages."""
from pathlib import Path
import csv,hashlib,json,os,subprocess,sys,math
from World258Policy import body_view,solar_direction
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/prep-p1'
OUT=LAB/'Automation/Evidence/WorldPrep258-20261031'
EXPECTED='00e3e9550ba5ed32a23c5308580e8ded6ff7cc39c0e0de6e448f191b9389aa38'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def files():return {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}
def sums(p):return {l[66:]:l[:64] for l in p.read_text(encoding='utf-8-sig').splitlines() if l.strip()}
def decide():
    r=read(OUT/'independent-check.json');assert r['passed'] and files()==read(OUT/'package-after.json')
    p0=KIT.parent/'staging-p0';layout=read(p0/'data/system-layout.json')['proposed']
    prior=LAB/'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json'
    sun=read(prior)['sun'];terrain=LAB/'Automation/Evidence/QingheR5-20261026/review.json';q=read(terrain)
    assert q['variant']=='B, distance + pixel-footprint fade, analytic UV gradients' and q['sourceChecks']==211
    assert q['candidateAssets']==39 and q['productionUnchanged'] and q['formalArtInstalled'] is False
    checks=[]
    def check(name,ok):
        checks.append(dict(name=name,passed=bool(ok)))
        assert ok,name
    for a in (.001,.0799,.08,.0801,.1,.1199,.12,.1201,1.5999,1.6,1.6001,2.,2.3999,2.4,2.4001,90.,177.):
        d=6000000/math.sin(math.radians(a*.5));v=body_view(6000000,d,76,1920)
        check('physical angular size and partition '+str(a),v['valid'] and abs(v['angularDiameterDegrees']-a)<1e-9 and abs(sum(v['weights'].values())-1)<1e-12 and min(v['weights'].values())>=0 and v['radiusScale']==1)
    for a in (.08,.12,1.6,2.4):
        left=body_view(1,1/math.sin(math.radians((a-1e-7)*.5)),76,1920)['weights']
        right=body_view(1,1/math.sin(math.radians((a+1e-7)*.5)),76,1920)['weights']
        check('continuous tier boundary '+str(a),max(abs(left[k]-right[k]) for k in left)<1e-8)
    for args in [(0,10,76,1920),(10,10,76,1920),(10,9,76,1920),(1,10,float('nan'),1920),(1,10,76,0),(1,float('inf'),76,1920),(1,10,180,1920)]:
        check('invalid projection rejected '+str(args),not body_view(*args)['valid'])
    table=[]
    for port in layout['portSites']:
        ref=next(x for x in sun['ports'] if x['locationId']==port['locationId'])
        got=solar_direction(layout['star']['centerMetres'],port['frame']['origin'],port['frame'])
        check('sun direction '+port['locationId'],max(abs(x-y) for x,y in zip(got['lightForwardLocalUE'],ref['lightForwardLocalUE']))<1e-12)
        # Representation uses the same physical diameter at both resolutions/FOVs.
        for body in layout['bodies']:
            if body['id']=='primary_star':continue
            distance=math.dist(port['frame']['origin'],body['centerMetres']);views={}
            for name,fov,w in [('cockpit1080',76,1920),('cockpit720',76,1280),('external1080',52,1920),('external720',52,1280)]:
                views[name]=body_view(body['radiusMetres'],distance,fov,w)
            check('resolution-independent physical tiers '+port['locationId']+'/'+body['id'],all(v['valid'] and v['weights']==views['cockpit1080']['weights'] for v in views.values()) and abs(views['cockpit720']['unclippedOnAxisDiameterPixels']/views['cockpit1080']['unclippedOnAxisDiameterPixels']-2/3)<1e-12)
            table.append(dict(locationId=port['locationId'],bodyId=body['id'],distanceMetres=distance,views=views))
    probes=dict(task='MAIN258',passed=True,scope='Pure CPU representation reference, not runtime/GPU implementation',checks=checks,portBodies=table,
        source='Starship-Unreal-Lab/Tools/World258Policy.py',sourceSha256=sha(LAB/'Tools/World258Policy.py'))
    write(OUT/'representation-reference.json',probes)
    decisions={
        'D-sun-position':dict(status='confirmed_for_fixed_epoch_P1',decision='Use MAIN257 offset primary_star, not origin alternative',source='MAIN257'),
        'D-moon-parent':dict(status='confirmed_for_fixed_epoch_P1',decision='Use unchanged MAIN165 warm_giant as visual parent of mining_moon, not a new destination',source='MAIN257'),
        'D-ring-shadow':dict(status='deferred_optional_off',decision='Keep ring visual layer independently switchable and off by default. No ring shadow/daylight dependency for P1 core delivery. Fixed solar centre-ray checks are not finite-disc/time-dependent ring lighting.'),
        'M-warm_giant':dict(status='reuse_P0_body_candidate',decision='Use P0 bands/body data now; no need to wait for ring-shadow work. Ring layer remains optional and separable.'),
        'D-sun-light':dict(status='confirmed_contract_native_pending',decision='One existing selected DirectionalLight, same MAIN257 directions and inverse ship-attitude transform. Never spawn a per-port competing sun. No photometric/exposure rewrite.',source=str(prior.relative_to(ROOT)).replace('\\','/'),sha256=sha(prior)),
        'D-agri-terrain-material':dict(status='B_selected_isolated_candidate',decision='Reuse MAIN184 B with distance plus pixel-footprint fade and analytic UV gradients; A retained for diagnostics only. No new 2K generation or wholesale terrain replacement.',
            evidence=str(terrain.relative_to(ROOT)).replace('\\','/'),sha256=sha(terrain),nativeChecks=q['nativeChecks'],gpuVerified=q['gpuVerified'],installed=q['formalArtInstalled'],
            rollout='Only existing sample chunks have passed CPU/native checks; whole-port material rollout and temporal shimmer remain unverified.'),
        'D-body-render-path':dict(status='P1_data_contract_CPU_reference_only',decision='Camera-relative analytic sphere/depth representation owned by Codex; share physical body basis/projection across resolved body, phase disc and subpixel coverage. Do not require new cube-sphere meshes or six-face textures.',
            representationWeights=dict(subpixel='1-smoothstep(0.08,0.12,angularDiameterDegrees)',resolvedBody='smoothstep(1.6,2.4,angularDiameterDegrees)',phaseDisc='1-subpixel-resolvedBody'),
            selection='0.1 and 2 degrees retained as initial candidate centres, continuous transitions rather than hard switches; GPU may adjust thresholds without re-authoring textures.',
            subpixel='Coverage/energy-normalised filter footprint, not an arbitrarily enlarged star. Preserve actual phase, occultation and angular size. Zero collision.',
            depth='All tiers use the same sphere intersection/occlusion semantics. At near-terrain handoff the existing local surface owns visible depth; do not fade a globe to reveal a hole.',
            atmosphere='Reuse FLIGHT01 one SkyAtmosphere for agri_world only, with matching centre/radius/sun and native verification. No moon atmosphere invented.',
            textures='Keep P0 equirect maps and 4096x2048 starfield/catalogue. No mandatory 6x4K/6x2K cubemap expansion; add only a demonstrated projection/seam/missing-mask fix in a new output.',
            reference=probes['source'],sourceSha256=probes['sourceSha256']),
        'D-flight-curve':dict(status='candidate_only_release_gate',decision='rules3 is CPU-tested, not enabled for ordinary departures yet. Native/cooked same-source flight and manual take-over, actual view/controls/acceleration, all five-port approach/mechanism/clearance and old-save reopen must pass before enabling new trips.',
            oldFlights='Never convert an existing rules2 voyage in place; it completes under its recorded version. Candidate tests use independent synthetic saves.',
            release='No date promise and no automatic activation when art arrives. First Unreal project after integrated acceptance, then guarded desktop update. Current Play MAIN238 and desktop MAIN233-r2 retained.'),
    }
    checklist=read(KIT/'data/p1-resource-checklist.json');overlay=[]
    for item in checklist['items']:
        ident=item['id'];deferred=ident in ('N-meadow-station','N-relay-station','N-mine-terrain')
        if ident in decisions: action=decisions[ident]['status']
        elif ident in ('M-agri_world','M-mining_moon','F-starfield','F-star-disc'):action='reuse_P0_first_supply_binding_and_only_required_gaps'
        elif deferred:action='future_expansion_not_P1_first_slice'
        else:action='reuse_by_SHA_validate_status_not_assume_installed'
        overlay.append(dict(id=ident,originalCategory=item['category'],effectiveAction=action,
            priority='after first slice acceptance; requires next port-specific contract' if deferred else 'first slice or its reference dependency'))
    c=dict(id='ART-WORLD-01-prep-decisions-main258',date='2026-10-31',
        prep=dict(path=str(KIT.relative_to(ROOT)).replace('\\','/'),sha256=EXPECTED,authorChecks=8,files=27,fbxReferences=114,manifestMatches=102),
        extends=dict(path=str(prior.relative_to(ROOT)).replace('\\','/'),sha256=sha(prior)),
        interpretation='prep-p1 was created before MAIN257 receipt. Keep it frozen as historical inventory; this overlay resolves pending items without a replacement prep package.',
        decisions=decisions,itemOverlay=overlay,
        productionOrder=[
            'P1 first deliverable remains system layers + haven-to-agri_surface approach slice per MAIN257, not three new ports first',
            'Bind reusable P0/FLIGHT01/006A/B/C/005/006D-B sources with exact SHA, author only missing layer/transition inputs',
            'Show orbit/atmosphere/near-terrain/pad progression in cockpit and default external view; no full-planet or station rebuild',
            'After this slice acceptance: meadow near modules, relay near modules, mine surroundings in separate scoped contracts; proposed budgets remain unfrozen'],
        currentBlockers=[],requiredAuthorRepack=False,
        authorNotes=[
            'No model defect found; do not rerun 114 FBX exports for stale decision labels',
            'Future P1 references MAIN257 plus this supplement; distinguish frozen inventory status from current engineering acceptance',
            'Station 600m/3km and beacons 3-200km are only future intent; not an instruction to change current FLIGHT01 400/1500/6000m visibility',
            'Prioritise a complete navigation-to-landing visual slice over expanding content breadth or texture resolution'],
        cpuReferenceEvidence='Starship-Unreal-Lab/Automation/Evidence/WorldPrep258-20261031/representation-reference.json',
        unrealVerified=False,gpuVerified=False,installed=False)
    write(LAB/'Docs/ArtContracts/ART-WORLD-01-prep-decisions-main258.json',c)
    r.update(verdict='CPU preparation inventory accepted; no blocking revision',blockers=[],requiredAuthorRepack=False,
             decisionsContract='Docs/ArtContracts/ART-WORLD-01-prep-decisions-main258.json',referencePolicyChecks=len(checks),
             sourceIdentity='7ae3316 author prep commit; existing dirty workspace preserved',
             noEngineOrGpuRun=True,personalSaveAccessed=False,unityChanged=False,claudeSourceChanged=False)
    write(OUT/'review.json',r);write(LAB/'Docs/ArtContracts/ART-WORLD-01-prep-main258-review.json',r)
    print(json.dumps({'passed':True,'referenceChecks':len(checks),'decisions':len(decisions),'inventoryItems':len(overlay)},ensure_ascii=False))

def main():
    if sys.argv[1:]==['--decide']:
        decide();return
    assert sys.argv[1:]==['--check'];OUT.mkdir(exist_ok=True,parents=True)
    before=files();write(OUT/'package-before.json',before)
    assert len(before)==27 and before['SHA256SUMS.txt']==EXPECTED
    declared=sums(KIT/'SHA256SUMS.txt')
    assert set(declared)==set(before)-{'SHA256SUMS.txt'} and all(before[p]==h for p,h in declared.items())
    rows=list(csv.DictReader((KIT/'data/p1-file-index.csv').open(encoding='utf-8-sig')))
    assert len(rows)==114 and len({r['file'] for r in rows})==114
    refs={r['file']:sha(ROOT/r['file']) for r in rows}
    for r in rows:
        p=ROOT/r['file'];pkg=ROOT/r['package'];assert p.resolve().is_relative_to(pkg.resolve())
        assert refs[r['file']]==r['sha256'] and sha(pkg/'SHA256SUMS.txt')==r['packageSha256Sums']
        assert sums(pkg/'SHA256SUMS.txt')[p.relative_to(pkg).as_posix()]==r['sha256']
    write(OUT/'fbx-references-before.json',refs)
    cmd=[sys.executable,'-X','utf8','-B',str(KIT/'source/w01p1_check.py'),str(KIT),str(ROOT)]
    opts=dict(cwd=ROOT,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',timeout=240,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    run=subprocess.run(cmd+['--report',str(OUT/'author-check.json')],**opts)
    (OUT/'author-check.log').write_text(run.stdout,encoding='utf-8');print(run.stdout)
    assert run.returncode==0
    result=read(OUT/'author-check.json');assert result['pass'] and result['passed']==result['total']==8
    refused=subprocess.run(cmd+['--report',str(KIT/'reports/MAIN258-refusal-probe.json')],**opts)
    (OUT/'report-refusal.log').write_text(refused.stdout,encoding='utf-8')
    assert refused.returncode==2 and not (KIT/'reports/MAIN258-refusal-probe.json').exists()
    after=files();write(OUT/'package-after.json',after);assert before==after
    assert refs=={p:sha(ROOT/p) for p in refs}
    cl=read(KIT/'data/p1-resource-checklist.json');items=cl['items']
    assert len(items)==25 and {k:sum(i['category']==k for i in items) for k in ('REUSE','NEW','DECISION')}==dict(REUSE=10,NEW=7,DECISION=8)
    out=dict(task='MAIN258',passed=True,kind='CPU preparation inventory, not resource installation',
        package=str(KIT),packageSha256=EXPECTED,files=27,hashes=26,fbxReferences=114,
        manifestGeometryMatches=next(c['crossCheckedWithManifests'] for c in result['checks'] if c['check']=='measuredMatchesManifests'),
        authorChecks=8,packageUnchanged=True,referencedFbxUnchanged=True,reportWriteIntoPackageRefused=True,
        snapshotCounts=dict(REUSE=10,NEW=7,DECISION=8),
        limitations=['Preparation predates MAIN257 decisions; historical pending fields are not defects and do not require repack',
                    'Author checker reruns raw FBX geometry parsing; independent wrapper validates identity/protection, not Unreal imports',
                    'Author negative-mutated-package records are historical evidence, not rerun by this wrapper'],
        unrealVerified=False,gpuVerified=False,installed=False,desktopUpdated=False)
    write(OUT/'independent-check.json',out);print(json.dumps(out,ensure_ascii=False))
if __name__=='__main__':main()
