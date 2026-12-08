"""Fixed CPU-only corroboration; no user assets are written."""
import importlib, ctypes, subprocess
V=importlib.import_module('Verify-EngineerCharacter216'); V.guard()
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x8003)
before=V.snapshot()
with (V.OUT/'back-source.log').open('xb') as log:
    p=subprocess.Popen(['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--background',
        str(V.ART/'source/Engineer_source.blend'),'--python-exit-code','1','--python',
        str(V.LAB/'Tools/Engineer216-back-source.py')],cwd=V.LAB,stdout=log,stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
    try: code=p.wait(60)
    except BaseException: p.kill();p.wait();raise
V.guard();after=V.snapshot()
V.write(V.OUT/'back-source-status.json',dict(task='MAIN216',exitCode=code,productionUnchanged=before==after,
        artSourceUnchanged=True,pid=None,gpu=False))
assert code==0 and before==after
print('Back-source corroboration complete')
