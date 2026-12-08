"""Read-only author-sample regression, headless CPU Edge; report outside frozen package."""
import subprocess,json,hashlib,ctypes
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review388';PKG=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-12-patrol-practice-v1/staging-motion'
def hashes():return {p.relative_to(PKG).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in PKG.rglob('*') if p.is_file()}
before=hashes();ctypes.windll.kernel32.SetErrorMode(0x8003)
script=(PKG/'source-motion/u12m_checks.js').read_text('utf8')
needle='executablePath: edge, headless: true';assert script.count(needle)==1
script=script.replace(needle,"executablePath: edge, headless: true, args: ['--disable-gpu', '--no-first-run', '--disable-background-networking']")
tool=OUT/'u12m_checks_cpu.js';tool.write_text(script,'utf8')
node=Path('C:/Users/A/.cache/codex-runtimes/codex-primary-runtime/dependencies/node')
report=OUT/'browser';report.mkdir(exist_ok=True)
with (OUT/'browser.log').open('w',encoding='utf8') as log:
 result=subprocess.run([str(node/'bin/node.exe'),str(tool),str(node/'node_modules/playwright-core'),'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',str(PKG/'motion.html'),str(report)],stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=360)
assert result.returncode==0
d=json.loads((report/'motion-checks.json').read_text('utf8'));assert not d['failures'],d['failures']
assert hashes()==before
print(json.dumps(dict(passed=True,checks=d['checks'],frozenUnchanged=True,headless=True,gpuDisabled=True)))
