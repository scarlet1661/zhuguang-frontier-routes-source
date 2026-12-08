"""Build once in reusable Shipping host, then compare only cabin materials/lights."""
import sys,ctypes,importlib.util
from pathlib import Path
sys.dont_write_bytecode=True
import capture483r1 as c
L=c.LAB
def prepare():
    p=c.read(L/'Automation/Evidence/Materials480/interior/comparison.json')
    p.update(fixtureSha256=c.sha(c.PROBE),baselineVersion=480,
        reason='P11 lights present in both frames; only P8 materials differ. Previous dark aisle evidence reused.')
    c.write(c.OUT/'comparison.json',p)
def build():
    # Preserve timestamps for unchanged product sources; no broad rebuild by touching every file.
    sys.path.insert(0,str(L/'Tools/World278'));sys.path.insert(0,str(L/'Tools/Patrol334'))
    path=L/'Tools/Patrol334/flight_audit.py';spec=importlib.util.spec_from_file_location('flight_audit',path)
    m=importlib.util.module_from_spec(spec);code=path.read_text('utf8')
    old='for p,v in overrides.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)';assert code.count(old)==1
    code=code.replace(old,'''for p,v in overrides.items():
                    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
                    source=LAB/SOURCE/p.relative_to(target)
                    if p.name not in edit_names and source.is_file():
                        st=source.stat();os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns))''')
    exec(compile(code,str(path),'exec'),m.__dict__);sys.modules['flight_audit']=m;c.build()
ctypes.windll.kernel32.SetErrorMode(0x8003)
if sys.argv[1]=='prepare':prepare()
elif sys.argv[1]=='build':build()
elif sys.argv[1]=='capture':print(c.capture(int(sys.argv[2])))
elif sys.argv[1]=='gate':print(c.gate()[1])
else:raise SystemExit('prepare|build|capture 720|1080|gate')
