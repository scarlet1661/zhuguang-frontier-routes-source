"""Continue P7 comparison after fixing the audit's null JSON failure receipt."""
import sys,ctypes
from pathlib import Path
sys.dont_write_bytecode=True
import capture as c
ROOT=c.ROOT;OLD=ROOT/'compare';OUT=ROOT/'compare-r2'
c.DIGEST='e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'
c.OUT=OUT;c.PROBE=OUT/'WayfarerTerminal372Audit.inl'
def prepare():
    assert not OUT.exists();OUT.mkdir()
    raw=(OLD/'WayfarerTerminal372Audit.inl').read_text('utf8')
    old='static Map Loaded,Exposure,MeasuredExposure;';assert raw.count(old)==1
    c.PROBE.write_text(raw.replace(old,'static Map Loaded,Exposure,MeasuredExposure=Make({});'),'utf8')
    r=c.read(OLD/'comparison.json');r.update(fixtureSha256=c.sha(c.PROBE),previousAttempt=str(OLD),reason='Exact executable code-section symbol recovery located crash in Finish JSON serialization of unset MeasuredExposure; preserve the failing assertion instead of crashing.')
    c.write(OUT/'comparison.json',r)
if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='build':c.build()
    elif sys.argv[1]=='capture':print(c.capture(int(sys.argv[2])))
