"""Author checks in CPU headless Edge; all output outside the frozen package."""
import ctypes,json,subprocess
from pathlib import Path
from prepare import E,P,frozen,write
ctypes.windll.kernel32.SetErrorMode(0x8003)
before=frozen()
node=Path('C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/node')
report=E/'browser.json'
with (E/'browser.log').open('w',encoding='utf8') as log:
 r=subprocess.run([str(node/'bin/node.exe'),str(P/'source-legacy-p0/lp_checks.js'),str(node/'node_modules/playwright-core'),'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',str(P/'legacy.html'),str(report)],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=240)
assert r.returncode==0
d=json.loads(report.read_bytes());assert d['passed'],d['failures']
assert before==frozen()
write(E/'browser-receipt.json',dict(passed=True,checks=d['checks'],frozenUnchanged=True,headless=True,gpuDisabled=True))
print(json.dumps(dict(passed=True,checks=d['checks'])))
