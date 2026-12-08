"""Complete receipt validation for the already finished MAIN364 run; never relaunch it."""
import datetime
import json
import shutil
from pathlib import Path
import publish364 as current

current.configure()
release = current.release
out = release.E / 'ShippingAcceptance/20261105-172954-playable273-crewdrive720-29eee700'
status = release.read(out / 'status.json')
assert status['mode'] == 'crewdrive720' and status['state'] == 'stopped' and status['error'] == ''
assert status['pid'] is None and status['phases'] == [80] and status['sha256'] == current.identity()
assert release.read(current.OUT / 'crewdrive720.json') == status
report = release.read(out / 'phase-80.json')
assert report['passed'] and report['actualPackagedClient'] and all(c['pass'] for c in report['checks'])
assert not any(report[k] for k in ('personalSaveAccessed', 'nativeWindow', 'osInput'))
metrics = report['presentationMetrics']
frames = ['drive-damaged', 'choice', 'haven', 'resumed', 'yard-inspect', 'yard-quote', 'yard-own',
          'stopover-order', 'drive-equipped', 'crew-arrived', 'crew-bypass', 'crew-console',
          'drive-patched', 'crew-ledger', 'crew-history']
assert metrics['passed'] and [r['file'] for r in metrics['samples']] == ['return-' + n + '.png' for n in frames]
assert all((out / r['file']).stat().st_size > 1024 for r in metrics['samples'])
window = metrics['ledger']['completed']
assert window['crewCost'] == 80 and window['realized'] == window['cashDelta'] == 1446
assert metrics['ledger']['credits'] == 2456 and metrics['finalState']['stage'] == 'settled'
fixture = Path(status['fixture']).resolve()
assert fixture.parent == (current.DEST / 'Windows/WayfarerCandidate/Automation/Verification').resolve()
assert fixture.name == 'save_package_29eee700' or fixture.name.startswith('save_package_29eee700')
assert not fixture.is_symlink()
assert release.sha(Path(status['exe'])) == status['sha256']
assert not (current.DEST / 'Windows/WayfarerCandidate/PlayerData').exists()
start = datetime.datetime(2026, 11, 5, 17, 29, 54).astimezone().isoformat()
release.playable.guard.security_events(start, Path(status['exe']), out / 'security-after.json')
backup = out / 'status-before-receipt-correction.json'
assert not backup.exists()
shutil.copy2(out / 'status.json', backup)
from Workflow.media import collect_fixture
status.update(seedSha256=release.sha(fixture / 'audit-seed.json'), syntheticOpeningCredits=1010,
              duplicateScreenshotBytesRemoved=collect_fixture(fixture, out, True),
              passed=True, state='completed', visualReviewPending=True,
              receiptCorrection='Original client completed normally; Python expected-frame list omitted ledger/history. Revalidated all 15 images and actual ledger metrics without rerunning.')
status.pop('error')
release.write(out / 'status.json', status)
release.write(current.OUT / 'crewdrive720.json', status)
print('Adopted complete 15-image run after correcting the expected-frame list.')
