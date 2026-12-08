"""Run/collect the one required ordinary freight journey; never touches a personal profile."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair400';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'));sys.path.insert(0,str(LAB/'Tools/UI298'))
import release
from Session370.capture import read,write,sha

def flow():
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    release.OUT=OUT;release.DEST=LAB/'Builds/Wayfarer-Playable-400'
    if not (OUT/'flow.json').exists():release.smoke('flow')
    r=read(OUT/'flow.json');assert r['passed'] and r['pid'] is None and r['sha256']==read(OUT/'plan.json')['normalExecutableSHA']
    result=Path(r['output']);reports=[read(result/f'phase-{n}.json') for n in range(4)]
    assert all(v['passed'] for v in reports)
    names={c['name']:c['pass'] for v in reports for c in v['checks']}
    required=['real client locked save blocks departure without altering campaign','leaving helm retains automatic navigation','fault remains after full process restart','physical terminal repair survives packaged resource bindings','repair stays complete after full process restart']
    assert all(names.get(n) is True for n in required)
    write(OUT/'freight.json',dict(r,crossProcessFreight=True,flightHandoff=True,transactionRecovery=True,rawReceiptSHA=sha(OUT/'flow.json'),assertions=required))
    print(dict(passed=True,ordinaryClient=r['sha256'],output=str(result)))

if __name__=='__main__':flow()
