"""Replay both frozen local HTML suites with software rendering and compare every displayed card."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import ART, verify

ARTIST = ART / 'ART-UI-11-emergency-return-v1'
PACKAGES = {
    'staging-p0': 'fe64b57fc5d5db75e18f40fd238f7d36dd436ec3daa70b384b5b87d22a29381a',
    'staging-p0r1': 'c831c71fc85180f04a90bbab5ae16e99bc43f3e376d0d73cad3123d937d03dd7',
}

def main():
    args = argparse.ArgumentParser()
    for name in ('node', 'playwright', 'edge', 'report'):
        args.add_argument(name, type=Path)
    cli = args.parse_args()
    results = {}
    for name, digest in PACKAGES.items():
        package = ARTIST / name
        files = verify(package, digest)
        with tempfile.TemporaryDirectory(prefix='wayfarer-ui11-') as folder:
            root = Path(folder)
            source, = package.glob('source*/er_shots.js')
            js = source.read_text('utf-8')
            marker = 'executablePath: EDGE, headless: true'
            assert js.count(marker) == 1
            run = root / 'runner.cjs'
            run.write_text(js.replace(marker,marker + ", args: ['--disable-gpu','--disable-background-networking']"), 'utf-8')
            subprocess.run([cli.node, run, cli.playwright, cli.edge, package/'emergency-sample.html',
                            root, package/'data/sample-states.json'], check=True,
                           creationflags=subprocess.CREATE_NO_WINDOW, timeout=150)
            observed = json.loads((root/'er-shots.json').read_text('utf-8'))
            assert observed['passed'] and not observed['pageErrors']
            for shot in observed['shots'].values():
                with Image.open(root/shot['file']) as actual, Image.open(package/shot['img']) as original:
                    assert actual.size == original.size and not ImageChops.difference(
                        actual.convert('RGB'), original.convert('RGB')).getbbox(), shot
            results[name] = dict(totalFiles=len(files)+1, manifest=digest, browserChecks=observed['checks'],
                                 matchingFrameInstances=len(observed['shots']))
    reuse = json.loads((package/'reuse.json').read_text('utf-8'))['byteEqualToP0']
    assert len(reuse)==10
    for rel, digest in reuse.items():
        assert hashlib.sha256((ARTIST/'staging-p0'/rel).read_bytes()).hexdigest()==digest
    results['staging-p0r1']['reusedImagesVerified'] = len(reuse)
    cli.report.write_text(json.dumps(results, indent=2)+'\n','utf-8')

if __name__=='__main__':
    main()
