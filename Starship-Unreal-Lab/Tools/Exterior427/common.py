"""MAIN427: one normal-only shoulder candidate, isolated from production."""
import hashlib
import importlib.util
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB / 'Automation/Evidence/Exterior427'
HOST = LAB / 'Automation/Work/Exterior427Assets'
OLD_HOST = LAB / 'Automation/Work/Exterior423Assets'
SHA = '4f806b6fd8ba98dd7687165a3f9f609ddefac9130a78426877c69c9f45804918'
FBX_SHA = '3b7606eac75ff4684de37e0ca6672e0ad61478a2b79c73f72eff4504ba19671e'
PACKAGE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-starboard-surface-p0'
FBX = PACKAGE / 'fbx/part_02488.fbx'
MESH = '/Game/Exterior427/Meshes/batch_013_part_02488'
BASE_MESH = '/Game/Exterior412/Meshes/batch_013_part_02488'
CPU = ROOT / 'cpu.json'
SLOTS = ['mat_0237', 'mat_0239']
MATERIALS = ['/Game/Exterior412/Materials/MI_K01StarboardShoulder'] * 2

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok, reason):
    if not ok: raise RuntimeError(reason)
def write(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', 'utf-8')
def guard():
    spec = importlib.util.spec_from_file_location('guard427', LAB/'Tools/World279/native.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def preflight():
    r = read(CPU)
    require(r['cpuDeltaPassed'] and r['packageSha256sums']==SHA and r['candidateSha256']==FBX_SHA, 'CPU identity required')
    require(sha(PACKAGE/'SHA256SUMS.txt')==SHA and sha(FBX)==FBX_SHA, 'Frozen candidate changed')
    contract = read(LAB/'Docs/ArtContracts/ART-K01-01-surface-continuity-main423.json')
    for part in contract['parts']:
        require(sha(Path(part['nativePath']))==part['nativeSha256'], 'Production part changed')
    old = read(LAB/'Automation/Evidence/Outer425/normal/plan.json')
    # Record a small explicit dependency closure, never enumerate profiles or clone the project.
    names = ['Content/Exterior408/Materials/M_K01_Surface.uasset',
             'Content/Exterior412/Materials/MI_K01StarboardShoulder.uasset',
             'Content/Exterior412/Textures/T_K01Starboard_BC.uasset',
             'Content/Exterior412/Textures/T_K01Starboard_ORM.uasset',
             'Content/Exterior412/Meshes/batch_013_part_02488.uasset']
    pins = ROOT/'dependency-pins.json'
    require(pins.is_file(), 'Fixed production dependency pins required')
    hashes = read(pins)
    require(set(hashes)==set(names), 'Dependency scope changed')
    for n,h in hashes.items(): require(sha(LAB/n)==h, 'Dependency changed: '+n)
    return {n:(LAB/n,h) for n,h in hashes.items()}
