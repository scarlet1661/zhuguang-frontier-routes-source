import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review500';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370 import capture as c
def run(height,lift=False):
    c.OUT=E/('client/terminal-lift' if lift else 'client/terminal')
    c.SHOTS={108:['lift-deck-installed']} if lift else {126:['industrial-hall-entry','industrial-hall-counter']}
    if lift:
        from Lift484.capture import native_identity
        c.native_identity=native_identity
    else:c.native_identity=lambda:E/'industrial-seed.json'
    r=c.capture(height,normal=O)
    if r.get('deferred'):return r
    m=c.read(c.OUT/f'shipping/{height}/phase-{108 if lift else 126}.json')['presentationMetrics']
    assert m['passed'] and m['normalEntry'] and (m['installedAssets'] if lift else m['noTransactions'])
    c.write(O/f'{"lift" if lift else "hall"}{height}.json',dict(r,resolution=[height*16//9,height],output=str(c.OUT/f'shipping/{height}'),normalEntry=True,installedAssets=True))
    return dict(passed=True,height=height,lift=lift)
if __name__=='__main__':print(run(int(sys.argv[-1]),sys.argv[1]=='lift'))
