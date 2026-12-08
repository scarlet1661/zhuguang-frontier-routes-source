"""Supplement the seat-blocked overview with seated head-turn views; same assets."""
import ctypes,sys,json
from pathlib import Path
sys.dont_write_bytecode=True
import capture as c
c.BUILD_DIR='detail'
c.INPUT_FILE='detail-audit-inputs.json'
c.PROBE=Path(__file__).with_name('struts_detail.inl')
names=['full-left','full-right','upper-left','upper-right']
c.SHOTS={108:[v+s for v in names for s in ['-before','-after']]+['restored']}
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 if sys.argv[1]=='build':c.build()
 elif sys.argv[1]=='gate':print(json.dumps(c.gate()[1]))
 else:print(json.dumps(c.capture(int(sys.argv[2])),ensure_ascii=False))
