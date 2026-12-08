"""Common ordinary release, preserving unchanged source timestamps in the host."""
import ctypes,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];O=L/'Automation/Evidence/Interstellar492/normal'
sys.path.insert(0,str(L/'Tools'))
from UI298 import release
def build():
 p=L/'Tools/UI298/release.py';text=p.read_text('utf8')
 anchor='for f,data in changes.items():f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)';assert text.count(anchor)==1
 text=text.replace(anchor,'''for f,data in changes.items():
                f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
                if f.is_relative_to(HOST/SOURCE):
                    original=LAB/f.relative_to(HOST)
                    if original.is_file() and original.read_bytes()==data:
                        st=original.stat();os.utime(f,ns=(st.st_atime_ns,st.st_mtime_ns))''',1)
 exec(compile(text,str(p),'exec'),release.__dict__)
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 release.OUT=O;release.DEST=L/'Builds/Wayfarer-Playable-492';release.build(492)
if __name__=='__main__':build()
