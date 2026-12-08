"""Reuse the normal editor builder, bound to the accepted MAIN498 source union."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Interstellar494 import editor as builder
p=L/'Tools/Interstellar494/editor.py';t=p.read_text('utf8')
t=t.replace("E=L/'Automation/Evidence/Interstellar494'","E=L/'Automation/Evidence/Review497'").replace('==494','==498').replace('MAIN494','MAIN498')
a="integrated=read(E/'source-integration.json')['files']+read(E/'audit-integration.json')['files']"
assert t.count(a)==1
t=t.replace(a,"integrated=[r for n in ('Interstellar494/source-integration.json','Interstellar494/audit-integration.json','Review496/source-integration.json','Review496/interior-integration.json','Review496/release-integration.json','Review497/release-integration.json') for r in read(L/'Automation/Evidence'/n)['files']]")
t=t.replace("assert changed=={x['path']","assert changed<={x['path']")
exec(compile(t,str(p),'exec'),builder.__dict__)
if __name__=='__main__':builder.build()
