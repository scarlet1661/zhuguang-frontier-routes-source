import os,sys,json,shutil,datetime
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools/World279'));import native as runner
sys.path.insert(0,str(LAB/'Tools'));from Workflow.resource_budget import reserve
from Session370.capture import read,write,sha

def main():
    host=runner.HOST;runner.idle(host)
    receipt=read(LAB/'Automation/Evidence/Planet428/world04-native/receipt.json')
    small=LAB/'Automation/Work/Exterior427Assets'
    for rel,h in receipt['assets'].items():
        p=small/rel;q=host/rel;assert sha(p)==h
        if not q.exists():q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
        assert sha(q)==h
    out=LAB/'Automation/Evidence/Planet428/outer-ready'
    assert not (out/'receipt.json').exists()
    stamp=datetime.datetime.now().strftime('%H%M%S')
    for suffix in ('.log','-safety.json'):
        p=out/('create'+suffix)
        if p.exists():p.rename(out/('create-failed-'+stamp+suffix))
    args=[str(runner.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(host/'HostProject.uproject'),'-run=pythonscript','-script='+str(HERE/'outer_prepare.py'),*runner.FLAGS]
    for phase in ('create','reload'):
        env=dict(os.environ,WF428_OUTER_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        with reserve('texture',timeout=60):ret=runner.hidden(args,host,env,phase,out)
        assert ret==0 and read(out/(phase+'.json'))['passed']
    assert read(out/'create.json')==read(out/'reload.json')
    write(out/'receipt.json',dict(passed=True,assets={str(p.relative_to(host)):sha(p) for folder in ('Placed','Reuse','Materials') for p in (host/'Content/World428'/folder).glob('*.uasset')},assemblySha256=sha(out/'assembly.json'),installed=False,gpuVerified=False))
    print('105 WORLD04 instances prepared; isolated collision/material clones reopened.')

if __name__=='__main__':main()
