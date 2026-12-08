"""Review Claude's C2 upper casing with the previously photographed C2 saddle."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import review as mount

LAB = mount.LAB
FAMILY = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1'
PACKAGE = FAMILY / 'candidate-casing-p1'
HANDOFF = FAMILY / 'handoff-main739-casing-c2.json'
OUT = LAB / 'Automation/Evidence/PumpCasing739'
MESH = mount.ROOT + '/Meshes/part_01700'
MANIFEST_SHA = 'ae7925d9465d3a97de34233de61cb4ecf567d4060c69f3041598565460a0da5c'


def lod_files():
    binding = json.loads((PACKAGE / 'binding.json').read_bytes())
    return [(PACKAGE / row['file'], row['triangles']) for row in binding['parts']['part_01700']['lods']]


def admit(game):
    OUT.mkdir(exist_ok=True)
    manifest = PACKAGE / 'SHA256SUMS.txt'
    delivery = game.read(HANDOFF)['deliver']
    assert game.digest(manifest) == delivery['sha256sums'] == MANIFEST_SHA
    verified = {}
    for line in manifest.read_text('utf-8-sig').splitlines():
        sha, name = line.split('  ', 1)
        path = (PACKAGE / name).resolve()
        assert path.is_relative_to(PACKAGE.resolve()) and name not in verified
        assert game.digest(path) == sha, name
        verified[name] = sha
    assert set(verified) | {manifest.name} == {p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob('*') if p.is_file()}
    assert len(verified) + 1 == delivery['files']
    binding = game.read(PACKAGE / 'binding.json')
    p0 = FAMILY / 'candidate-p0/binding.json'
    assert game.digest(p0) == binding['baseline']['binding590sha256']
    saddle = binding['baseline']['codexBase']
    assert game.digest(mount.OUT / saddle['lod0']) == saddle['lod0sha256']
    original = game.read(p0)['parts']
    stock_counts = [row['triangles'] for row in original['part_01693']['lods']]
    saddle_counts = game.read(mount.OUT / 'reopen.json')['lodTriangles']
    budget = binding['groupBudget']
    stock_group = [sum(part['lods'][i]['triangles'] for part in original.values()
                       if part['group'] == 'main') for i in range(3)]
    upper = [n for _, n in lod_files()]
    upper_group = [stock_group[i] - original['part_01700']['lods'][i]['triangles'] + upper[i] for i in range(3)]
    assert stock_group == budget['installed'] and upper_group == budget['withC2Casing']
    combined = [c - old + new for c, old, new in zip(upper_group, stock_counts, saddle_counts)]
    rec = dict(commit='f6e6f77b', manifestSha256=MANIFEST_SHA, filesIncludingManifest=delivery['files'],
               coveredPayload=verified, authorFlags=game.read(HANDOFF)['flags'],
               upperLOD=upper, lowerOriginalLOD=stock_counts, lowerC2LOD=saddle_counts,
               groupWithOriginalLower=upper_group, groupWithC2Lower=combined, previousMAIN590Budget=budget['budget'])
    game.write(OUT / 'admission.json', rec)
    return rec


def combined_bundle(game, upper=OUT):
    folder = upper / 'combined'
    folder.mkdir(exist_ok=True)
    combined = {}
    for source in (mount.OUT / 'bundle', upper / 'bundle'):
        for name, sha in game.read(source / 'files.json').items():
            assert Path(name).name == name and name not in combined and game.digest(source / name) == sha
            target = folder / name
            if not target.exists():
                os.link(source / name, target)
            assert game.digest(target) == sha
            combined[name] = sha
    game.write(folder / 'files.json', combined)
    return folder


if os.environ.get('WF739_CASING_PASS'):
    mount.native(os.environ['WF739_CASING_PASS'], out=OUT, mesh_path=MESH, lod_files=lod_files())
elif __name__ == '__main__':
    sys.path[:0] = [str(LAB / 'Tools/RockStation613'), str(LAB / 'Tools')]
    from candidate_review import game, observe_stop_request
    observe_stop_request()
    command = sys.argv[1]
    if command == 'admit':
        rec = admit(game)
        print(rec['filesIncludingManifest'], rec['groupWithC2Lower'], rec['previousMAIN590Budget'])
    elif command == 'prepare':
        assert game.read(OUT / 'admission.json')['manifestSha256'] == MANIFEST_SHA
        mount.prepare(game, out=OUT, mesh_path=MESH, editor_script=Path(__file__),
                      phase_key='WF739_CASING_PASS', container_name='zzzPumpCasing739_27_P')
    elif command in ('720', '1080'):
        mount.photo(game, int(command), out=OUT, bundle_dir=combined_bundle(game))
    else:
        sys.exit('Use admit, prepare, 720 or 1080')
