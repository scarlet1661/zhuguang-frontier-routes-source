"""One bounded worker for the accepted engine test, new cook and exact-build cameras."""
import argparse, datetime, importlib.util, json, os, subprocess, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
import release
sys.path.insert(0,str(HERE.parent/'Workflow'))
import gpu_queue
from builds import write

OUT=release.OUT
def child(script,*args):
    subprocess.run([sys.executable,'-B','-X','utf8',str(script),*args],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
def status(phase,**extra):
    write(OUT/'release-status.json',dict(phase=phase,at=datetime.datetime.now().astimezone().isoformat(),pid=os.getpid(),**extra))
def normal_smoke(height):
    spec=importlib.util.spec_from_file_location('optical292',HERE.parent/'Mining274/flight.py')
    runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
    runner.OUT=runner.PREVIEW=OUT/'normal';runner.DEST=release.DEST
    runner.paths=lambda:(release.ship.HOST,release.DEST)
    sys.argv=[__file__,str(height)]
    runner.main()
    out=OUT/'normal'
    receipt=out/f'flight{height}.json'
    run=release.ship.read(receipt)
    assert run['passed'] and run['pid'] is None and run['phases']==[28,29]
    assert run['sha256']==release.ship.sha(Path(release.ship.read(out/'static.json')['exe']))
    run.update(task='MAIN292',purpose='actual desktop candidate, synthetic optical campaign')
    write(receipt,run);write(Path(run['output'])/'status.json',run)
    sys.path.insert(0,str(HERE.parent/'World286'))
    import normal_pixels
    normal_pixels.main(out,height)
def run(budget):
    assert release.ship.read(OUT/'native.json')['passed']
    until=time.monotonic()+budget
    while not (OUT/'normal/static.json').is_file():
        try:
            status('cook-admission')
            release.build()
        except TimeoutError as err:
            if 'deferred by CPU-work lane' not in str(err):raise
            status('cook-wait',reason=str(err))
            if time.monotonic()>=until:
                status('held',reason='CPU cook lane busy',resume='Tools/Flight292/pipeline.py');return
            time.sleep(30)
    static=release.ship.read(OUT/'normal/static.json')
    assert static.get('version')==292 and not static['testOnly']
    if not (OUT/'shipping/ready.json').exists():
        status('build-test-executable')
        child(HERE/'probe.py','build')
    for view in ('cockpit','external'):
        child(HERE.parent/'Workflow/gpu_queue.py','submit','--lane','motion-commission','--version','292','--height','1080','--view',view)
    until=time.monotonic()+budget
    while True:
        if gpu_queue.idle():
            status('flight-visual')
            child(HERE.parent/'Workflow/gpu_queue.py','drain')
            if (OUT/'journey.json').is_file() and release.ship.read(OUT/'journey.json')['completed']:break
        if time.monotonic()>=until:
            status('held',reason='GPU camera capture pending',resume='Tools/Flight292/pipeline.py');return
        time.sleep(30)
    for size in (1080,720):
        previous=OUT/'normal'/f'flight{size}.json'
        if previous.exists() and release.ship.read(previous)['passed']:continue
        status('normal-client',height=size)
        normal_smoke(size)
    status('ready-for-visual-review',desktopChanged=False)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--wait-seconds',type=int,default=900)
    opts=a.parse_args();assert 0<=opts.wait_seconds<=1800
    # Refuse duplicate workers, including across Codex turns.
    with gpu_queue.worker(OUT/'pipeline') as locked:
        if not locked:raise SystemExit('Flight292 worker already active')
        try:run(opts.wait_seconds)
        except BaseException as err:
            status('failed',reason=repr(err));raise
