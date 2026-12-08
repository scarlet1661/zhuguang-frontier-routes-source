"""Recover only the completed fixed MAIN245 run's screenshot postprocessing.

Never launches a client, rewrites the failed runner status, or installs assets.
"""
from pathlib import Path
import hashlib, json, shutil
from PIL import Image, ImageDraw

L = Path(__file__).resolve().parents[1]
E = L / 'Automation/Evidence'
RUN = E / 'ShippingAcceptance/20261030-170928-d31a6018'
O = E / 'RobotShipping247-20261030'

def read(p):
    b = p.read_bytes()
    return json.loads(b.decode('utf-16' if b.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'))

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    state = read(RUN / 'status.json')
    result = read(RUN / 'phase-30.json')
    package = read(E / 'RobotShipping245-20261030/runtime-package-verification.json')
    auth = read(E / 'RobotShipping245-20261030/gpu-authorization-last.json')
    assert state['state'] == 'failed' and state['pid'] is None and state['error'] == ''
    assert auth['consumed'] and Path(auth['evidence']) == RUN
    assert Path(state['candidate']) == Path(package['candidate'])
    assert package['passed'] and package['testOnly'] and not package['desktopEligible']
    for rel, digest in package['fileHashes'].items(): assert sha(Path(package['candidate']) / rel) == digest
    exe = Path(package['candidate']) / 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    assert sha(exe) == auth['executableSha256'] == state['executableSha256']
    assert len(state['phases']) == 1
    observed = state['phases'][0]
    assert observed['phase'] == 30 and observed['passed'] and observed['exitCode'] == 0
    assert observed['observationSamples'] > 0
    for k in ('elevated', 'nativeWindows', 'networkEndpoints', 'consentProcesses'): assert not observed[k]
    for name in ('security-preflight.json', 'phase-30-security.json'):
        security = read(RUN / name)
        assert security['readable'] and security['uacEventCount'] == 0 and not security['firewallEvents']
        assert all(v['enabled'] and v['readable'] for v in security['channels'].values())
    assert result['passed'] and result['actualPackagedClient']
    assert not result['personalSaveAccessed'] and not result['nativeWindow'] and not result['osInput']
    assert all(c['pass'] for c in result['checks'])
    m = result['presentationMetrics']
    assert m['passed'] and m['actualPackagedClient'] and m['realPlayerViewport'] and m['gpuFullCycles']
    assert not m['personalSaveAccessed'] and not m['installed'] and not m['humanHandlingVerified']
    duty = m['cookedDuty243']
    assert duty['passed'] and len(duty['checks']) == 32 and all(c['passed'] for c in duty['checks'])
    assert len(m['images']) == 35 and m['autoLODs'] == 3
    assert {i['predictedLOD'] for i in m['images'] if i['state'] == 'automatic-lod'} == {0, 1, 2}
    fixture = Path(state['fixture'])
    assert fixture.is_relative_to(Path(package['candidate']) / 'WayfarerCandidate/Automation/Verification')
    assert Path(result['screenshot']) == fixture / 'robot-30-34.png'
    captured = O / 'captures'; captured.mkdir(exist_ok=True)
    hashes = {}
    for i, item in enumerate(m['images']):
        name = f'robot-30-{i:02d}.png'; assert item['file'] == name
        p = fixture / name; assert p.is_file() and p.stat().st_size > 1024
        with Image.open(p) as im: im.load(); assert im.size == (1920, 1080)
        dest = captured / name
        if dest.exists(): assert sha(dest) == sha(p)
        else: shutil.copy2(p, dest)
        hashes[name] = sha(dest)
    for title, indices in (('fold', range(24)), ('lod-cabin', range(24, 35))):
        cell_w, cell_h = 480, 292
        sheet = Image.new('RGB', (cell_w * 4, cell_h * ((len(indices) + 3) // 4)), '#15191c')
        d = ImageDraw.Draw(sheet)
        for slot, i in enumerate(indices):
            item = m['images'][i]; x, y = slot % 4 * cell_w, slot // 4 * cell_h
            with Image.open(captured / item['file']) as im:
                sheet.paste(im.convert('RGB').resize((480, 270)), (x, y + 22))
            d.text((x + 5, y + 4), f'{i:02d} {item["state"]} LOD{item["predictedLOD"]} frame {item["frame"]}', fill='white')
        sheet.save(O / f'review-{title}.png')
    report = dict(task='MAIN247', stage='fixed-run-postprocessing-only', passed=True,
        originalRun=str(RUN), originalStatusSha256=sha(RUN/'status.json'),
        originalFailure='Collector expected phase-30.png; actual fixed robot audit emits robot-30-34.png.',
        runtimeChecks=len(result['checks']), cookedDutyChecks=len(duty['checks']),
        observationSamples=observed['observationSamples'], imageCount=35, autoLODs=3,
        images=hashes, runtimeReceiptSha256=sha(RUN/'phase-30.json'),
        clientRerun=False, originalEvidenceChanged=False, gpuRuntimeExecuted=True,
        visualReview='pending human/model inspection of captured original pixels',
        installed=False, desktopChanged=False, personalSaveAccessed=False)
    (O/'postprocess.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps({k:v for k,v in report.items() if k != 'images'},ensure_ascii=False))

if __name__ == '__main__': main()
