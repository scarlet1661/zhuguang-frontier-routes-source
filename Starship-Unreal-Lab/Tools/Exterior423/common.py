"""Fixed combined T2/right-hull acceptance identities; no author mutation."""
import hashlib
import importlib.util
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / 'Automation/Evidence/Exterior423'
HOST = LAB / 'Automation/Work/Exterior423Assets'
OLD_HOST = LAB / 'Automation/Work/Exterior417Assets'
OLD_SHA = 'b83302432d861b4c3b978693ab3bdb0cbab652af3373d1aea17e0a7b200a28b9'
SHA = '449f5cae3d76b77e69c36e5e4a3b9bfa2471840696a733824fd27e8e6497fa10'
FBX_SHA = 'b415e745fb51edbdce792eb3f011eb76edc9dd3de0b27d2151903686c922b4ab'
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-top-aft-r2'
FBX = PACKAGE / 'fbx/part_02484.fbx'
MESH = '/Game/Exterior423/Meshes/batch_013_part_02484'
OLD_NATIVE = LAB / 'Automation/Evidence/Exterior417/native' / OLD_SHA / 'native-assets.json'
CPU = LAB / 'Automation/Evidence/Exterior423/cpu.json'
SLOTS = ['mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull','mat_k01topaft_r2']
MATERIALS = ['/Game/Wayfarer/Materials/Instances/MI_' + n for n in SLOTS[:3]] + [
    '/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior417/Materials/MI_K01StarboardHullFore', '/Game/Exterior423/Materials/MI_K01TopAftR2']


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok, reason):
    if not ok: raise RuntimeError(reason)
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', 'utf-8')
def guard():
    spec=importlib.util.spec_from_file_location('guard420', LAB/'Tools/World279/native.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def preflight():
    cpu=read(CPU)
    require(cpu['cpuDeltaPassed'] and cpu['manifestSha256']==SHA and cpu['candidateSha256']==FBX_SHA, 'Accepted T2 CPU receipt required')
    require(sha(PACKAGE/'SHA256SUMS.txt')==SHA and sha(FBX)==FBX_SHA, 'Consumed T2 identity changed')
    old=read(OLD_NATIVE)
    require(old['reopened'] and old['candidateManifestSha256']==OLD_SHA, 'Accepted right native receipt required')
    # Copy only explicit asset dependencies. No source tree, Saved or player profiles.
    deps=read(LAB/'Automation/Evidence/Exterior417/cpu.json')['reusedNativeFiles']
    result={n:(LAB/n,h) for n,h in deps.items()}
    result.update({n:(OLD_HOST/n,h) for n,h in old['files'].items()})
    require(len(result)==15, 'Expected 11 material dependencies plus 4 accepted right assets')
    for name,(p,h) in result.items():
        require(name.startswith('Content/') and name.endswith('.uasset') and '..' not in Path(name).parts, 'Unexpected dependency path')
        require(sha(p)==h, 'Accepted dependency changed: '+name)
    return result
