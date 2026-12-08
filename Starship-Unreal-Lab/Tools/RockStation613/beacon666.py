"""Admit the two private close beacons and import in the headless asset host."""
import os
import re
import shutil
from pathlib import Path

from crew_module_review import game, import_and_reopen, observe_stop_request

out = game.lab/'Automation/Evidence/Beacon666'
family = game.lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-11-belt-mine-worksite-v1'
asset = '/Game/Inspection666/SM_W11_GantryBeaconNear_C0'
original = '/Game/World428/Reuse/SM_W02_Relay_MastBeacons_C0'
ids = {'belt_mine/reuse04','belt_mine/reuse05'}


def prepare():
    folder = family/'candidate-gantry-beacon-near-p0'
    delivery = game.read(family/'handoff-main666-gantry-beacon-near.json')['deliver']
    manifest = folder/'SHA256SUMS.txt'
    assert game.digest(manifest) == delivery['sha256sums'] == '4c3538650202cecace32656537cac010d24cf430b459e644032e5866b0b5194c'
    names = {manifest}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha, name = line.split(maxsplit=1)
        path = (folder/name).resolve()
        assert path.is_relative_to(folder) and path not in names and game.digest(path)==sha
        names.add(path)
    assert names == {p for p in folder.rglob('*') if p.is_file()} and len(names)==delivery['files']
    binding = game.read(folder/'data/binding.json')
    rows = [r for r in game.read(game.lab/'Content/World428/Data/assembly.json')['pieces'] if r['id'] in ids]
    assert {r['id'] for r in rows}==ids==set(binding['rows'])
    for row in rows:
        assert row['asset']==original and row['forcedLod']==3 and row['scale']==1
        assert row['locationUeCm']==binding['rows'][row['id']]['locationUeCm']
    fbx = folder/delivery['fbx']['fbx']
    assert game.digest(fbx)==delivery['fbx']['sha256']
    out.mkdir(exist_ok=True)
    game.write(out/'admission.json',dict(manifestSHA=game.digest(manifest),files=len(names),fbx=str(fbx),
        fbxSHA=game.digest(fbx),asset=asset,original=original,slots=[s['name'] for s in binding['slots']],
        counts=[s['triangles'] for s in binding['slots']],rows=sorted(ids)))
    game.guard.idle(game.host)
    # Mirror only the released packages referenced by this mesh, into the isolated import host.
    packaging = Path(os.environ['LOCALAPPDATA'])/'Temp/WayfarerPackaging/20261031-182805-0c5b8b53/Content'
    pending = [original]
    visited = set()
    while pending:
        package = pending.pop()
        if package in visited:
            continue
        visited.add(package)
        rel = Path(package.removeprefix('/Game/')+'.uasset')
        src = game.lab/'Content'/rel
        if not src.is_file():
            src = packaging/rel
        dst = game.host/'Content'/rel
        if not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dst)
        assert game.digest(src)==game.digest(dst)
        pending.extend(n.decode('ascii') for n in set(re.findall(rb'/Game/World269Ready/[A-Za-z0-9_/]+',src.read_bytes())))
    import_and_reopen(out)


if __name__=='__main__':
    observe_stop_request()
    prepare()
