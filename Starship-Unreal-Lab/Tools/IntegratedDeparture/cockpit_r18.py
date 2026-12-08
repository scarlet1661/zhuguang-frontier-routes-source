"""Stage the editable R18 cockpit and publish it after actual cockpit and peer reviews."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from stage import LAB, staged_link
from stage_r13 import make_plan
from cockpit_views import camera
from desktop_cockpit_repair import review_file, synchronize_editor
from Workflow import cockpit1011 as release
from Workflow.builds import digest, load, write


def stage():
    previous = load(LAB/release.BASE/'static.json')
    source = Path(previous['root'])
    dest = LAB/release.STAGE
    camera.helm.NATIVE = LAB/release.NATIVE
    layout = make_plan(camera.helm)
    layout['retire'].extend(release.roof_retirements(LAB, load(LAB/release.MODEL)))
    camera.helm.write(LAB/release.NATIVE/'shipping-flightdeck.json', layout)
    replacements = release.replacements(LAB)
    hashes = {}
    for key, old in previous['hashes'].items():
        p, sha = replacements.get(key, (source/key, old))
        staged_link(p, dest/key, sha)
        hashes[key] = sha
    spec = dict(previous, version=1011, root=str(dest), exe=str(dest/release.EXE),
                launcher=str(dest/'逐光.exe'), hashes=hashes)
    release.verify_program(LAB, spec, {'normalExecutableSHA':release.HASH})
    write(LAB/release.NORMAL/'static.json', spec)
    print('R18 scoped ordinary program ready at', dest)


def desktop_photo(installed, revision='r18', policy=release):
    root = Path(installed['target'])
    camera.helm.NATIVE = LAB/policy.NATIVE
    camera.helm.CLIENT = root
    camera.helm.REPORT = LAB/release.OUT/('desktop-smoke-'+revision)
    out = camera.helm.REPORT
    shot = 'pilot-workspace-clean'
    path = out/'receipt.json'
    if not path.exists():
        camera.helm.observe(root/release.EXE, 1080, camera.frames([shot]), 'haven')
        folder = out/'haven/1080'
        view = load(folder/'phase-108.json'); mount = load(folder/'installation.json')
        photo = folder/(shot+'.png')
        if (not view['actualPackagedClient'] or not view['passed'] or not view['checks']
                or not all(c['pass'] for c in view['checks']) or view['presentationMetrics']['missing']
                or any(view[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
                or mount['client'] != release.HASH or mount['package'] != 'native-'+revision
                or mount['geometry'] != load(LAB/policy.NATIVE/'cooked.json')['glbSHA256']
                or mount['views'] != {photo.name:digest(photo)}):
            raise ValueError('Ordinary public cockpit photograph failed')
        write(path,dict(passed=True, image=str(photo), imageSHA256=digest(photo), desktop=str(root),
                        geometry=mount['geometry'], isolatedProfile=True, personalSaveAccessed=False,
                        exe=release.HASH, raw=str(folder/'phase-108.json'), rawSHA256=digest(folder/'phase-108.json')))
    r = load(path)
    if (not r['passed'] or digest(Path(r['image'])) != r['imageSHA256'] or digest(Path(r['raw'])) != r['rawSHA256']
            or r['geometry'] != load(LAB/policy.NATIVE/'cooked.json')['glbSHA256'] or r['exe'] != digest(root/release.EXE)):
        raise ValueError('Public desktop cockpit proof differs')
    return path


def install(judgement, proof, revision='r18', policy=release):
    out, prior = LAB/policy.NORMAL, LAB/policy.BASE
    original = load(prior/'installed.json')
    desktop_id = LAB/release.OUT/'desktop-installation.json'
    desktop = load(desktop_id)
    version=load(out/'static.json')['version']
    previous_version=original['version']
    prior_revision=prior.name.removeprefix('normal-')
    if (desktop['version'] not in (previous_version, version) or any(digest(Path(x['path'])) != x['sha256'] for x in desktop['links'])
            or original['personalSaveAccessed'] or not original['installed']):
        raise ValueError('Existing desktop shortcuts or published program identity changed')
    reviewed = review_file(proof.resolve(strict=True), revision)
    if not reviewed['maxReviewed']:
        raise ValueError('Personal Max has not yet reviewed the current R18 photographs')
    synchronize_editor(revision=revision, previous=prior_revision)
    policy.finish(LAB, judgement, reviewed)
    if not (out/'installed.json').exists():
        subprocess.run([sys.executable, LAB/'Tools/Workflow/planned_release.py', 'install', '--version', str(version),
                        '--evidence', out, '--previous-receipt', prior/'installed.json'], cwd=LAB, check=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    record = load(out/'installed.json')
    if (not record['installed'] or record['personalSaveAccessed'] or record['target'] != original['target']
            or record['hashes'] != load(out/'static.json')['hashes']):
        raise ValueError('Public program differs from approved R18')
    previous = load(LAB/release.OUT/('normal-r17' if previous_version==1011 else 'normal-r12')/'installed.json')
    for folder, hashes in [(record['target'], record['hashes']), (record['rollback'], original['hashes']),
                           (original['rollback'], previous['hashes'])]:
        if any(digest(Path(folder)/key) != h for key,h in hashes.items()):
            raise ValueError('Incomplete public or rollback program '+folder)
    actual = desktop_photo(record,revision,policy)
    editor = synchronize_editor(install=True, revision=revision, previous=prior_revision)
    write(out/'editor-installation.json', dict(passed=True, **editor))
    archived=prior/f'desktop-installation-at-{previous_version}.json'
    if desktop['version']==previous_version and not archived.exists():
        shutil.copyfile(desktop_id, archived)
    desktop.update(task=f'MAIN{version}',version=version,previousVersion=previous_version,rollback=record['rollback'],
                   previousRollback=original['rollback'],programReceipt=str(out/'installed.json'),
                   visualReview=str(out/'visual-review.json'),ordinaryClientSmoke=str(actual),
                   freshDesktopCapture=True,reusedShippingEvidence=True)
    write(desktop_id, desktop)
    subprocess.run([sys.executable, LAB/'Tools/Workflow/versions.py','--check'], cwd=LAB, check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('stage','freeze','check-editor','install'))
    p.add_argument('--judgement')
    p.add_argument('--max-review', type=Path)
    args=p.parse_args()
    if args.action=='stage':
        stage()
    elif args.action=='freeze':
        release.freeze(LAB)
    elif args.action=='check-editor':
        print(synchronize_editor(revision='r18',previous='r17'))
    elif args.judgement and args.max_review:
        install(args.judgement,args.max_review)
    else:
        p.error('install requires the completed visual judgement and Max review')
