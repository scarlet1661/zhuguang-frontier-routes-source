"""Deterministic, isolated K01 packing-shell cook. No full ship import."""
from kiln import HERE,OUT,issue,digest
from pathlib import Path
import subprocess,sys,json
from freight_press import report
from freight_finish import finish

ROOT=OUT/'pressure103'
ASSETS=('M_Freight','T_Insulated','T_CrateResponse','SM_Insulated1','SM_Insulated4')
def inputs():
    return {k:digest(HERE/k)for k in ('freight_cook.py','freight_press.py','freight_finish.py','freight_editor.py')}
def models():
    ROOT.mkdir(exist_ok=True)
    tag=ROOT/'proof.json'
    sums={k:digest(HERE/k)for k in ('freight_press.py','freight_finish.py')}
    if tag.exists():
        d=json.loads(tag.read_text('utf8'))
        if d['source']==sums and all(digest(ROOT/k)==v for k,v in d['export'].items()):return d
    assert not (ROOT/'receipt.json').exists()
    exe=Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
    cmd=[str(exe),'-B',str(HERE.parent/'blender_budget.py'),'--background','--factory-startup','--disable-autoexec',
        '--python-exit-code','1','--python',str(HERE/'freight_press.py'),'--',str(ROOT)]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    finish(ROOT)
    proof={k:digest(ROOT/k) for k in ('T_Insulated.png','T_CrateResponse.png','SM_Insulated1.fbx','SM_Insulated4.fbx')}
    data=dict(source=sums,export=proof,layers=[report(k) for k in (False,True)])
    tag.write_text(json.dumps(data,indent=2),'utf8')
    return data

def setup(host):
    import shutil
    data=models()
    (host/'IsolatedPressure').write_text('983')
    for file in data['export']:shutil.copyfile(ROOT/file,host/file)
    script=host/'pressure.py'
    shutil.copyfile(HERE/'freight_editor.py',script)
    return script

if __name__=='__main__':
    data=models()
    if '--form' not in sys.argv:
        issue('pressure103',983,'FirstHaulPress','FIRST_HAUL_PRESS',inputs,setup,ASSETS,
            dict(atlas=2048,exports=data['export'],bounds=[v['bounds'] for v in data['layers']]))
