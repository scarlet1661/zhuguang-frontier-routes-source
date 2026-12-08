import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools/World279'));import native as runner
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.resource_budget import reserve

def main():
    host=runner.HOST;runner.idle(host)
    out=LAB/'Automation/Evidence/Planet428/surface-material'
    assert not (out/'receipt.json').exists()
    paths=['Content/World261/R9aa674b2/Textures/T_W01_'+n+'.uasset' for n in
           ('agri_world_albedo','agri_world_clouds','agri_world_night','mining_moon_albedo')]
    approved=read(LAB/'Automation/Evidence/World261-20261031/acceptance-summary.json')['native']['assets']
    assert all(sha(host/p)==approved[p] for p in paths)
    args=[str(runner.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(host/'HostProject.uproject'),
          '-run=pythonscript','-script='+str(HERE/'surface_material.py'),*runner.FLAGS]
    for phase in ('create','reload'):
        with reserve('texture',timeout=60):
            result=runner.hidden(args,host,dict(os.environ,WF428_SURFACE_PHASE=phase,WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1'),phase,out)
        assert result==0 and read(out/(phase+'.json'))['passed']
    assert read(out/'create.json')==read(out/'reload.json')
    assert all(sha(host/p)==approved[p] for p in paths)
    asset='Content/Planet428/Materials/M_PlanetSurface.uasset'
    write(out/'receipt.json',dict(passed=True,assets={asset:sha(host/asset)},textures={p:approved[p] for p in paths},
                                shaderSHA256=sha(HERE/'Surface.hlsl'),installed=False,gpuVerified=False))
    print('Planet surface material created and reopened; frozen textures unchanged.')

if __name__=='__main__':main()
