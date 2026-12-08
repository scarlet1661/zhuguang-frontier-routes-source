"""Import the two frozen GP008 assets, reopen them, then copy only the three qualified assets."""
import importlib.util
import os
import shutil
from pathlib import Path

here=Path(__file__).resolve().parent
lab=here.parents[1]
spec=importlib.util.spec_from_file_location("star_material_host",here.parent/"World279/native.py")
host=importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)
out=lab/"Automation/Evidence/DrivePlume330-r2/native"
out.mkdir(parents=True,exist_ok=True)
source=lab.parent/"Starship-Interior/artifacts/gameplay-art/ART-GP-008-combat-feedback-v1/staging-p1"
for file,digest in [("fbx/SM_GP008_ThrustCone.fbx","20df1c0d57fafb3dd55e89f15177b7e4c4f7ff31deb3ca5c09dcbf7d0c7bedd4"),("textures/standard/T_GP008_thrust.png","690ec7f94f4bae131c851b133ab0cea9cd10a0fbea6708f3de15b89e8606d2ba")]:
    assert host.sha(source/file)==digest
host.idle(host.HOST)
names=["M_K01_Exhaust","T_GP008_thrust","SM_GP008_ThrustCone"]
env=dict(os.environ,WF_PLUME330_HOST=str(host.HOST),WF_PLUME330_GP008=str(source),WAYFARER_COMMANDLET="1",PYTHONDONTWRITEBYTECODE="1")
# The engine parses the -script argument itself. Use the ASCII host path.
script=host.HOST/"plume330-material.py"
shutil.copy2(here/"material.py",script)
args=[str(host.base.ENGINE/"Binaries/Win64/UnrealEditor-Cmd.exe"),str(host.HOST/"HostProject.uproject"),"-run=pythonscript","-script="+str(script),*host.FLAGS]
for phase in ("create","reload"):
    report=out/(phase+".json")
    if phase=="create" and report.is_file() and host.read(report)["passed"]:continue
    env.update(WF_PLUME330_PHASE=phase,WF_PLUME330_REPORT=str(report))
    assert host.hidden(args,host.HOST,env,phase,out)==0 and host.read(report)["passed"],str(out/(phase+".log"))
for name in names:
    relative=Path("Content/Plume330")/(name+".uasset")
    dest=lab/relative
    dest.parent.mkdir(exist_ok=True)
    shutil.copy2(host.HOST/relative,dest)
    assert host.sha(dest)==host.sha(host.HOST/relative)
print("Native texture, cone and material reloaded and installed.")

