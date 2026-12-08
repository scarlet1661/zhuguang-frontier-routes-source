"""Photograph the re-read mesh and verify it actually meets the projecting frame."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlRoot878.scene import assembly,overlay
from K01HullJoints866 import clay
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
VIEWS=[('near',(-11.19,-3.00,2.32),(-1,-.62,.69),2.78),('axial',(-11.36,0,2.20),(-1,.035,.32),12.5)]
def main():
    parts,piv=assembly();overlay(parts,HERE.name)
    root=OUT/'review/after';root.mkdir(parents=True,exist_ok=True)
    clay.main((parts,piv),root,solid=True,views=VIEWS)
if __name__=='__main__':main()
