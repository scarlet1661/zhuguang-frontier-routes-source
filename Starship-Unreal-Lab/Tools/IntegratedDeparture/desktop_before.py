"""Revalidate the public shortcut and original program, then photograph a disposable Haven voyage."""
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/K01HelmIntegration'))
import r8_capture as camera
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from versions import shortcuts


def before():
    prior=camera.load(camera.PREVIOUS/'installed.json')
    manifest=camera.load(camera.PREVIOUS/'static.json')
    program=Path(prior['target'])
    exe=program/camera.EXE
    if Path(shortcuts().get('target',''))!=exe or prior['hashes']!=manifest['hashes']:
        raise ValueError('The public shortcut or original release manifest changed')
    for k,v in prior['hashes'].items():
        if camera.digest(program/k)!=v:
            raise ValueError('Installed baseline was modified: '+k)
    source=dict(manifest,root=str(program),exe=str(exe))
    reference=camera.load(camera.PREVIOUS.parent/'desktop-installation.json')
    for link in reference['links']:
        if camera.digest(Path(link['path']))!=link['sha256']:
            raise ValueError('A public launch shortcut changed')
    report=camera.RELEASE/'desktop-before-haven'
    pilot=camera.helm.angles(['pilot-workspace-clean'])[0]
    camera.frames=lambda names:[dict(pilot,name=n,depart=n=='flight-instruments') for n in names]
    observed=camera.photograph(source,camera.R7,'haven',720,['docked-instruments','flight-instruments'],report)
    states=camera.load(report/'haven/720/phase-108.json')['presentationMetrics']['samples']
    a,b=states
    if a['dock']!='haven' or a['cruise'] or b['dock'] or not b['cruise'] or not a['seated'] or not b['seated']:
        raise ValueError('Original ordinary client did not leave the berth')
    camera.write(report/'receipt.json',dict(passed=True,source=str(exe),beforeRelease=1008,
      sourceSHA256=camera.digest(exe),resolvedShortcut=reference['links'],managedFiles=len(prior['hashes']),
      originalCaptureReusableAt=reference['ordinaryClientSmoke'],actualHavenVoyage=observed,
      programmeManifestSHA256=camera.digest(camera.PREVIOUS/'installed.json'),sourceProfileAccessed=False))
    print('Actual shortcut, prior build and original Haven voyage verified:',len(prior['hashes']),flush=True)


if __name__=='__main__':
    before()
