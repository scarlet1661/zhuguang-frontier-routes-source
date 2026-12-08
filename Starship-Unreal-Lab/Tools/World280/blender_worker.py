"""Run the unchanged author Blender generator with file-write protection."""
import os,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from readonly import install
install()
assert os.environ.get('WAYFARER_TRIAL280')=='MAIN280'
runpy.run_path(os.environ['WAYFARER_BLENDER_SCRIPT280'],run_name='__main__')
