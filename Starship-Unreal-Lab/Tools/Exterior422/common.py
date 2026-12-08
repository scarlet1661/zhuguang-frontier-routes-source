"""Fixed combined T2/right-hull acceptance identities; no author mutation."""
import hashlib
import importlib.util
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / 'Automation/Evidence/Exterior422'
HOST = LAB / 'Automation/Work/Exterior422Assets'
OLD_HOST = LAB / 'Automation/Work/Exterior417Assets'
OLD_SHA = 'b83302432d861b4c3b978693ab3bdb0cbab652af3373d1aea17e0a7b200a28b9'
SHA = 'a7757951fad2b336996a6945c69b34535d742f8c56ac64a875771b45c5dca1b2'
FBX_SHA = 'e4902c624dbe09ff725bd7e53b4c9731ae6a75baa669ed0b1a48f80e8cd16a7e'
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-top-aft-p0'
FBX = PACKAGE / 'fbx/part_02484.fbx'
MESH = '/Game/Exterior422/Meshes/batch_013_part_02484'
OLD_NATIVE = LAB / 'Automation/Evidence/Exterior417/native' / OLD_SHA / 'native-assets.json'
CPU = LAB / 'Automation/Evidence/Exterior422/cpu.json'
SLOTS = ['mat_0237','mat_0239','mat_0241','mat_k01port','mat_k01starboardhull']
MATERIALS = ['/Game/Wayfarer/Materials/Instances/MI_' + n for n in SLOTS[:3]] + [
    '/Game/Exterior408/Materials/MI_K01Port', '/Game/Exterior417/Materials/MI_K01StarboardHullFore']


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
