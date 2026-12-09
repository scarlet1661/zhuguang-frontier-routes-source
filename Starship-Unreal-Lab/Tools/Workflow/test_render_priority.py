"""Exercise the elastic background-Blender budget: parallel lanes and a CPU cap that follows the machine.

python test_render_priority.py OUTPUT        (OUTPUT must be new; needs Blender and a mostly idle machine)

Contract under test (replaces the single-lane 20% rule and the image-boundary handoff):
* the cap rule itself: floor, ceiling, immediate drop, stepped recovery;
* two budgeted renders run at the same time;
* on an idle machine the shared cap climbs above the floor;
* when other programs load the machine the cap falls back to the floor within the same render.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))

def render_probe(folder,tag,frames):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=320
    scene.cycles.use_denoising=False
    scene.render.resolution_x=scene.render.resolution_y=384
    scene.render.resolution_percentage=100
    with (folder/f'{tag}.jsonl').open('a',encoding='utf8') as stream:
        print(json.dumps(['start',time.time()]),file=stream,flush=True)
        for i in range(1,frames+1):
            bpy.data.objects['Cube'].rotation_euler[2]=i*.3
            scene.render.filepath=str(folder/f'{tag}-{i}.png')
            bpy.ops.render.render(write_still=True)
        print(json.dumps(['end',time.time()]),file=stream,flush=True)

def launch(folder,tag,frames):
    args=[sys.executable,'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
          '--python-exit-code','1','--python',__file__,'--','render-probe',str(folder),tag,str(frames)]
    log=(folder/f'{tag}.log').open('wb')
    return subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW),log

def finish(folder,tag,process,log):
    assert process.wait(timeout=900)==0,f'{tag} failed; see {log.name}'
    log.close()
    text=(folder/f'{tag}.log').read_text(errors='replace')
    budget=json.loads(next(line for line in text.splitlines() if line.startswith('WF_BLENDER_BUDGET ')).split(' ',1)[1])
    span={k:v for k,v in (json.loads(row) for row in (folder/f'{tag}.jsonl').read_text().splitlines())}
    return budget,span

def verify(folder):
    import blender_budget as budget
    f,c,step=budget.FLOOR,budget.CEILING,budget.STEP_UP
    # The rule, without any process: idle machine climbs in steps, load drops at once, bounds hold.
    assert budget.next_cap(f,0)==f+step and budget.next_cap(c,0)==c and budget.next_cap(c-1,0)==c
    assert budget.next_cap(c,70)==max(f,100-70-budget.RESERVE) and budget.next_cap(c,100)==f
    assert budget.next_cap(f,100)==f and budget.next_cap(60,45)==100-45-budget.RESERVE
    cap=f
    for _ in range(40):cap=budget.next_cap(cap,5)
    assert cap==min(c,100-5-budget.RESERVE)
    # Lanes share one budget equally: under load the floor is split, when idle the free machine is.
    assert budget.next_cap(c,100,2)==f//2 and budget.next_cap(c,100,3)==f//3
    assert budget.next_cap(c,5,2)==(100-5-budget.RESERVE)//2
    folder.mkdir(parents=True,exist_ok=False)
    idle0,total0=budget.machine_seconds();time.sleep(1.5);idle1,total1=budget.machine_seconds()
    resting=100*(1-(idle1-idle0)/(total1-total0))
    # Two lanes at once.
    a,alog=launch(folder,'a',5);b,blog=launch(folder,'b',5)
    abudget,aspan=finish(folder,'a',a,alog);bbudget,bspan=finish(folder,'b',b,blog)
    overlap=min(aspan['end'],bspan['end'])-max(aspan['start'],bspan['start'])
    assert overlap>1,('Renders did not run side by side',aspan,bspan)
    assert abudget['lane']!=bbudget['lane'] and abudget['inJob'] and bbudget['inJob']
    assert min(abudget['cpuLimitPercent']['min'],bbudget['cpuLimitPercent']['min'])>=f//budget.LANES
    assert max(abudget['cpuLimitPercent']['max'],bbudget['cpuLimitPercent']['max'])<=c
    climbed=max(abudget['cpuLimitPercent']['max'],bbudget['cpuLimitPercent']['max'])
    if resting<40:assert climbed>f+step,('Cap stayed at the floor on an idle machine',resting,abudget,bbudget)
    # Outside load arrives during a render: the cap must come back down to the floor.
    cproc,clog=launch(folder,'c',70)  # long enough on an idle 22-thread machine to still be rendering when the load arrives
    while not (folder/'c.jsonl').is_file() or not (folder/'c.jsonl').stat().st_size:
        assert cproc.poll() is None,'c ended before it started rendering'
        time.sleep(.1)
    time.sleep(3)
    burn='import time\nend=time.monotonic()+10\nwhile time.monotonic()<end:pass'
    hogs=[subprocess.Popen([sys.executable,'-c',burn],creationflags=subprocess.CREATE_NO_WINDOW)
          for _ in range(os.cpu_count() or 4)]
    for hog in hogs:hog.wait()
    cbudget,cspan=finish(folder,'c',cproc,clog)
    assert cbudget['outsideLoadPercent']['max']>60,('The load generator did not register',cbudget)
    assert cbudget['cpuLimitPercent']['min']<=f,('Cap did not fall to the floor under load',cbudget)
    result=dict(restingMachinePercent=round(resting,1),overlapSeconds=round(overlap,1),a=abudget,b=bbudget,c=cbudget,
                secondsA=round(aspan['end']-aspan['start'],1),secondsB=round(bspan['end']-bspan['start'],1))
    (folder/'adaptive-budget.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print(json.dumps(result))

if __name__=='__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1]=='render-probe':
        i=sys.argv.index('--')
        render_probe(Path(sys.argv[i+2]),sys.argv[i+3],int(sys.argv[i+4]))
    else:
        verify(Path(sys.argv[1]).resolve())
