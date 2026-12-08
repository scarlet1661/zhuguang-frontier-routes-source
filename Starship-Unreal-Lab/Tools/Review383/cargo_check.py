"""Verify the frozen cargo proposal; run its writing checker only in a disposable copy."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
sys.path.insert(0, str(LAB / 'Tools/Workflow'))
from handoff import verify, record
from builds import digest, write, load

PACKAGE = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-OPT-01-cargo-surfaces-v1/candidate-p0'
SHA = 'd5790f6ccf79a9ac9a157de62cf89f38c9bc7805ee6da994ef7ed455f252efca'
OUT = LAB/'Automation/Evidence/Review383'
COPY = OUT/'cargo-checker-copy'

def main():
    before = verify(PACKAGE, SHA)
    assert len(before) == 34
    assert not COPY.exists(), 'Do not overwrite a previous checker run'
    shutil.copytree(PACKAGE, COPY)
    result = subprocess.run([sys.executable, '-B', '-X', 'utf8', str(COPY/'source/cg_check.py'),
                             str(ROOT), str(COPY)], capture_output=True, text=True,
                            encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW)
    (OUT/'cargo-checker.log').write_text(result.stdout+'\n'+result.stderr, encoding='utf-8')
    report = load(COPY/'data/checks.json')
    assert result.returncode == 0 and report['pass'], 'Checker JSON, not exit code alone, is authoritative'
    assert all(report[k]['pass'] for k in ('A_identities','B_whitelist','C_noNewResources',
                                          'D_inputsUnchanged','E_strapIdentity','F_untouched'))
    write(OUT/'cargo-cpu.json', report)
    params = load(PACKAGE/'source/cg_params.json')['candidates']
    assert set(params) == {'STRAP'}
    s = params['STRAP']
    assert s['parts'] == [f'cpart_{n:05d}' for n in range(470,476)]
    assert s['slot'] == 'cmat_0004'
    assert {k:s[k] for k in ('Tint','Broad')} == {'Tint':[.6,.42,.14], 'Broad':.12}
    materials = load(LAB/'SourceData/RuntimeCargo/import-manifest.json')['materials']
    old = next(x for x in materials if x['id'] == 'cmat_0004')
    for new, key in [('Metallic','metallic'),('Roughness','roughness'),('Family','family'),
                     ('Stain','stain'),('Variation','roughVariation')]:
        assert abs(s[new]-old[key]) < 1e-6, (new,s[new],old[key])
    assert s['Patterned'] == 0
    manifest = load(PACKAGE/'manifest.json')
    assert not any(manifest[k] for k in ('installed','unrealVerified','gpuVerified'))
    contract = ROOT/manifest['contract']['path']
    assert digest(contract) == manifest['contract']['sha256']
    # The supplied UV-table guard compared two constants; independently check the actual source.
    uv = ROOT/'Starship-Interior/artifacts/gameplay-art/ART-GP-002-cargo-labels/staging/data/uv-table.json'
    assert digest(uv) == '4b306a5af8e635140d8030a0f5d80bc92925c17e6242e2ae94c4808c9ad0ed60'
    assert verify(PACKAGE,SHA) == before
    registry = record(PACKAGE,SHA)
    write(OUT/'cargo-check.json',dict(passed=True, packageSha256sums=SHA, files=35,
        frozenUnchanged=True, scope='CPU and source identities only; no Unreal/GPU/install',
        report=str(OUT/'cargo-cpu.json'),registry=str(registry),
        authorCheckerWrites='data/checks.json; executed in disposable copy only',
        independentChecks=['all package files','contract SHA','exact six-part whitelist',
                           'only Tint/Broad change','actual UV-table SHA','three flags false']))
    print('Cargo CPU accepted; frozen package unchanged; no renderer launched.')

if __name__ == '__main__': main()
