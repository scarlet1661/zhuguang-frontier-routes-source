"""Cook the two mesh overrides using the existing review-only editor host."""
from pathlib import Path
import sys

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from CargoDeck753.prepare import stage_meshes

if __name__=="__main__":
    study=lab/"Automation/Evidence/K01BunkCurtainStudy/strap-a"
    if sys.argv[1:]==["fit"]:
        stage_meshes(study/"fit","K01BunkCurtain755FitCook","zzzzzzzK01BunkCurtain755Fit_755_P")
    else:
        stage_meshes(study,"K01BunkCurtain755Cook","zzzzzzzK01BunkCurtain755_755_P")
