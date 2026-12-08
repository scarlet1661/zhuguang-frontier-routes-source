"""MAIN409 port section: frozen input -> isolated NullRHI import -> separate reopen receipt.

No default launch. Explicit 'import' uses existing ordinary-token/window/endpoint
guards and the shared CPU/memory admission. No cook, desktop, or save operations.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import material_adapter as a

LAB, HOST, HERE = a.LAB, a.HOST, Path(__file__).resolve().parent
OUT = LAB/'Automation/Evidence/Exterior409'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), 'utf-8')


SOURCE_FILES = [
 'Content/Wayfarer/Materials/Instances/MI_mat_0237.uasset',
 'Content/Wayfarer/Materials/Instances/MI_mat_0239.uasset',
 'Content/Wayfarer/Materials/Instances/MI_mat_0241.uasset',
 'Content/Wayfarer/Materials/M_Industrial.uasset',
 'Content/Wayfarer/Textures/tex_000.uasset',
 'Content/Wayfarer/Textures/tex_001.uasset',
 'Content/Wayfarer/Textures/tex_002.uasset',
]
def source_dependencies():
    return {n:sha(LAB/n) for n in SOURCE_FILES}

def copy_source_dependencies(expected):
    a.require(source_dependencies()==expected,'Source material dependency changed')
    for n,h in expected.items():
        src,dst=LAB/n,HOST/n
        a.require(not dst.exists() and dst.resolve().is_relative_to(HOST.resolve()),'Source dependency target unsafe/existing')
        dst.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(src,dst)
        a.require(sha(dst)==h,'Source material copy differs')

def verify_source_dependencies(expected):
    a.require(source_dependencies()==expected,'Production source materials changed')
    a.require(all(sha(HOST/n)==h for n,h in expected.items()),'Isolated SRC dependency changed')

def preflight(digest):
    spec = read(a.source_file('data/candidate.json'))
    a.validate_spec(spec, digest)
    # Check every frozen entry once, not just the assets consumed by the adapter.
    for line in a.source_file('SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        if line.strip():
            name = line[64:].strip().removeprefix('*')
            a.require(sha(a.source_file(name)) == line[:64].lower(), 'Frozen file changed: '+name)
    return dict(task='MAIN409', candidateManifestSha256=digest, parts=sorted(spec['parts']),
                textureChannels=sorted(spec['textures']), testOnly=True,
                nativeExecuted=False, installed=False, gpuVerified=False, sourceDependencies=source_dependencies(),
                tools={n:sha(HERE/n) for n in ['native.py','assets.py','material_adapter.py','../Exterior408/material_adapter.py','../Exterior406/material_adapter.py']})


def host_config():
    a.require(HOST.resolve() == (LAB/'Automation/Work/Exterior408Assets').resolve(), 'Fixed host required')
    a.require(not HOST.is_symlink(), 'Linked host refused')
    write(HOST/'HostProject.uproject', dict(FileVersion=3, EngineAssociation='5.8',
        Plugins=[dict(Name=n, Enabled=v) for n,v in [('PythonScriptPlugin',True),
         ('EditorScriptingUtilities',True),('ProceduralMeshComponent',True),
         ('UdpMessaging',False),('TcpMessaging',False),('TraceUtilities',False)]]))
    cfg = HOST/'Config';cfg.mkdir(exist_ok=True)
    renderer = (LAB/'Config/DefaultEngine.ini').read_text('utf-8-sig').split(
        '[/Script/Engine.RendererSettings]',1)[1].split('\n[',1)[0]
    workers = max(1,(os.cpu_count() or 4)-2)
    (cfg/'DefaultEngine.ini').write_text('[/Script/Engine.RendererSettings]'+renderer+
        '\n[/Script/WindowsTargetPlatform.WindowsTargetSettings]\nDefaultGraphicsRHI=DefaultGraphicsRHI_DX12\n'
        '!D3D12TargetedShaderFormats=ClearArray\n+D3D12TargetedShaderFormats=PCD3D_SM6\n'
        f'[DevOptions.Shaders]\nNumUnusedShaderCompilingThreads={workers}\n'
        f'NumUnusedShaderCompilingThreadsDuringGame={workers}\nShaderCompilerCoreCountThreshold=9999\nWorkerProcessPriority=-1\n','utf-8')
    (cfg/'DefaultGame.ini').write_text('[/Script/UnrealEd.ProjectPackagingSettings]\n'
        'bUseZenStore=False\nbShareMaterialShaderCode=False\nbUseIoStore=False\nbUsePakFile=False\nIncludeCrashReporter=False\n','utf-8')


def run(action, digest):
    identity = preflight(digest)  # Before host writes, engine lookup or heavy-work reservation.
    if action == 'preflight':
        return identity
    spec = importlib.util.spec_from_file_location('exterior406_native_guard',LAB/'Tools/World279/native.py')
    g = importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    sys.path.insert(0,str(LAB/'Tools/Workflow'))
    import resource_budget
    g.idle(HOST)
    engine = Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor-Cmd.exe')
    a.require(engine.is_file(), 'Existing UE installation missing')
    target = OUT/'native'/digest
    marker = HOST/'exterior409-input.json'
    if action == 'import':
        a.require(not marker.exists() and not target.exists() and not (HOST/'Content').exists(),
                  'Existing or partial host retained; inspect before retrying')
        host_config();copy_source_dependencies(identity['sourceDependencies']);write(marker,identity);write(target/'input.json',identity)
        phases = ['create','reload']
    elif action == 'recover':
        # Explicit, reviewed inventory only. Retain the failed import and do not
        # create, overwrite or re-import any asset while repairing the checker.
        recovery = read(target/'recovery-plan.json')
        prior = read(target/'input.json')
        a.require(read(marker)==prior and recovery['candidateManifestSha256']==digest,
                  'Recovery input identity differs')
        a.require(sha(target/'input.json')==recovery['originalInputSha256'] and
                  sha(target/'create.log')==recovery['failedCreateLogSha256'], 'Failure evidence changed')
        a.require(prior['tools']['material_adapter.py']==identity['tools']['material_adapter.py'],
                  'Recovery cannot change asset creation or bindings')
        existing = {p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/Exterior408').rglob('*.uasset')}
        expected = {'Content/Exterior408/Meshes/batch_013_'+pid+'.uasset' for pid in identity['parts']}
        expected |= {'Content/Exterior408/Textures/T_BaseColor.uasset','Content/Exterior408/Textures/T_ORM.uasset',
                     'Content/Exterior408/Materials/M_K01_Surface.uasset','Content/Exterior408/Materials/MI_K01Ext.uasset'}
        a.require(set(existing)==expected and existing==recovery['importedFiles'], 'Partial assets changed or missing')
        a.require(not (target/'create.json').exists() and read(target/'create-safety.json')['exitCode']!=0,
                  'Recovery requires the retained failed import')
        a.require(not (target/'recovery-input.json').exists(), 'Existing recovery retained')
        write(target/'recovery-input.json',identity)
        phases = ['inspect','reload']
    else:
        a.require(read(marker) == identity and read(target/'input.json') == identity,
                  'Input or tools changed since native creation')
        a.require(read(target/'create.json')['passed'], 'Successful creation required')
        phases = ['reload']
    env = dict(os.environ, WF406_MANIFEST_SHA=digest, WF406_OUTPUT=str(target), WF406_PROFILE='main',
               PYTHONDONTWRITEBYTECODE='1', WAYFARER_COMMANDLET='1')
    for phase in phases:
        a.require(not (target/(phase+'.json')).exists(), 'Existing phase evidence retained')
        env['WF406_PHASE'] = phase
        args = [str(engine),str(HOST/'HostProject.uproject'),'-run=pythonscript',
                '-script='+str(HERE/'assets.py'),*g.FLAGS]
        with resource_budget.reserve('texture', timeout=60):
            code = g.hidden(args, HOST, env, phase, target)
        a.require(code == 0 and (target/(phase+'.json')).is_file(), 'Native '+phase+' failed')
        a.require(read(target/(phase+'.json'))['passed'], 'Native phase rejected')
    first = 'inspect' if action == 'recover' else 'create'
    a.require(read(target/(first+'.json'))['meshes'] == read(target/'reload.json')['meshes'],
              'Mesh evidence changed on native reopen')
    a.require(read(target/(first+'.json'))['textures'] == read(target/'reload.json')['textures'],
              'Texture settings changed on native reopen')
    preflight(digest)
    verify_source_dependencies(identity['sourceDependencies'])
    files = {p.relative_to(HOST).as_posix():sha(p)
             for p in (HOST/'Content/Exterior408').rglob('*.uasset')}
    a.require(bool(files), 'No native assets')
    if action == 'recover':
        a.require(files==recovery['importedFiles'], 'Read-only recovery modified assets')
    result = dict(candidateManifestSha256=digest, reopened=True, files=files,
                  nativeExecuted=True, gpuVerified=False, installed=False, testOnly=True,
                  nativeReceipt=str(target/'reload.json'), toolIdentity=identity['tools'],
                  validationOrigin=first, recoveredWithoutReimport=action=='recover')
    write(target/'native-assets.json',result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['preflight','import','reload'])
    parser.add_argument('--sha', required=True)
    opts = parser.parse_args()
    print(json.dumps(run(opts.action, opts.sha),ensure_ascii=False,indent=2))
