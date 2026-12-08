"""Run one frozen TL-26 wheel export or one review frame under the project Blender budget."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


LAB = Path(__file__).resolve().parents[3]
BASE = LAB.parent / 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1'
SOURCE = BASE / 'candidate-machinery-cart-return-a'
INPUT = BASE / 'engineering-cart-roll-input'
OUTPUT = BASE / 'candidate-cart-wheel-handoff'
SCRIPT = INPUT / 'cart_roll_checked.py'
PYTHON = Path('C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe')
FRAMES = {'export': 'export', 'straight': 'k03', 'turn': 'k06', 'dock': 'k11'}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run(action):
    mode = FRAMES[action]
    if (digest(SCRIPT) != '8ef045161e624f0bfef02fda27b5b644b55f68b69a3e1dbc93a1e35c78ada38f'
            or digest(SOURCE / 'source/r4_build_bl.py') != 'bee51b13b2040909e93e19325de56d3e66339dc7b61cea943a486c6489086a57'):
        raise ValueError('Frozen Blender input changed')
    if OUTPUT.resolve() != BASE.resolve() / OUTPUT.name:
        raise ValueError('Candidate path is redirected')
    OUTPUT.mkdir(exist_ok=True)
    for name in ('split.json', 'shots.json', 'pieces_roll.npz', 'roll_frames.npz', 'roll_states.json', 'roll_report.json'):
        target = OUTPUT / name
        if not target.exists():
            shutil.copyfile(INPUT / name, target)
        elif digest(target) != digest(INPUT / name):
            raise ValueError('Existing candidate input differs: ' + name)
    castors = json.loads((INPUT / 'split.json').read_bytes())['castors'].values()
    if action == 'export':
        products = [OUTPUT / 'fbx' / (caster[key] + '.fbx') for caster in castors for key in ('fork', 'wheel')]
        products += [OUTPUT / 'data/build-report.json', OUTPUT / 'blend/TL26_cart_castor_roll.blend']
    else:
        products = [OUTPUT / (mode + '.png'), OUTPUT / 'views/raw' / ('M1_' + mode + '_grey_roll.png')]
    if all(path.is_file() and path.stat().st_size for path in products):
        print('Already present:', ', '.join(p.name for p in products))
        return
    logs = LAB / 'Automation/WorkRelay/orders/ZG-TL26-CART-WHEEL-EXPORT-R1'
    logs.mkdir(exist_ok=True, parents=True)
    log = logs / ('blender-' + action + '.log')
    args = [str(PYTHON), '-B', '-X', 'utf8', str(LAB / 'Tools/blender_budget.py'), '--background',
            '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '--python', str(SCRIPT),
            '--', str(SOURCE), str(OUTPUT), mode]
    with log.open('wb') as stream:
        result = subprocess.run(args, cwd=BASE, stdout=stream, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode or not all(p.is_file() and p.stat().st_size for p in products):
        raise RuntimeError('Blender did not deliver ' + action + ': ' + log.read_text(errors='replace')[-1500:])
    print('Blender completed:', ', '.join(p.name for p in products))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=FRAMES)
    run(parser.parse_args().action)
