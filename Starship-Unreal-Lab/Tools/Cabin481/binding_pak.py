"""Package only the reviewed JSON, without recooking or changing the accepted executable."""
import os,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools/Vessel472'))
import bundle
E=L/'Automation/Evidence/Cabin481';H=L/'Tools/Cabin481'
g=bundle.load_guard();out=E/'binding-pak';out.mkdir(exist_ok=True)
p=H/'candidate/bindings.json';assert bundle.sha(p)==bundle.read(H/'overlay.json')['bindingCandidate']
response=out/'response.txt';response.write_text(f'"{p}" "../../../WayfarerCandidate/Content/Vessels/C03/bindings.json"\n',encoding='utf-8')
target=out/'Cabin481_P.pak';assert not target.exists()
assert g.hidden([str(g.base.ENGINE/'Binaries/Win64/UnrealPak.exe'),str(target),'-Create='+str(response),'-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0'],L,os.environ.copy(),'pak',out)==0
bundle.write(out/'receipt.json',dict(source=str(p),sourceSHA256=bundle.sha(p),pak=str(target),pakSHA256=bundle.sha(target),testOnly=True,installed=False))
print('One JSON-only isolated patch ready.')
