"""Explicitly cook/containerize reopened private assets; never touch production assets."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import material_adapter as adapter
import native

LAB, HOST, OUT = native.LAB, native.HOST, native.OUT


def load_guard():
    spec = importlib.util.spec_from_file_location('exterior406_bundle_guard', LAB/'Tools/World279/native.py')
    guard = importlib.util.module_from_spec(spec); spec.loader.exec_module(guard)
    return guard


def comparison_folder(digest, with_joints=False):
    if not with_joints:return OUT/'compare-prepared'/digest
    import hashlib,joints
    return OUT/'compare-combined'/hashlib.sha256((digest+'\n'+joints.SHA).encode()).hexdigest()


def bundle_dir(digest, with_joints=False):
    if not with_joints:return OUT/'native'/digest/'bundle'
    return comparison_folder(digest,True)/'bundle'


def identity(digest, with_joints=False):
    native.preflight(digest)
    receipt = native.read(OUT/'native'/digest/'native-assets.json')
    adapter.require(receipt.get('reopened') is True and receipt.get('candidateManifestSha256') == digest,
                    'Same-package native reopen required')
    for relative, expected in receipt['files'].items():
        path = (HOST/relative).resolve()
        adapter.require(path.is_relative_to((HOST/'Content/Exterior417').resolve()) and native.sha(path) == expected,
                        'Reopened asset changed: '+relative)
    if with_joints:
        import joints
        joints.preflight(joints.SHA)
        path=OUT/'native-joints'/joints.SHA/'native-assets.json'
        r=native.read(path)
        adapter.require(r['reopened'] and r['mainManifestSha256']==digest and
                        r['candidateManifestSha256']==joints.SHA and r['reusedMainFiles']==receipt['files'],
                        'Same-main joint reopen required')
        expected={f'Content/Exterior417/Meshes/batch_013_{pid}.uasset' for pid in joints.IDS}
        adapter.require(set(r['files'])==expected,'Unexpected joint native inventory')
        for p,h in r['files'].items():adapter.require(native.sha(HOST/p)==h,'Joint asset changed')
        receipt=dict(receipt,files={**receipt['files'],**r['files']},jointManifestSha256=joints.SHA,
                     jointReceiptSha256=native.sha(path))
    return receipt


def run(digest, with_joints=False):
    receipt = identity(digest,with_joints)
    target = bundle_dir(digest,with_joints)
    adapter.require(not target.exists(), 'Prior bundle retained; inspect before retry')
    guard = load_guard(); guard.idle(HOST)
    sys.path.insert(0, str(LAB/'Tools/Workflow'))
    import resource_budget
    target.mkdir(parents=True)
    engine = Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64')
    args = [str(engine/'UnrealEditor-Cmd.exe'), str(HOST/'HostProject.uproject'), '-run=Cook',
            '-TargetPlatform=Windows', '-CookDir='+str(HOST/'Content/Exterior417'),
            '-NoZenStore', '-unversioned', '-nop4', *guard.FLAGS]
    # Keep the completed eight-part cook evidence intact.
    if with_joints:args.append('-OutputDir='+str(target/'Cooked/[Platform]'))
    with resource_budget.reserve('cook', timeout=60):
        code = guard.hidden(args, HOST, dict(os.environ, WAYFARER_COMMANDLET='1'), 'cook', target)
    adapter.require(code == 0, 'Isolated cook failed')
    cooked = target/'Cooked/Windows' if with_joints else HOST/'Saved/Cooked/Windows'
    content = cooked/'HostProject/Content/Exterior417'
    assets = {str(p):native.sha(p) for p in sorted(content.rglob('*')) if p.is_file()}
    adapter.require(bool(assets), 'No cooked assets')
    expected = {str(Path(p).relative_to('Content')).replace('\\','/') for p in receipt['files']}
    actual = {p.relative_to(content.parent).as_posix() for p in content.rglob('*.uasset')}
    adapter.require(actual == expected, 'Cooked mesh/material/texture inventory differs')
    flags = ['-unattended','-NoCrashDialog','-notraceserver','-notracethreading','-traceautostart=0']
    io_response, pak_response = target/'iostore-response.txt', target/'pak-response.txt'
    lines_io, lines_pak = [], []
    for src, expected_sha in assets.items():
        p = Path(src); adapter.require(native.sha(p) == expected_sha, 'Cooked asset changed')
        rel = p.relative_to(content).as_posix()
        lines_io.append(f'"{p}" "../../../HostProject/Content/Exterior417/{rel}"')
        lines_pak.append(f'"{p}" "../../../WayfarerCandidate/Content/Exterior417/{rel}"')
    io_response.write_text('\n'.join(lines_io)+'\n', 'utf-8')
    pak_response.write_text('\n'.join(lines_pak)+'\n', 'utf-8')
    commands = target/'commands.txt'
    commands.write_text(f'-Output="{target / "Exterior417.utoc"}" -ContainerName=Exterior417 -ResponseFile="{io_response}"\n','utf-8')
    metadata = cooked/'HostProject/Metadata'
    tool = str(engine/'UnrealPak.exe')
    args = [tool, str(HOST/'HostProject.uproject'), '-CreateGlobalContainer='+str(target/'global.utoc'),
            '-CookedDirectory='+str(cooked), '-Commands='+str(commands),
            '-ScriptObjects='+str(metadata/'scriptobjects.bin'),
            '-PackageStoreManifest='+str(metadata/'packagestore.manifest'), *flags]
    with resource_budget.reserve('cook', timeout=60):
        adapter.require(guard.hidden(args,HOST,os.environ.copy(),'iostore',target) == 0, 'IoStore failed')
        pak = target/'Exterior417_P.pak'
        adapter.require(guard.hidden([tool,str(pak),'-Create='+str(pak_response),*flags],HOST,
                                    os.environ.copy(),'pak',target) == 0, 'Pak failed')
    identity(digest,with_joints)
    files = {str(target/name):native.sha(target/name) for name in
             ('Exterior417.utoc','Exterior417.ucas','Exterior417_P.pak')}
    result = dict(testOnly=True, installed=False, candidateManifestSha256=digest, assets=assets, files=files,
                  nativeReceiptSha256=native.sha(OUT/'native'/digest/'native-assets.json'))
    if with_joints:result.update(jointManifestSha256=receipt['jointManifestSha256'],jointReceiptSha256=receipt['jointReceiptSha256'])
    native.write(target/'manifest.json', result)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sha',required=True)
    parser.add_argument('--with-joints',action='store_true');opts=parser.parse_args()
    print(json.dumps(run(opts.sha,opts.with_joints),indent=2))
