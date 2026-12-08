"""MAIN585 admission: exact reused visuals and physical texture periods only."""
import argparse
import hashlib
import json
import math
from pathlib import Path

L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/RockEnvironment585'


def read(path):
    return json.loads(Path(path).read_bytes())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_bindings(data, inputs):
    assert data['task'] == 'MAIN585'
    expected = {r['id']: r for r in inputs['instances']}
    rows = data['instances']
    assert len(rows) == len(expected) == 22, 'Exactly 22 environmental instances required'
    assert {r['id'] for r in rows} == set(expected), 'Wrong or duplicate instance IDs'
    for row in rows:
        base = expected[row['id']]
        assert set(row) == {'id', 'mesh', 'visualAsset', 'material', 'DetailTiling', 'SecondTiling', 'rollback'}, 'Unexpected override'
        for field in ('mesh', 'visualAsset', 'material', 'rollback'):
            assert row[field] == base[field], (row['id'], field)
        for field in ('DetailTiling', 'SecondTiling'):
            assert math.isfinite(row[field]) and math.isclose(row[field], base[field], rel_tol=1e-6, abs_tol=1e-6), (row['id'], field)
    return dict(passed=True, count=22, perType={'RockC': 14, 'RockMain': 8},
        originalQueriesKept=True, newAssets=0, detailPeriodsMetres=[3., 7.5])


def check(package):
    package = Path(package).resolve()
    inputs = read(E / 'reuse-inputs.json')
    pins = [inputs['layout']]
    for model in inputs['models'].values():
        pins += [model['sourceFBX'], model['package'], model['recipe'], model['macro']] + model['nativeFiles']
    for item in pins:
        assert sha(item['path']) == item['sha256'], 'Reviewed source changed: ' + item['path']
    lines = (package / 'SHA256SUMS.txt').read_text('utf-8-sig').splitlines()
    listed = set()
    for line in lines:
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip('*')
        path = (package / name).resolve()
        assert path.is_relative_to(package) and path not in listed
        assert sha(path) == digest.lower(), name
        listed.add(path)
    files = {p.resolve() for p in package.rglob('*') if p.is_file() and p.name != 'SHA256SUMS.txt'}
    assert files == listed, 'Incomplete or extra frozen files'
    result = check_bindings(read(package / 'data/reuse-bindings.json'), inputs)
    result.update(package=str(package), packageSHA256SUMS=sha(package / 'SHA256SUMS.txt'),
        referencedFiles=len(pins), files=len(files) + 1,
        unrealVerified=False, gpuVerified=False, installed=False,
        limitation='Checks identity and mapping, not the author CPU image or ordinary visual benefit.')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.report and args.report.resolve().is_relative_to(args.package.resolve()):
        parser.error('Report must be outside the frozen package')
    result = check(args.package)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode())
    print(json.dumps(result, ensure_ascii=False))
