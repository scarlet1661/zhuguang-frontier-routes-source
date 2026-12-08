"""Rebuild the actual current assembly and display both flanks from player height."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from rail_stock import CASES,OUT,site
from survey_zone import scene
from K01HullJoints866 import clay
def main():
    parts,piv=scene()
    for key in CASES:
        parts[key]=site.fbx.batch_models(HERE/'model'/(key+'.fbx'),{key})[key]
    folder=OUT/'review'
    folder.mkdir(parents=True,exist_ok=True)
    clay.main((parts,piv),folder,solid=True,views=[
        ('boarding-rail',(1.05,-3.18,.43),(.12,-1,.17),18.0),
        ('aft-rail',(-6.7,4.01,.25),(-.67,1.,.18),10.5)])
if __name__=='__main__':main()
