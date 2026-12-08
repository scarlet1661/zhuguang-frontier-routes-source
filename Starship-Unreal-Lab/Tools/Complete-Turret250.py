"""Finalize independent acceptance receipt after manual review of the fixed GPU shots."""
from pathlib import Path
import sys,math,json,importlib.util,hashlib
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Turret250-20261030'
s=importlib.util.spec_from_file_location('v248',LAB/'Tools/Verify-Turret248.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-010-K01-defense-grey-v1/staging-p1-material'
def main():
    assert sys.argv[1:]==['--reviewed-partial-player-deferred']
    native=M.R(OUT/'native-run.json');gpu=M.R(OUT/'gpu-run.json');assert native['state']=='completed' and gpu['state'] in ('failed','deferred-player-active') and gpu['pid'] is None and gpu['productionUnchanged'];assert M.R(OUT/'gpu-gate.json')['state']=='deferred-player-active'
    ne=Path(native['evidence']);ge=OUT/'gpu-20261030-203436';assert M.R(ge/'status.json')['passed'];r=M.R(ne/'reload-result.json');plan=M.R(OUT/'native-plan.json');frozen=M.R(OUT/'package-before.json')
    now={p.relative_to(ART).as_posix():M.sha(p) for p in ART.rglob('*') if p.is_file()};assert now==frozen;M.W(OUT/'package-after.json',now)
    before=M.R(ne/'production-before.json');assert M.snap()==before
    positions=[];angles=[]
    for row in r['poses']:
        expected=plan['interfaces']['oracle']['cases'][row['case']]['muzzles'][row['socket']]
        positions.append(max(abs(a-b) for a,b in zip(row['positionCm'],expected['positionCm'])))
        d1=np.array(row['direction']);d2=np.array(expected['directionUE']);angles.append(math.degrees(math.acos(float(np.clip(d1@d2/np.linalg.norm(d1)/np.linalg.norm(d2),-1,1)))))
    pairs=[]
    for name in ('hinge-port','hinge-stbd','rest-front'):
        on=np.array(Image.open(ge/(name+'-on.png')).convert('RGB'),dtype=float);off=np.array(Image.open(ge/(name+'-off.png')).convert('RGB'),dtype=float)
        colored=lambda a:(a[:,:,0]>a[:,:,1]*1.05)&(a[:,:,1]>a[:,:,2]*1.4)&(a[:,:,0]>80)
        changed=colored(on)&~colored(off);y,x=np.where(changed);assert len(x)>20
        pairs.append(dict(view=name,addedWarningPixels=len(x),boundsPixels=[int(x.min()),int(y.min()),int(x.max()),int(y.max())]))
    findings=dict(task='MAIN250',isolatedGPUVisualReview='partial',fullPlayAcceptance=False,images=10,pairs=pairs,reviewedEvidence=str(ge),latestDecalFixGPUVerified=False,
        observed=['original four K-01 MIs render without missing materials; painted/structural/metal/seal surfaces remain distinguishable','three decals remain on intended faces and are occluded by geometry; these screenshots precede the final UV dimension correction','fixed LOD0/1/2 and stowed views show consistent candidate silhouettes'],
        limits=['final 45-degree decal stripe revision still needs GPU retest; game start stopped the owned preview before new frames','controlled isolated inspection lighting, not final mounted game lighting','fixed LOD samples, not automatic threshold acceptance or motion flicker proof','coarse held P0 geometry and near-view reflection/shadow faceting remain; no new author blocker assigned for frozen geometry'],
        codexFix='decal ComponentMask defaults had RG both enabled; masks corrected and GPU checked. Then UV physical dimensions were found swapped (U spans Z/height,V spans Y/width); graph corrected but its final GPU retest deferred. All earlier images retained',
        authorBlockers=['E250-01'])
    M.W(OUT/'gpu-visual-review.json',findings)
    receipt=dict(task='MAIN250',package=str(ART),sha256sums=M.sha(ART/'SHA256SUMS.txt'),files=len(now),manifestEntries=74,decision='BLOCKED_E250_01; other bounded checks passed; no installation',
        authorChecks=16,independentCPUChecks=78,nativeRenderBufferChecks=36,
        native=dict(createChecks=140,createFailures=22,reloadChecks=139,reloadFailures=22,failureCause='All 22 failures per phase are the same reversed socket direction: two local checks plus twenty oracle transforms',lodAssets=6,sourceFbx=18,lodsPerAsset=3,materials=dict(armour='MI_mat_0239',structure='MI_mat_0237',machined='MI_mat_0238',recess='MI_mat_0230'),uniqueOpaqueSlotsPerTurret=4,collision='Exact MAIN249 cooked simple-collision structural comparison; T2=22/T1=43 reference; no new G5 approval',geometry='12 held shells identical to P0; only LOD0 barrel_rest inward 0.5 cm chamfer; totals 1762/1730/1730',socketAutoPrefixRemoval=True,maxOraclePositionErrorCm=max(positions),directionErrorDegrees=[min(angles),max(angles)]),
        blockers=[dict(id='E250-01',severity='blocking',files=['fbx/SM_K01Def_barrels_LOD0.fbx','source/k01p1_build.py','source/k01p1_check.py'],observed='Unreal auto-imported muzzle_l/r positions correct but local +X points approximately (-1,0,0), reversing all ten full-parent-chain oracle cases',expected=dict(muzzle_l=[180,-9.5,0],muzzle_r=[180,9.5,0],unit='cm',direction=[1,0,0],positionToleranceCm=.01,angleToleranceDeg=.01),instructions='Fix exported socket axes only in new staging-p1-socket-fix. Preserve mesh/assembly/unit/material/collision/held shells. No runtime compensating rotation. SOURCE SOCKET_ prefix is normally removed by Unreal. Reuse unchanged files by path+SHA. Correct the checker assumption that raw FBX identity always gives native identity.')],
        gpu=dict(rendered=True,overallPassed=False,materialAndGeometryVisualReview='bounded isolated check passed',decalPlacement='checked in prior revision',latestDecalStripeRevision='GPU retest deferred: EscapeFromTarkov.exe PID55912 started; only owned process stopped',visualReview=str(OUT/'gpu-visual-review.json'),evidence=str(ge),shots=10,fullPlayAcceptance=False,automaticLODThresholds=False),
        pending=['E250-01 new author supplement and native recheck','Codex final decal-width/height mapping GPU retest after game idle','D5 thermal','D7 structural mounting/service','G5 full-game mechanism sweep','cables/actuators/feed/power/calibre/final firing arcs','actual G1/G2 backend and mounted-game visual/dynamic LOD validation'],
        authorFlagsUnchanged=dict(unrealVerified=False,gpuVerified=False,installed=False),productionUnchanged=True,personalSaveAccessed=False,unityTouched=False,installed=False,desktopUpdated=False,
        nextAuthorWork='After E250-01, ART-COMBAT-01-P0 complete encounter visual integration preview per ART-COMBAT-01-visual-integration-main250.json; no held shell unlock',
        evidence=dict(cpu=str(OUT/'independent.json'),native=str(ne),buffers=str(OUT/'native-buffer-review.json'),gpu=str(ge)))
    M.W(LAB/'Docs/ArtContracts/ART-GP-010-P1-material-main250-review.json',receipt)
    M.W(OUT/'assets-final.json',{p.relative_to(Path(native['host'])).as_posix():M.sha(p) for p in (Path(native['host'])/'Content/Turret250').rglob('*') if p.is_file()})
    gpu['state']='deferred-player-active';gpu['visualInspectionPending']=True;gpu['visualReview']=str(OUT/'gpu-visual-review.json');M.W(OUT/'gpu-run.json',gpu)
    print(json.dumps(dict(packageUnchanged=True,productionUnchanged=True,socketPositionErrorCm=max(positions),socketAngleErrorDegrees=[min(angles),max(angles)],gpuPairs=pairs),ensure_ascii=False))
if __name__=='__main__':main()
