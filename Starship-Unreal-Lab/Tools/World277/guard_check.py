"""Deterministic PID-reuse regression; uses fake handles, never kills a process."""
import json
from types import SimpleNamespace
from pathlib import Path
import owned
def main():
 original=(owned.K,owned.alive,owned.started);opened=[];closed=[];stopped=[];live={101:False,202:True,303:True};birth={101:10,202:30,303:5}
 fake=SimpleNamespace(OpenProcess=lambda rights,inherit,pid:opened.append(pid) or {3:303,4:202}[pid],CloseHandle=lambda h:closed.append(h),TerminateProcess=lambda h,code:stopped.append(h))
 owned.K=fake;owned.alive=lambda h:live[h];owned.started=lambda h:birth[h]
 checks=[]
 try:
  o=object.__new__(owned.Owned);o.rows={1:(101,10)};o.history=[1]
  o.discover({3:dict(parent=1)})
  checks.append(dict(name='exited parent PID never followed',passed=not opened))
  live[101]=True;o.discover({3:dict(parent=1)})
  checks.append(dict(name='older process cannot be child of this parent incarnation',passed=3 not in o.rows and 303 in closed))
  o.discover({4:dict(parent=1)})
  checks.append(dict(name='live parent and newer child retained by handle',passed=o.rows.get(4)==(202,30)))
  live[101]=False;o.stop()
  checks.append(dict(name='stop uses only retained live handle, not an exited/recycled PID',passed=stopped==[202]))
 finally:owned.K,owned.alive,owned.started=original
 p=Path(__file__).resolve().parents[2]/'Automation/Evidence/MiningTrial277-20261031/guard-check.json'
 r=dict(checks=checks,passed=all(x['passed'] for x in checks),realProcessTerminated=False);p.write_text(json.dumps(r,indent=2),'utf-8');print(json.dumps(r));assert r['passed']
if __name__=='__main__':main()
