"""Retry only the diagnosed static-scene/camera fixture, preserving first failure."""
import sys, ctypes, importlib.util
from pathlib import Path
sys.dont_write_bytecode = True
import capture as c
L=c.LAB
c.OUT=c.OUT/'r1'
c.PROBE=L/'Tools/Materials480/visual-r1.inl'

def prepare():
    assert not c.OUT.exists()
    c.OUT.mkdir()
    r=c.read(c.OUT.parent/'comparison.json')
    r.update(fixtureSha256=c.sha(c.PROBE),previousAttempt=str(c.OUT.parent),
        reason='Static comparison freezes legacy mechanism/world actor tick with exact restore; no assertion removed. Use real orbit collision rule for berth camera.')
    c.write(c.OUT/'comparison.json',r)

def build():
    # Same compiler/host/ordinary-token guards. Copy unchanged source timestamps
    # like copy2: only this audit changed, not the 154 product translation units.
    sys.path.insert(0,str(L/'Tools/World278'))
    sys.path.insert(0,str(L/'Tools/Patrol334'))
    path=L/'Tools/Patrol334/flight_audit.py'
    spec=importlib.util.spec_from_file_location('flight_audit',path)
    m=importlib.util.module_from_spec(spec)
    code=path.read_text('utf8')
    old='for p,v in overrides.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)'
    assert code.count(old)==1
    code=code.replace(old,'''for p,v in overrides.items():
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
                    source=LAB/SOURCE/p.relative_to(target)
                    # Previous completed build proves identical product inputs.
                    if p.name not in edit_names and source.is_file():
                        st=source.stat();os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))''')
    exec(compile(code,str(path),'exec'),m.__dict__)
    prior=c.read(c.OUT.parent/'shipping/build.json')
    assert prior['hostRestored'] and prior['testOnly']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in prior['productionSources'].items()}==c.sources()
    sys.modules['flight_audit']=m
    c.build()

ctypes.windll.kernel32.SetErrorMode(0x8003)
if sys.argv[1]=='prepare':prepare()
elif sys.argv[1]=='build':build()
elif sys.argv[1]=='capture':print(c.capture(int(sys.argv[2])))
else:raise SystemExit('prepare|build|capture 720|1080')
