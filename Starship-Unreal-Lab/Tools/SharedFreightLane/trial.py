"""Two independent offscreen Shipping processes, followed by a reconnect with an older QA save."""
from contextlib import ExitStack
from http.server import ThreadingHTTPServer
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

from build import LAB, OUT, runtime
sys.path.insert(0, str(LAB / 'Server'))
from entry_gateway import EntryHandler
from freight_lane import FreightLane
sys.path.insert(0, str(LAB / 'Tools/SessionEntry1006'))
from check_gateway import remote_is_gateway


def media(folder, destination):
    times=runtime.load(folder/'times.json')['seconds']
    frames=sorted(folder.glob('view-*.png'))
    assert len(frames)==len(times)>=20
    lines=['ffconcat version 1.0']
    for i, frame in enumerate(frames):
        dt=times[i+1]-times[i] if i+1<len(times) else .125
        lines += [f"file '{frame.name}'", 'option framerate 60', f'duration {dt:.6f}']
    lines.append(f"file '{frames[-1].name}'")
    concat=folder/'shots.ffconcat'
    concat.write_text('\n'.join(lines)+'\n',encoding='ascii')
    subprocess.run(['ffmpeg','-y','-v','error','-safe','0','-i',str(concat),'-vf','fps=24',
                    '-c:v','libx264','-crf','18','-pix_fmt','yuv420p',str(destination)],check=True)


def main():
    runtime.prepare()
    spec=runtime.load(OUT/'isolated.json')
    root,exe=Path(spec['root']),Path(spec['exe'])
    assert runtime.digest(exe)==spec['sha256']
    evidence=OUT/'shipping'/uuid.uuid4().hex[:12]
    evidence.mkdir(parents=True)
    print(evidence,flush=True)
    verification=root/'WayfarerCandidate/Automation/Verification'
    verification.mkdir(parents=True,exist_ok=True)
    guard=runtime.game.guard.guard
    processes={}
    receipts={}

    class Service(EntryHandler):
        def log_message(self,*_): pass

    with runtime.background_scope(evidence,task='Two independent local freight pilots'),runtime.acceptance_session(),runtime.reserve('texture'),ExitStack() as stack:
        service=stack.enter_context(ThreadingHTTPServer(('127.0.0.1',0),Service))
        db_dir=stack.enter_context(tempfile.TemporaryDirectory(dir=verification,prefix='lane_state_'))
        service.lane=FreightLane(str(Path(db_dir)/'trial.sqlite'))
        stack.callback(service.lane.db.close)
        thread=threading.Thread(target=service.serve_forever,kwargs={'poll_interval':.1},daemon=True)
        thread.start()
        stack.callback(thread.join)
        stack.callback(service.shutdown)
        port=service.server_port
        assert guard.normal_token(guard.kernel.GetCurrentProcess())

        def launch(label,ore=False,rejoin=None):
            ident=uuid.uuid4().hex
            folder=verification/('save_package_'+ident)
            user=folder/'UserData'
            config=user/'Saved/Config/Windows';config.mkdir(parents=True)
            (config/'Engine.ini').write_text('[SystemSettings]\nt.MaxFPS=30\n',encoding='ascii')
            if rejoin:
                shutil.copyfile(rejoin/'initial-flight.json',folder/'campaign-unreal.json')
                shutil.copyfile(rejoin/'UserData/lane-pilot.key',user/'lane-pilot.key')
            # Archive the designated results; never include the pilot credential.
            result=evidence/label;result.mkdir()
            def collect():
                for p in folder.iterdir():
                    if p.is_file() and p.suffix in ('.json','.png') and 'campaign' not in p.name:
                        shutil.copy2(p,result/p.name)
                for source in [folder/'UserData/lane-pilot.key']:
                    source.unlink(missing_ok=True)
            stack.callback(collect)
            flags=['-WayfarerLaneOre'] if ore else []
            if rejoin:flags.append('-WayfarerLaneRejoin')
            args=[str(exe),'-WayfarerSharedLane',f'-WayfarerGatewayPort={port}','-WayfarerPackageAudit',
                  '-WayfarerAuditPhase=69','-WayfarerAuditId='+ident,'-WayfarerLaneTrial','-UserDir='+str(user),
                  '-RenderOffScreen','-windowed','-ForceRes','-ResX=1280','-ResY=720','-unattended','-nosplash',
                  '-nosound','-NoAudio','-NoCrashDialog','-NoEpicPortal','-notraceserver',*flags]
            log=stack.enter_context((result/'client.log').open('wb'))
            proc=subprocess.Popen(args,cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            processes[label]=(proc,folder)
            def stop():
                if proc.poll() is None:
                    proc.kill();proc.wait(timeout=15)
            stack.callback(stop)
            return folder

        def wait(files,timeout=110):
            until=time.monotonic()+timeout
            while True:
                if (LAB/'Automation/stop-shipping-acceptance').exists():raise RuntimeError('验收已停止')
                for name,(p,folder) in processes.items():
                    rc=p.poll()
                    if rc is not None:
                        report=folder/'phase-69.json'
                        if not report.is_file():raise RuntimeError(f'{name} exited {rc} without receipt')
                        r=runtime.load(report)
                        if not r['passed']:raise RuntimeError((name,[c for c in r['checks'] if not c['pass']]))
                    else:
                        assert guard.normal_token(guard.W.HANDLE(int(p._handle))) and not guard.windows(p.pid),name
                        assert remote_is_gateway(guard,p.pid,port),name
                if all(p.is_file() and p.stat().st_size>0 for p in files):return
                if time.monotonic()>until:raise TimeoutError([p.name for p in files if not p.is_file()])
                time.sleep(.15)

        a=launch('supply')
        b=launch('ore',ore=True)
        wait([a/'peer.json',b/'peer.json'])
        for f in (a,b):(f/'record').touch()
        time.sleep(.7)
        for f in (a,b):(f/'turn').touch()
        wait([a/'turned.json',b/'turned.json',a/'times.json',b/'times.json',a/'view-031.png',b/'view-031.png'])
        turn_a=runtime.load(a/'turned.json');turn_b=runtime.load(b/'turned.json')
        ore_turn=math.degrees(math.remainder(turn_b['ownYaw']-math.pi, math.tau))
        relative_turn=abs(ore_turn-math.degrees(turn_a['ownYaw']))
        assert abs(ore_turn)>8
        for f in (a,b):(f/'both-turns-complete').touch()
        wait([a/'settled.json',b/'settled.json'])
        settled=[runtime.load(f/'settled.json') for f in (a,b)]
        assert abs(settled[0]['relativeTurn']+relative_turn)<2 and abs(settled[1]['relativeTurn']-relative_turn)<2,settled
        # Abruptly disconnect our own test process. Its peer must disappear without a logout.
        dropped,_=processes.pop('ore')
        dropped.kill();dropped.wait(timeout=30)
        (a/'watch-expiry').touch()
        wait([a/'expired.json'])
        bid=hashlib.sha256((b/'UserData/lane-pilot.key').read_text().lower().encode()).hexdigest()
        with service.lane.lock:
            checkpoint=json.loads(service.lane.db.execute('SELECT pose FROM pilots WHERE id=?',(bid,)).fetchone()[0])
        back=launch('ore-rejoined',ore=True,rejoin=b)
        wait([back/'restored.json',back/'peer.json'])
        restored=runtime.load(back/'restored.json')
        assert abs(restored['yaw']-checkpoint['flight']['yaw'])<.001
        assert abs(restored['yaw']-turn_b['ownYaw'])<.001
        xyz=[float(x) for x in re.findall(r'[XYZ]=([-\d.]+)',restored['pos'])]
        assert len(xyz)==3 and math.dist(xyz,checkpoint['flight']['pos'])<.005
        (a/'watch-range').touch();(back/'watch-range').touch()
        (a/'separate').touch()
        wait([a/'separated.json',back/'separated.json'])
        # Both independent local ledgers must settle their own consignment only once.
        for f in (a,back):(f/'deliver').touch()
        wait([a/'phase-69.json',back/'phase-69.json'])
        for name,(proc,folder) in processes.items():
            assert proc.wait(timeout=65)==0
            receipts[name]=runtime.load(folder/'phase-69.json')
            assert receipts[name]['passed'] and receipts[name]['actualPackagedClient']
    media(evidence/'supply',evidence/'supply.mp4')
    media(evidence/'ore',evidence/'ore.mp4')
    movie=evidence/'two-pilots.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-i',str(evidence/'supply.mp4'),'-i',str(evidence/'ore.mp4'),
        '-filter_complex','[0:v][1:v]hstack=inputs=2:shortest=1,scale=1920:-2','-c:v','libx264','-crf','18',
        '-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    runtime.write(evidence/'receipt.json',dict(exe=spec['sha256'],pilots=['supply','ore'],turns=[turn_a,turn_b],
        settled=settled,recovered=restored,settlement={k:v['presentationMetrics'] for k,v in receipts.items() if k!='ore'},
        localOnly=True,accounts='two disposable profiles',travel='fixture positioning at approach and destination',passed=True))
    print(movie,flush=True)


if __name__=='__main__':
    main()
