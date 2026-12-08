"""Same-save order screenshots in an isolated test-only MAIN354 Shipping client."""
import argparse
import ctypes
import sys
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Patrol334'))
import flight_audit as audit

audit.STATIC=audit.LAB/'Automation/Evidence/Ledger354/normal/static.json'
audit.OUT=audit.LAB/'Automation/Evidence/Orders355/shipping'
SEED=audit.LAB/'Automation/Evidence/Meadow353/shipping/1080/post-sale-test-fixture.json'
SEED_SHA='3bc190267522d27623d08ceeb99f7d46ea766968f7835b73d5b88dadf5e2c9f6'

def run(action):
    assert audit.sha(SEED)==SEED_SHA
    if action=='build':
        audit.build(prepare=lambda:audit.OUT.mkdir(parents=True,exist_ok=True),
            audit=audit.LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerLedger354Audit.inl'},
            edit_source=lambda name,data:(HERE/'OrdersAudit.inl').read_bytes(),
            marker='orders355 exact saved campaign')
    else:
        build=audit.read(audit.OUT/'build.json');stock=audit.read(audit.STATIC)
        assert build['testOnly'] and build['hostRestored'] and build['productionSources']==stock['sourceHashes']
        for order in ('meadow_return','relief'):
            folder=audit.OUT/action/order
            names=(['nx-orders-a.png','nx-orders-b.png'] if order=='meadow_return' else [])+['nx-taken.png','nx-loading.png','nx-ready.png','nx-departed.png']
            expected=len(names)
            if not (folder/'measured.json').is_file() or audit.read(folder/'measured.json').get('client')!=build['sha'] or not (folder/'originals.json').is_file():
                audit.render(int(action),seed=SEED.read_bytes(),expected_samples=expected,meadow_orders=True,order_choice=order)
                audit.write(folder/'originals.json',{name:audit.sha(folder/name) for name in names})
            r=audit.read(folder/'measured.json');images=audit.read(folder/'originals.json')
            assert r['client']==build['sha'] and r['size']==int(action) and r['samples']==expected and r['seedSha256']==SEED_SHA
            assert audit.read(folder/'phase-94.json')['passed'] and set(images)==set(names) and all(audit.sha(folder/n)==h for n,h in images.items())
    assert audit.sha(SEED)==SEED_SHA

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('action',choices=['build','720','1080'])
    run(cli.parse_args().action)
