"""Fixed read-only frozen COMBAT P1 package integrity review. Outputs outside art."""
from pathlib import Path
import hashlib,json,re,sys
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
PKG=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-COMBAT-01-visual-integration-v1/staging-p1'
OUT=LAB/'Automation/Evidence/Combat254-20261030'
EXPECTED='42ad6bcebee1c86eab703e98f7a71ad6515433b11a4a11426119d9ff05e15b56'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def snapshot():return {p.relative_to(PKG).as_posix():sha(p) for p in sorted(PKG.rglob('*')) if p.is_file()}
def write(name,value):(OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n','utf-8')
def read(p):return json.loads(p.read_text('utf-8-sig'))
def assess():
    layout=read(PKG/'data/layout-p1.json');metrics=read(PKG/'data/metrics-p1.json');audit=read(PKG/'data/ui-audit-p1.json')
    assert len(layout['shots'])==16
    external=[s for s in layout['shots'].values() if s['view']=='external' and s['pageMode']=='compact']
    assert external and all(s['elements1080']['existing_actions']==[1468.,212,1888,260] for s in external)
    assert all(not s['arrowWhileOnScreen'] and s['frameStrokeInsideOpaquePx']==0 for s in metrics['shots'].values())
    hs=layout['shots']['H-save'];assert hs['target']['mode']=='frame' and hs['pageMode']=='compact'
    assert hs['model']['hold']=='save_failed' and hs['model']['pageGroup'] is None
    assert hs['model']['pagePrimary']==['page.route.btn_retry','C',True]
    assert layout['shots']['H-pause']['target']['mode']=='hidden' and layout['shots']['H-term']['target']['mode']=='hidden'
    for sid,s in audit['shots'].items():
        for f in s['fonts']:
            if f['element'] in ('nav.primary','nav.stop','nav.seat'):
                assert f['pt']==16 and f['px720']>=14 and f['fits'],(sid,f)
    decision=dict(id='C01-P1-C1',status='accepted_for_engine_integration',externalActions1080=[1468,212,1888,260],
        seatedActions1080=[1508,212,1888,260],fontPt=16,primaryFontPixels720=16*4/3*2/3,
        externalWidth=420,innerWidth=412,decision='Accept 40px left extension for external view only; no downward growth, no copy/command changes.',
        rationale='Existing P1 previews already demonstrate this exact layout. Preserve y<=260, readable font floor and single-click commands. No author repackage.',
        engineAcceptance=['Measure Slate font/button geometry at 1080p and 720p; never shrink below primary 14px at 720p',
            'Use actual opaque rectangles for frame clipping and pointer hit-tests; preserve deliberate full-page opening',
            'If engine text overflows, fix layout on Codex side and record actual measurements before installation'])
    write('layout-decision.json',decision)
    result=dict(task='MAIN254',phase='CPU package review',package=str(PKG),sha256sums=EXPECTED,
        authorChecks=22,files=113,cpuAccepted=True,blockingAuthorRepairs=[],layoutDecision=decision,
        viewedCpuImages=['keyframes/S2-sea_720.png','keyframes/S1-ext_720.png','keyframes/H-save_720.png'],
        socketCorrection='Accepted: native up=-Z. G2 consumes position and +X forward only; full roll remains unfrozen. Existing native evidence reused; no FBX changes.',
        frameReview='16 deterministic camera cases; no false on-screen arrows or opaque-UI stroke overlap. These are synthetic CPU views, not actual game rendering.',
        codexIntegrationFix='MAIN252 incorrectly tied visual tracking to AllowEvents. Save failure/read-only must retain tracking and compact navigation while commands/events stay blocked; pause/modal/terminal still hide target.',
        runtimeEvidence=None,unrealVerified=False,gpuVerified=False,installed=False,desktopUpdated=False,
        pending=['Actual Slate layout and command input at 1080p/720p','Runtime own-hull visibility test and dynamic target movement','GP008 SizeCm/Intensity, tint, WFLighting and glass GPU comparison'],
        nextArtContract='Docs/ArtContracts/ART-WORLD-01-system-foundation-main253.json')
    write('review.json',result)
    (LAB/'Docs/ArtContracts/ART-COMBAT-01-P1-main254-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
    print('P1 CPU accepted, no author blockers; C1 left extension approved, GPU and installation pending.')
def finish():
    ev=LAB/'Automation/Evidence/EncounterPresentation252-20261030/runtime-20261030-223900-76d1500a'
    status=read(ev/'status.json');assert status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
    counts={}
    for n in ('client-integration','stellar-client','route-preview','transport-chain','transport-runtime','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','encounter242','encounter252'):
        r=read(ev/(n+'-verification.json'));assert r['passed'],n;counts[n]=len(r.get('checks',[]))
    safety={}
    for n in ('build','integration'):
        s=read(ev/(n+'-safety.json'));assert s['samples']>0 and s['normalToken'] and s['windows']==0 and s['endpoints']==0;safety[n]=s
    module=read(ev/'module-identity.json');assert sha(Path(module['path']))==module['sha256']
    source={}
    for p in (LAB/'Plugins/WayfarerRuntime/Source').rglob('WayfarerEncounterPresentation*'):
        if p.is_file():
            rel=p.relative_to(LAB);assert sha(p)==sha(Path(status['host'])/rel);source[rel.as_posix()]=sha(p)
    r=read(OUT/'review.json');r.update(runtimeEvidence=str(ev),nativePlannerCpuVerified=True,checksByReport=counts,
        sourceHashes=source,module=module,safety=safety,protectedFiles=len(read(ev/'production-before.json')),productionUnchanged=True,
        previousAttempt=dict(path='EncounterPresentation252-20261030/runtime-20261030-223804-d701f3d7',failure='Audit used a file-local Null helper that is unavailable; compile failed before Unreal started. Corrected to remove the missing field.',preserved=True))
    write('review.json',r);(LAB/'Docs/ArtContracts/ART-COMBAT-01-P1-main254-review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps(dict(nativePlannerCpuVerified=True,counts=counts,protectedFiles=r['protectedFiles']),ensure_ascii=False))
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    files=snapshot();assert files['SHA256SUMS.txt']==EXPECTED
    entries={}
    for line in (PKG/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        if not line.strip():continue
        m=re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)',line);assert m,line
        digest,rel=m.groups();p=(PKG/rel).resolve();assert p.is_relative_to(PKG.resolve())
        rel=p.relative_to(PKG.resolve()).as_posix();assert rel not in entries
        entries[rel]=digest.lower();assert files.get(rel)==digest.lower(),rel
    assert len(files)==113 and set(files)==set(entries)|{'SHA256SUMS.txt'}
    before=OUT/'package-before.json'
    if before.exists():assert json.loads(before.read_text('utf-8'))==files,'Frozen package changed'
    else:write(before.name,files)
    write('integrity.json',dict(task='MAIN254',passed=True,package=str(PKG),sha256sums=EXPECTED,files=len(files),entries=len(entries),unchanged=True))
    print(json.dumps(dict(passed=True,files=len(files),entries=len(entries),sha256sums=EXPECTED)))
    if '--assess' in sys.argv:assess()
    if '--finish' in sys.argv:finish()
if __name__=='__main__':main()
