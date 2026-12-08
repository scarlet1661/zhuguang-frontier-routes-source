"""Mount the accepted finish on a sibling of the tested freight client."""
from pathlib import Path
import os
import shutil
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.builds import digest,load,write


def stage():
    evidence=LAB/'Automation/Evidence'
    out=evidence/'K01HullFinish'
    mount=Path(load(out/'selected-assets.json')['directory'])
    base=load(evidence/'SessionEntry1007/isolated.json')
    live=load(evidence/'SharedFreightLane/isolated.json')
    root=Path(live['root'])
    dest=LAB/'Builds'/('Wayfarer-K01Finish-'+mount.name)/'Windows'
    exe=Path(live['exe']).relative_to(root)
    assert digest(root/exe)==live['sha256']
    packages=load(mount/'bundle/files.json')
    before=load(Path(load(out/'selected-assets.json')['base'])/'mounted/files.json')
    assert all(base['hashes']['WayfarerCandidate/Content/Paks/'+n]==h for n,h in before.items())
    for filename in base['hashes']:
        rel=Path(filename)
        if rel.suffix=='.pdb':
            continue
        assert not rel.is_absolute() and not {'..','userdata','saved','playerdata','automation'}.intersection(x.lower() for x in rel.parts)
        source=root/rel
        target=dest/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        if rel==exe:
            # The freight builder updates its executable in place.
            if not target.exists():
                shutil.copyfile(source,target)
            assert digest(target)==live['sha256']
        elif not target.exists():
            os.link(source,target)
        else:
            assert os.path.samefile(source,target)
    for filename,h in packages.items():
        assert filename not in before and Path(filename).name==filename
        source=mount/'bundle'/filename
        target=dest/'WayfarerCandidate/Content/Paks'/filename
        if not target.exists():
            os.link(source,target)
        assert digest(target)==h
    # Copy only packaged network entry points; player profiles and SQLite
    # databases belong to the original installation.
    import zipfile
    with zipfile.ZipFile(evidence/'SharedFreightLane/LAN/Wayfarer-Freight-LAN.zip') as z:
        for name in z.namelist():
            if name.endswith('.cmd') or (name.startswith('server/') and name.endswith('.py')):
                target=dest/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(z.read(name))
    write(out/'playable.json',dict(launcher=str(dest/'Local-Two-Pilots.cmd'),
          executable=live['sha256'],mounted=packages,installedOnDesktop=False))


if __name__=='__main__':
    stage()
