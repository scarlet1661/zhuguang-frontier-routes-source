"""Exercise image-boundary handoff through budgeted Blender and a real capture command.

python test_render_priority.py OUTPUT -- CAPTURE_COMMAND ...  (OUTPUT must be new)
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent

def render_probe(folder):
    import bpy
    sys.path.insert(0,str(HERE))
    from resource_budget import acceptance_pending
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=1
    scene.cycles.device='CPU'
    scene.render.resolution_x=64
    scene.render.resolution_y=64
    scene.render.resolution_percentage=100

    def on_frame(s,*_):
        record=[s.frame_current,os.getpid(),time.perf_counter_ns()]
        with (folder/'starts.jsonl').open('a',encoding='utf8') as stream:
            print(json.dumps(record),file=stream)
        if s.frame_current==1:
            until=time.monotonic()+60
            while not acceptance_pending():
                if time.monotonic()>until:raise SystemExit('No primary request during first frame')
                time.sleep(.05)

    bpy.app.handlers.render_pre.append(on_frame)
    for i in range(1,4):
        scene.frame_set(i)
        bpy.data.objects['Cube'].rotation_euler[2]=i*.3
        scene.render.filepath=str(folder/f'{i}.png')
        bpy.ops.render.render(write_still=True)

def identity(path):
    return [path.stat().st_mtime_ns,hashlib.sha256(path.read_bytes()).hexdigest()]

def verify(folder,command):
    from resource_budget import acceptance_session
    folder.mkdir(parents=True,exist_ok=False)
    launcher=HERE.parent/'blender_budget.py'
    args=[sys.executable,'-B',str(launcher),'--background','--factory-startup','--disable-autoexec',
          '--python-exit-code','1','--python',__file__,'--','render-probe',str(folder)]
    with (folder/'art.log').open('wb') as log, subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW) as artist:
        until=time.monotonic()+90
        started=folder/'starts.jsonl'
        while not started.is_file() or not started.stat().st_size:
            if artist.poll() is not None or time.monotonic()>until:
                raise RuntimeError(f'First frame missing; see {log.name}')
            time.sleep(.05)
        requested=time.perf_counter_ns()
        with acceptance_session():
            granted=time.perf_counter_ns()
            first=identity(folder/'1.png')
            assert not (folder/'2.png').exists()
            with (folder/'acceptance.log').open('wb') as receipt:
                subprocess.run(command,stdout=receipt,stderr=subprocess.STDOUT,check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            assert len((folder/'starts.jsonl').read_text().splitlines())==1
            assert first==identity(folder/'1.png')
            finished=time.perf_counter_ns()
        assert artist.wait(timeout=60)==0
    starts=[json.loads(row) for row in (folder/'starts.jsonl').read_text().splitlines()]
    assert [row[0] for row in starts]==[1,2,3] and len({row[1] for row in starts})==1
    timeline=[starts[0][2],requested,granted,finished,starts[1][2]]
    assert timeline==sorted(timeline),timeline
    assert first==identity(folder/'1.png') and len({identity(folder/f'{i}.png')[1] for i in (1,2,3)})==3
    assert 'WF_ART resumed in same Blender process' in (folder/'art.log').read_text(errors='replace')
    result=dict(clock='monotonic nanoseconds',starts=starts,requested=requested,granted=granted,finished=finished,first=first,
                firstUnmodified=True,acceptanceExit=0)
    (folder/'handoff.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))

if __name__=='__main__':
    split=sys.argv.index('--')
    if sys.argv[split+1]=='render-probe':
        render_probe(Path(sys.argv[split+2]))
    else:
        verify(Path(sys.argv[1]).resolve(),sys.argv[split+1:])
