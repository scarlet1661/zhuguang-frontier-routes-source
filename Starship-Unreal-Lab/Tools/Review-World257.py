"""Fixed, read-only WORLD01 P0 CPU acceptance. No engine or renderer launched."""
from pathlib import Path
import hashlib,json,math,os,subprocess,sys
import numpy as np

LAB=Path(__file__).resolve().parents[1]; ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0'
OUT=LAB/'Automation/Evidence/World257-20261030'
EXPECTED='bab897a7732c8de2d946a654cf25fe2efe5ce22a1b01501c4f233560afc597f9'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():return {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}
def unit(v):return v/np.linalg.norm(v)

def finish():
    r=read(OUT/'independent-check.json');assert r['independentCpuPassed']
    assert snapshot()==read(OUT/'package-after.json')==read(OUT/'package-before.json')
    a=read(OUT/'author-check.json');assert len(a['checks'])==17 and all(c['ok'] for c in a['checks'])
    lay=read(KIT/'data/system-layout.json')
    boards=['W01-1-system-overview.png','W01-2-route-pairs.png','W01-3-departure-sequence.png','W01-4-bodies-and-sky.png']
    r.update(verdict='P0 CPU concept accepted; no author blocking revision',authorChecksPassed=17,
        reviewedPreviews=[dict(path='previews/'+n,sha256=sha(KIT/'previews'/n),kind='author CPU composite, manually viewed') for n in boards],
        decisions=dict(primaryStar='Accept proposed offset star for fixed-epoch P1 candidate, not an origin-centred sun',
                       miningMoonParent='Accept unchanged MAIN165 warm_giant as fixed-epoch visual parent candidate',
                       astronomy='No authoritative spin/orbit clock, N-body stability, tidal/climate or ring-shadow approval',
                       baseline='All existing centres/radii/port frames/quantum gates remain unchanged'),
        blockers=[],improvements=[
            'P1 retain exact object scale and angular size; never shrink or reposition a body to fit the camera',
            'P0 external bypass/exit/approach views are dragged 180 degrees; P1 include default external-camera views as well',
            'P0 static K01 reference shows deployed mechanisms in flight; runtime mechanisms remain authoritative, do not remodel them',
            'Avoid overview label clipping in future P1 boards; no P0 rerender required',
            'P0 clouds/planet detail and dark cockpit are concepts, not accepted production lighting; prioritise layer handoff over polish'],
        limitations=[
            '20 route comparisons are the pinned legacy route-preview, not rules3 flight-physics approval',
            '17/17 includes author historical mutation evidence; Codex independently reran report-path refusal, not those three historical package mutations',
            'Five port solar rays clear solid bodies at the frozen epoch; ring-plane probe is not finite stellar-disc or time-dependent ring-shadow validation',
            'No Unreal resources imported, no GPU frames or gameplay executed for this package',
            'Current Play module MAIN238 and desktop MAIN233-r2 remain unchanged'],
        reviewToolCorrection='Local harness initially used sunDirectionSystem/axisSystem instead of package sunDirection/axis; corrected before the completed check. Not an author defect.',
        nextContract='Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json')
    write(OUT/'review.json',r)
    write(LAB/'Docs/ArtContracts/ART-WORLD-01-P0-main257-review.json',r)
    c=dict(id='ART-WORLD-01-system-layers-main257',date='2026-10-30',phase='P1 first-system renderable layers and haven-to-agri approach slice',
        destination='Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p1',
        sourceWork='Reuse existing source-p0/work-p0 by reference; new source-p1/work-p1 outputs; never edit frozen P0',
        acceptedP0=dict(path=str(KIT.relative_to(ROOT)).replace('\\','/'),sha256=EXPECTED,review='Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-01-P0-main257-review.json',reviewSha256=sha(LAB/'Docs/ArtContracts/ART-WORLD-01-P0-main257-review.json')),
        baseline=read(LAB/'Docs/ArtContracts/ART-WORLD-01-system-foundation-main253.json')['baseline'],
        priority='No blocking revision. Immediately produce the P1 major task; minor future fixes in a separate version before returning to P1.',
        fixedEpoch=dict(id=lay['epoch'],primaryStar=lay['proposed']['star'],parentBody=lay['proposed']['parentBody'],
            choice='Adopt proposed offset star and warm_giant visual parent for the candidate only',
            notApproved=['orbital dynamics','time evolution','weather or climate','ring-shadow rendering','extra destinations/economy']),
        sun=dict(owner='Codex runtime adapter; artist supplies look metadata only',
            component='Reuse the existing visible positive-intensity DirectionalLight selected by highest ForwardShadingPriority, then path-name tie-break (WayfarerFlightVisuals.cpp:37); record actual selected component during native acceptance',
            count=1,atmosphereSunLightIndex=0,
            directionFormula='dSystem=normalize(starCentre-observerSystem) in float64; dLocal=(-dot(dSystem,frame.back),dot(dSystem,frame.right),dot(dSystem,frame.up)); actorForward=-dLocal',
            movingScene='For ship-centred rendering apply NavigationRotation().Inverse() to dLocal before negation. Recompute on location/position/attitude changes; never freeze port Euler values while turning. Port table is the unrotated local-frame reference.',
            independentCamera='Free-look changes view projection only, never the physical direction of the sun',
            preserve='Do not bake preview exposure/white balance, create five competing lights, or overwrite existing cabin/fill lights. Photometry/temperature and shadow cost remain GPU-tuned candidates. Restore prior transform/atmosphere flags on teardown.',
            localEngineEvidence=['Engine/Source/Runtime/Engine/Public/LightSceneProxy.h:199','Engine/Source/Runtime/Engine/Private/Components/DirectionalLightComponent.cpp:396'],
            ports=r['portLighting']),
        coordinateContract=dict(system='float64 metres, +Y up; original MAIN253 centres/radii/frames/gates unchanged',
            local='Subtract observer/anchor in float64 first; map to local axes then convert to cm. No large absolute float32 actor coordinates.',
            representation='View/camera-relative representation must preserve angular diameter, body/ship/terrain depth order and parallax. No full astronomical-size FBX or opaque sphere enclosing the local camera.',
            bodyUV='Use P0 bodyFrame; bn=bodyFrame @ systemSurfaceNormal, longitude=atan2(-bn.z,bn.x), latitude=asin(bn.y). Supply explicit UV origin/wrap and labelled test vectors matching w01_far.py.',
            seam='Global planet is a visual reference, not a replacement collision surface. Existing Qinghe terrain/pad own near geometry and collision; provide overlap mask/transition data with no double surface. Runtime bridge implementation is Codex-owned.'),
        required=[
            'layers-p1.json: near/mid/far/quantum IDs, per-asset path+SHA, representation, anchor, units, LOD intent and transition bounds; existing near assets referenced, not re-exported',
            'materials-p1.json: per-map colour space/channels/address mode, body-frame projection, cloud/night/limb roles, parameters and reference formula; no baked directional lighting or exposure in albedo',
            'Ready-to-import texture sources and deterministic generation tools for actual gaps only; reuse all six P0 maps unchanged unless a named seam/projection/coverage defect requires a new version',
            'All three bodies plus star/starfield available as independently selectable visual layers; rings remain explicitly experimental and separable/off by default',
            'Haven-to-agri_surface approach slice: fixed poses at outside-atmosphere, boundary, interior, near-terrain handoff and pad vicinity, with paired cockpit/default-external views and one short CPU sequence',
            'transition-p1.json: height and angular-size inputs, atmosphere/planet/terrain visibility ownership, near/far clipping assumptions and reusable Qinghe references; provide fixed sample poses, not a new flight controller',
            'For Qinghe near/far handoff include metre-scale comparison against existing pad and frozen near/far terrain bounds, overlap/depth tests, seam and horizon checks',
            'README boundaries first, editable sources, reuse manifest, FILELIST/SHA256SUMS, readonly fail-fast checker and outside-package reports'],
        scopeLimits=dict(unchanged=['ship/port models','collision','mechanism animations','flight timing/controls','routes2/3','save fields','HUD'],
            resources='Reuse P0 2K body maps and 4Kx2K starfield initially. Necessary new scalar masks <=2K. No automatic up-resolution or full-surface terrain rebuild; explain a normal-view blocker before larger new assets.',
            mesh='No new giant combined scene/FBX. Existing unit sphere/analytic representations are engineering-owned; supply projection data instead of redundant planet mesh.',
            motion='Sampled poses are synthetic visual test inputs. MAIN255/256 own continuous curves, turn rates, full hull sweep and player handoff.',
            camera='Existing cockpit FOV76 and default external FOV52/OrbitYaw-.68/Elevation.36/Distance3100cm preserved; any optional dragged view separately labelled'),
        acceptance=[
            'Validate references and baseline; deterministic rerun of data and selected CPU frames, no dependency on modified runtime source line numbers',
            'Projection roundtrip and boundary samples at longitude seam/poles; sampled body directions and angular sizes agree with physical data',
            'Five-port star directions match this table within 0.01 degree; no light-direction inversion after full ship rotation/free-look',
            'Near/mid layers preserve depth ownership and true relative scale; no discontinuous terrain horizon, double bright surface or camera-enclosing sphere',
            'Stars react to attitude only at local travel scale; quantum effects stay separate and default disabled',
            'No new authoritative orbital stability, collision safety or GPU readability claim'],
        engineWork=['native imports/material adapters','camera-relative depth/SkyAtmosphere','directional sun ownership and restore','rules3 flight/mechanism integration','guarded Shipping 1080p/720p visual play-through and eventual desktop release'],
        restrictions=['CPU only for author work','no OS windows/input','no Unreal/Unity/user-save writes','all frozen packages untouched','small blockers in a separate version; cosmetic detail after major deliverable'],
        unrealVerified=False,gpuVerified=False,installed=False)
    write(LAB/'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json',c)
    print('MAIN257 P0 receipt and P1 contract written; no engine or frozen resources changed.')

def main():
    if sys.argv[1:]==['--finish']:
        finish();return
    assert sys.argv[1:]==['--check']
    OUT.mkdir(parents=True,exist_ok=True)
    before=snapshot();write(OUT/'package-before.json',before)
    assert before['SHA256SUMS.txt']==EXPECTED and len(before)==128
    sums={l[66:]:l[:64] for l in (KIT/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines() if l.strip()}
    assert set(sums)==set(before)-{'SHA256SUMS.txt'} and all(before[p]==h for p,h in sums.items())
    lay=read(KIT/'data/system-layout.json');base=lay['baseline']
    pinned=LAB/'Docs/ArtContracts/ART-WORLD-01-system-main253-snapshot.json'
    assert sha(pinned)==base['sha256'] and read(pinned)==base['snapshot']
    proposed=lay['proposed'];star=np.array(proposed['star']['centerMetres'],float)
    bodies=proposed['bodies'];baseline=read(pinned)
    byid={x['id']:x for x in bodies};baseports={x['id']:x for x in baseline['locations']}
    for b in baseline['bodies']:
        assert byid[b['id']]['centerMetres']==b['centerMetres'] and byid[b['id']]['radiusMetres']==b['radiusMetres']
    directions=[]
    for p in proposed['portSites']:
        f=p['frame'];assert f==baseports[p['locationId']]['frame'] and p['quantumGateMetres']==baseports[p['locationId']]['quantumGateMetres']
        origin=np.array(f['origin'],float);up=np.array(f['up']);right=np.array(f['right']);back=np.array(f['back'])
        basis=np.array([-back,right,up]);assert np.max(np.abs(basis@basis.T-np.eye(3)))<1e-9
        s=unit(star-origin);el=math.degrees(math.asin(np.clip(s@up,-1,1)))
        assert abs(el-p['sunElevationDeg'])<.01 and np.max(np.abs(s-p['sunDirection']))<1e-8
        ray=-(basis@s);pitch=math.degrees(math.asin(ray[2]));yaw=math.degrees(math.atan2(ray[1],ray[0]))
        solid=[];margins=[]
        for b in bodies:
            if b['id']=='primary_star':continue
            v=np.array(b['centerMetres'])-origin;t=float(v@s)
            if 0<t<np.linalg.norm(star-origin):
                margin=float(np.linalg.norm(v-s*t)-b['radiusMetres'])
                margins.append({'bodyId':b['id'],'rayMarginMetres':margin})
                if margin<0:solid.append(b['id'])
        assert solid==p['inShadowOf'],(p['locationId'],solid)
        giant=byid['warm_giant'];n=unit(np.array(giant['spin']['axis']))
        denom=float(s@n);t=float((np.array(giant['centerMetres'])-origin)@n/denom) if abs(denom)>1e-12 else None
        ring=None
        if t is not None and 0<t<np.linalg.norm(star-origin):
            r=float(np.linalg.norm(origin+s*t-np.array(giant['centerMetres'])))
            ri,ro=proposed['parentBody']['ringRadiiMetres']
            ring={'intersectionDistanceMetres':t,'radiusMetres':r,'crossesAnnulus':ri<=r<=ro}
        directions.append(dict(locationId=p['locationId'],sunElevationDeg=el,toSunSystem=s.tolist(),
            toSunLocalUE=(basis@s).tolist(),lightForwardLocalUE=ray.tolist(),lightRotatorDegrees=dict(pitch=pitch,yaw=yaw,roll=0),
            solidOccluders=solid,solidRayMargins=margins,ringPlaneProbe=ring))
    refs=[]
    def visit(x):
        if isinstance(x,dict):
            if isinstance(x.get('path'),str) and isinstance(x.get('sha256'),str):
                q=ROOT/x['path'];assert q.is_file() and sha(q)==x['sha256'],x['path'];refs.append(x)
            for v in x.values():visit(v)
        elif isinstance(x,list):
            for v in x:visit(v)
    visit(read(KIT/'data/layer-manifest.json'))
    cmd=[sys.executable,'-X','utf8','-B',str(KIT/'source/w01_check.py'),str(KIT),str(ROOT)]
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    opts=dict(cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=180)
    result=subprocess.run(cmd+['--report',str(OUT/'author-check.json')],**opts)
    (OUT/'author-check.log').write_text(result.stdout,encoding='utf-8')
    print(result.stdout)
    assert result.returncode==0,'author checker failed; preserve evidence'
    refused=subprocess.run(cmd+['--report',str(KIT/'reports/MAIN257-refusal-probe.json')],**opts)
    (OUT/'report-refusal.log').write_text(refused.stdout,encoding='utf-8')
    assert refused.returncode==2 and not (KIT/'reports/MAIN257-refusal-probe.json').exists()
    after=snapshot();write(OUT/'package-after.json',after);assert before==after
    m=read(KIT/'manifest.json');assert not any(m[k] for k in ('unrealVerified','gpuVerified','installed'))
    report=dict(task='MAIN257',package=str(KIT),packageSha256=EXPECTED,fileCount=len(before),hashCount=len(sums),
        independentCpuPassed=True,baselineUnchanged=True,packageUnchanged=True,referenceCount=len(refs),
        frozenReportWriteRefused=True,authorCheckExit=result.returncode,portLighting=directions,
        gpuVerified=False,unrealVerified=False,installed=False,desktopUpdated=False,
        scope='Fixed-epoch geometry, illumination directions and source/reference integrity. Not dynamic orbital stability, rendering or gameplay verification.')
    write(OUT/'independent-check.json',report)
    print(json.dumps({k:report[k] for k in ('independentCpuPassed','fileCount','hashCount','referenceCount','packageUnchanged')},ensure_ascii=False))
if __name__=='__main__':main()
