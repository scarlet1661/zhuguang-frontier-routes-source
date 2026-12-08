"""Reuse the ordinary regional milestone capture unchanged; current binary only."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Outer429 import capture
capture.E=LAB/'Automation/Evidence/Sun431'
capture.OUT=capture.E/'normal-r1'
def run(height):
    # Preserve Outer429's native/art assertions while using this revision's output.
    original=capture.core.capture
    def revised(h, *, normal=None):
        capture.core.OUT=capture.E/'terminal-r1'
        return original(h,normal=normal)
    capture.core.capture=revised
    try:return capture.run(height)
    finally:capture.core.capture=original
if __name__=='__main__':print(run(int(sys.argv[1])))
