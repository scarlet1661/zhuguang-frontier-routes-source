"""Photograph the flush tool locks on the approved B transom."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Transom920 import client

OUT = client.art.EVIDENCE / HERE.name
BASE = client.OUT

if __name__ == '__main__':
    client.gear.base.setup()
    for step in sys.argv[1:]:
        if step == 'stage':
            client.stage(HERE/'model', OUT, BASE, 'z'*87+'K01TransomLocks921_86_P')
        elif step == 'playable':
            client.playable(OUT, BASE, 'K01-Transom-Locks-921')
        else:
            client.capture(int(step), OUT, BASE, baseline=BASE)
