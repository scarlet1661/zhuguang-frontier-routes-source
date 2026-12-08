import datetime
import os
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"World279"))
import native
from shipping import LAB, E, base, read, write, sha

OUT=E/"MineMaterial284-20261101"


def main():
    native.idle(native.HOST)
    assert not read(E/"MiningGame283-20261101/review.json")["safeguards"]["desktopRelease"]
    known=read(E/"MiningAssembly282-20261101/cleanup.json")["sourceDigests"]
    inputs={k:v for k,v in known.items() if k.startswith("Content/Mining274/Materials/") or k.startswith("Content/Mining274/Textures/")}
    pond="Content/Wayfarer/Runtime/SurfacePorts162/AGP005B/Materials/MI_AGP005B_VPond.uasset"
    inputs[pond]=sha(LAB/pond)
    assert all(sha(native.HOST/n)==d for n,d in inputs.items())
    group="R"+datetime.datetime.now().strftime("%H%M%S")
    work=native.HOST/"Input284"/group
    work.mkdir(parents=True)
    report=OUT/group
    report.mkdir(parents=True)
    shutil.copy2(HERE/"materials.py",work/"materials.py")
    for phase in ("create","reopen"):
        env=dict(os.environ,WAYFARER_COMMANDLET="1",WAYFARER_MATERIAL284="fixed",WAYFARER_MATERIAL_PHASE=phase,PYTHONDONTWRITEBYTECODE="1")
        cmd=[str(base.ENGINE/"Binaries/Win64/UnrealEditor-Cmd.exe"),str(native.HOST/"HostProject.uproject"),
             "-run=pythonscript","-script="+str(work/"materials.py"),*native.FLAGS]
        code=native.hidden(cmd,native.HOST,env,phase,report)
        f=work/(phase+".json")
        if f.is_file():shutil.copy2(f,report/f.name)
        assert code==0 and f.is_file() and read(f)["passed"],str(report)
    assert all(sha(native.HOST/n)==d for n,d in inputs.items())
    directory=native.HOST/"Content/World284"/group
    outputs={f.relative_to(native.HOST).as_posix():sha(f) for f in directory.glob("*.uasset")}
    assert len(outputs)==6 and read(report/"create.json")["surfaces"]==read(report/"reopen.json")["surfaces"]
    write(OUT/"native.json",dict(passed=True,host=str(native.HOST),group=group,report=str(report),outputs=outputs,inputs=inputs,gpu=False))
    print("Six native variants persisted in",group,flush=True)


if __name__=="__main__":main()
