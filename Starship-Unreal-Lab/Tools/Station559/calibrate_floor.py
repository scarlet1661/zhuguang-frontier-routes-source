"""One measured private-MI correction; preserve all meshes/textures and first-pass evidence."""
import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
H = L / 'Automation/Work/Release382Assets'
E = L / 'Automation/Evidence/Station562/floor-calibration'
REL = 'Content/Station434/Finish559/MI_W09_Floor.uasset'
sys.path.insert(0, str(L / 'Tools'))
from Workflow.resource_budget import reserve

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v): p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode())

def main():
    assert not E.exists()
    spec = importlib.util.spec_from_file_location('guard562', L/'Tools/World279/native.py')
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g); g.idle(H)
    prior = read(L/'Automation/Evidence/Station559/native-signs/assets.json')['assets']
    assert all(sha(H/n)==h and sha(L/n)==h for n,h in prior.items())
    E.mkdir(parents=True); (E/'MI_W09_Floor-before.uasset').write_bytes((H/REL).read_bytes())
    deps = {}; queue = ['/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior']
    while queue:
        a = queue.pop(); n = 'Content/'+a.removeprefix('/Game/')+'.uasset'
        if n in deps: continue
        p = L/n
        if not p.is_file(): assert p.with_suffix('').is_dir(); continue
        deps[n] = sha(p)
        queue.extend(x.decode() for x in set(re.findall(rb'/Game/[A-Za-z0-9_/-]+', p.read_bytes())) if x.decode()!=a)
    made=[]
    try:
        for n,h in deps.items():
            p=H/n
            if p.exists(): assert sha(p)==h
            else: p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
        for phase in ('create','reload'):
            env=dict(os.environ,WF562_LAB=str(L),WF562_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
            args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('calibrate_floor_native.py')),*g.FLAGS]
            with reserve('texture',timeout=60): code=g.hidden(args,H,env,phase,E)
            assert code==0 and read(E/(phase+'.json'))['passed']
        assets={n:sha(H/n) for n in prior}
        assert [n for n in assets if assets[n]!=prior[n]]==[REL]
        assert all(sha(L/n)==h for n,h in prior.items())
        (L/REL).write_bytes((H/REL).read_bytes())
        write(E/'assets.json',dict(passed=True,assets=assets,importedAndReopened=True,changed=[REL],
             sourceReceipt=str(L/'Automation/Evidence/Station559/native-signs/assets.json'),
             reason='Reused floor median linear albedo 0.063/0.067/0.072 versus installed 0.33/0.34/0.35. Tint 4 restores moderate 0.25/0.27/0.29 without new texture, emission, lighting or exposure changes.',
             beforeTint=[1,1,1],afterTint=[4,4,4],geometryChanged=False,texturesChanged=False))
    finally:
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
    print('One private floor MI calibrated and reopened; other 26 assets unchanged.')

if __name__=='__main__':main()
