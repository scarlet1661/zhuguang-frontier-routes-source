"""Collate native evidence; no gameplay/author assets are written."""
from pathlib import Path
import datetime,hashlib,json,math
LAB=Path(__file__).resolve().parents[1];OUT=LAB/'Automation/Evidence/Camera263-20261031'
FIRST=OUT/'runtime-20261031-142723-28d67ae8'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def norm(a):
    n=math.sqrt(sum(x*x for x in a));return [x/n for x in a]
def main():
    first=read(FIRST/'status.json');assert first['passed'] and first['productionUnchanged'] and first['pid'] is None
    runs=sorted(p for p in OUT.glob('runtime-*') if (p/'status.json').exists())
    final=runs[-1];status=read(final/'status.json')
    assert status['state']=='completed' and status['passed'] and status['productionUnchanged'] and status['pid'] is None
    current=read(final/'production-after.json');assert current==read(FIRST/'production-after.json')
    for rel,h in current.items():assert sha(LAB/rel)==h,rel
    evidence=read(final/'camera263-native.json');assert evidence['passed'] and evidence['stellarSamples']==120
    expected=['client-integration','stellar-client','route-preview','transport-chain','transit-presentation','farm-trade','mine-trade','engineer','engineer-runtime','repair230','interface225','interface226','flight233','encounter242','encounter252','flight-path255','flight-pilot256','surface-port','mining-port','transport-runtime']
    start=datetime.datetime.strptime(FIRST.name.split('-')[1]+FIRST.name.split('-')[2],'%Y%m%d%H%M%S').timestamp()
    verified=[]
    for n in expected:
        p=FIRST/(n+'-verification.json');r=read(p)
        assert r['passed'] and p.stat().st_mtime>=start,(n,'not current-run evidence')
        verified.append(dict(path=str(p.relative_to(LAB)),sha256=sha(p)))
    oldpath=LAB/'Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json'
    old=read(oldpath);comparison=[]
    for a,b in zip(old['stations'],evidence['routes']):
        assert a['id']==b['id'];idx={round(f['time'],4):f for f in a['arrivalFrames']};oldBehind=newBehind=samples=0
        for f in b['frames']:
            p=idx[round(f['t'],4)];assert abs(p['pitchRadians'])<1e-8
            assert abs(p['yawRadians']-f['yaw'])<1e-7
            if not 50<=f['distance']<=280:continue
            eye=p['cameraSiteUEcm'];center=list(p['positionUEcm']);center[2]+=100
            dot=sum(x*y for x,y in zip(norm([x-y for x,y in zip(center,eye)]),norm([-x for x in eye])))
            oldBehind+=dot<0;newBehind+=f['portFacingDot']<0;samples+=1
        assert newBehind==0 and b['penetrations']==0
        comparison.append(dict(port=a['id'],sampledFrames=samples,distanceRangeM=[50,280],stationBehindOld=oldBehind,stationBehindCandidate=newBehind,oldMinimumBoomCm=a['minimumBoomCm'],candidateMinimumBoomCm=b['minBoomCm'],candidateG2PortFacingDot=b['g2PortFacingDot'],maximumTurnDegreesPer20ms=b['maxTurnDegreesPer20ms']))
    kit=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
    frozen=read(LAB/'Automation/Evidence/World262-20261031/package-after.json')
    assert {p.relative_to(kit).as_posix():sha(p) for p in kit.rglob('*') if p.is_file()}==frozen
    result=dict(task='MAIN263',passed=True,implemented=True,nativeCpuVerified=True,gpuVerified=False,installed=False,desktopVersion='MAIN259-r3',editorPlayModule='MAIN238',nativeEvidence=str(final.relative_to(LAB)),regressionEvidence=str(FIRST.relative_to(LAB)),currentRunReports=verified,nativeChecks=len(evidence['checks']),stellarSamples=evidence['stellarSamples'],frameRates=evidence['frameRates'],comparison=comparison,baselineEvidence=str(oldpath.relative_to(LAB)),protectedProductionFiles=len(current),authorP0FrozenUnchanged=True,authorP1Status='source-p1/work-p1 active; no staging-p1 at review start',authorBlockers=[],limits=['Camera native endpoint/boom tests are not rendered visibility or hand-feel acceptance.','Existing two-station map tested; new WORLD02 P1 collision/geometry not installed.','Starting inside a blocker is surfaced as invalid (camera at anchor), not certified as a viewable fallback.','Candidate opt-in only; no new save fields, navigation changes or installed DLL.'],pendingGpu=['Same-source Shipping at 1080p/720p: 300m approach through berth, default chase and user drag/Home reset; target visibility and HUD.','Manual banking/vertical/reverse movement, camera recovery and V seat roundtrip; actual input feel.','WORLD02 P1 visual/actual collision and door/lift/cargo sweep after complete delivery.'])
    write(OUT/'review.json',result)
    contract=dict(task='MAIN263',status='candidate-cpu-verified-gpu-pending',receipt='Automation/Evidence/Camera263-20261031/review.json',enabledByDefault=False,API='AWayfarerCharacter::EnableFlightCameraCandidate(true)',controls={'V':'existing first/third-person','rightDrag':'manual orbit retained until explicit reset','Home':'release manual orbit without snapping','wheel':'existing 22–160m zoom'},motion={'source':'actual navigation displacement in double-precision stable space; no fabricated star velocity','headingMaxDegPerSec':60,'obstacleSphereRadiusCm':22,'inward':'immediate physical clamp','outwardCmPerSec':600,'paused':'same gameplay menu/report/terminal/save-failure/read-only gates'},authorChangesRequired=False,world02ContractUnchanged='Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json',pendingGpu=result['pendingGpu'])
    write(LAB/'Docs/ArtContracts/flight-camera-main263.json',contract)
    print(json.dumps({k:result[k] for k in ('passed','nativeChecks','stellarSamples','protectedProductionFiles','comparison','gpuVerified','installed')},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
