"""Trial only in the existing isolated QA host, with exact backup and restoration."""
import ctypes
import argparse
import datetime
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

LAB=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--all-stations',action='store_true');options=parser.parse_args()
spec=importlib.util.spec_from_file_location('observer',LAB/'Tools/Verify-ShippingRuntime.py')
observer=importlib.util.module_from_spec(spec); spec.loader.exec_module(observer)
assert observer.normal_token(observer.kernel.GetCurrentProcess()), 'Ordinary user token required'
assert not any(n in ('unrealeditor.exe','unrealeditor-cmd.exe','consent.exe') for n in observer.processes().values())
planpath=LAB/'Automation/Evidence/lighting-preview-host.json'
plan=json.loads(planpath.read_text(encoding='utf-8-sig')); qa=Path(plan['host']).resolve()
assert qa==Path(os.environ['TEMP'])/'WayfarerStartupQA/20261023-162604-eead6085'
kernel=observer.kernel
kernel.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
kernel.CreateFileW.restype=ctypes.c_void_p
def acquire():
    handle=kernel.CreateFileW(str(qa/'Automation/headless.lock'),0xC0000000,0,None,4,0x80,None)
    assert handle != ctypes.c_void_p(-1).value,'QA host is busy; do not modify it'
    return handle
log=(LAB/'Automation/Evidence/LightingPreview/20261023-195453-258-Current/render.log').read_text(encoding='utf-8-sig')
ids=sorted(set(re.findall(r'Non-Nanite VSM page overlap performance Warning, \d+, (wpart_\d+)',log)))
assert len(ids)==18
manifest=json.loads((LAB/'SourceData/RuntimeWorld/import-manifest.json').read_text(encoding='utf-8-sig'))
parts={p['id']:p for p in manifest['parts']}
if options.all_stations:
    siblings=[]
    for i in ids:
        base=parts[i]
        for offset,port in ((726,'relay'),(1452,'meadow')):
            sibling='wpart_%05d'%(int(i.removeprefix('wpart_'))+offset);p=parts[sibling]
            assert p['sourcePath'].startswith('OrbitalWorld/'+port+'/')
            assert p['triangles']==base['triangles'] and p['slots']==base['slots']
            size=lambda q:[b-a for a,b in zip(q['boundsMin'],q['boundsMax'])]
            assert max(abs(a-b) for a,b in zip(size(p),size(base)))<.05
            siblings.append(sibling)
    ids+=siblings
materials={s for i in ids for s in parts[i]['slots']}
sha=observer.sha
entries={f['path']:f['sha256'].lower() for f in plan['files']}
selected=[p for p in entries if p.startswith('Content/Wayfarer/Runtime/World/Meshes/') and any(p.endswith('_'+i+'.uasset') for i in ids)]
selected += ['Content/Wayfarer/Runtime/World/Materials/MI_'+m+'.uasset' for m in sorted(materials)]
assert len(selected)==len(ids)+len(materials)
for rel in selected: assert sha(qa/rel)==entries[rel]
lease=acquire()
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
out=LAB/'Automation/Evidence/ShadowTrial'/stamp; out.mkdir(parents=True)
backup=LAB/'Automation/Backups'/('main131-shadow-trial-'+stamp); backup.mkdir(parents=True)
for rel in selected:
    dest=backup/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(qa/rel,dest)
shutil.copy2(planpath,backup/'lighting-preview-host.json')
request=dict(actorIds=ids,files={p:entries[p] for p in selected})
(qa/'Automation/shadow-trial.json').write_text(json.dumps(request,indent=2),encoding='utf-8')
(out/'request.json').write_text(json.dumps(request,indent=2),encoding='utf-8')
exe=Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
args=[str(exe),str(qa/'WayfarerStartupQA.uproject'),'-run=pythonscript',
      '-script='+str(LAB/'Content/Python/test_runtime_shadow_nanite.py'),'-nullrhi','-unattended',
      '-nosplash','-nosound','-NoAudio','-NoCrashDialog','-notraceserver',
      '-DisablePlugins=UdpMessaging,TcpMessaging,TraceUtilities','-stdout','-FullStdOutLogOutput','-abslog='+str(out/'prepare.log')]
env=os.environ.copy();env['WAYFARER_COMMANDLET']='1'
process=None; status=dict(state='preparing',originalProjectModified=False,qaRestored=False,output=str(out))
changed={}; modified_plan=None
try:
    with (out/'stdout.log').open('wb') as stdout,(out/'stderr.log').open('wb') as stderr:
        process=subprocess.Popen(args,cwd=qa,env=env,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                                 shell=False,creationflags=subprocess.CREATE_NO_WINDOW)
        print('Shadow QA preparation PID',process.pid,';',out,flush=True)
        start=time.monotonic(); samples=0
        while process.poll() is None:
            assert observer.windows(process.pid)==0 and 'consent.exe' not in observer.processes().values()
            assert time.monotonic()-start<240
            samples+=1;time.sleep(.1)
        code=process.returncode;process=None
    status.update(prepareExit=code,observationSamples=samples)
    assert code==0
    result=json.loads((qa/'Automation/shadow-trial-result.json').read_text(encoding='utf-8'))
    shutil.copy2(qa/'Automation/shadow-trial-result.json',out/'geometry-material-collision.json')
    for item in result['meshes']+result['materials']:
        rel=item['path']; assert rel in selected and sha(qa/rel)==item['sha256']
        changed[rel]=item['sha256']
        dest=out/'Candidate'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(qa/rel,dest)
    for item in plan['files']:
        if item['path'] in changed: item['sha256']=changed[item['path']].upper()
    planpath.write_text(json.dumps(plan,indent=2),encoding='utf-8');modified_plan=sha(planpath)
    powershell=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
    kernel.CloseHandle(lease);lease=None  # The fixed renderer acquires this same lease.
    status['state']='rendering';observer.write(out/'status.json',status)
    status['stations']=[]
    for port in (('haven','relay','meadow') if options.all_stations else ('haven',)):
        before=set((LAB/'Automation/Evidence/LightingPreview').iterdir())
        run=subprocess.run([str(powershell),'-NoProfile','-File',str(LAB/'Tools/Render-LightingPreview.ps1'),'-Profile','Current','-Station',port],
                           shell=False,creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,timeout=660)
        (out/('render-runner-'+port+'.log')).write_bytes(run.stdout+run.stderr)
        assert run.returncode==0, 'Fixed rendering failed; inspect render-runner-'+port+'.log'
        after=set((LAB/'Automation/Evidence/LightingPreview').iterdir())-before
        assert len(after)==1
        capture=after.pop(); text=(capture/'render.log').read_text(encoding='utf-8-sig')
        warning_lines=[s for s in text.splitlines() if '[VSM]' in s]
        status['stations'].append(dict(station=port,preview=str(capture),vsmWarnings=warning_lines))
        observer.write(out/'status.json',status)
        print('Completed station',port,'VSM warnings',len(warning_lines),flush=True)
    status.update(state='completed',queueWarningAbsent=all(not s['vsmWarnings'] for s in status['stations']))
except Exception as error:
    status.update(state='failed',error=str(error))
    raise
finally:
    if process is not None and process.poll() is None: process.kill();process.wait()
    # The entire QA session is exclusive: no editor/user process may edit it.
    assert not any(n in ('unrealeditor.exe','unrealeditor-cmd.exe') for n in observer.processes().values()), 'QA still occupied; leave backup for safe recovery'
    if lease is None:lease=acquire()
    for rel in selected:
        if rel in changed: assert sha(qa/rel)==changed[rel], 'Later QA modification; refuse overwrite'
        shutil.copy2(backup/rel,qa/rel)
        assert sha(qa/rel)==entries[rel]
    if modified_plan:
        assert sha(planpath)==modified_plan,'Later manifest modification'
        shutil.copy2(backup/'lighting-preview-host.json',planpath)
    status['qaRestored']=True;status['backup']=str(backup)
    observer.write(out/'status.json',status)
    kernel.CloseHandle(lease)
print(json.dumps(status,ensure_ascii=True),flush=True)
