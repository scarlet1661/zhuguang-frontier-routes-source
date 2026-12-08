"""MAIN378: retain Review374 guards and candidate parameters; scope transform checks to mutation."""
import ctypes,importlib.util,argparse,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('material374_base',LAB/'Tools/Review374/capture.py')
core=importlib.util.module_from_spec(s);s.loader.exec_module(core)
core.OUT=LAB/'Automation/Evidence/Review378/comparison'
core.PROBE=Path(__file__).with_name('material.inl')
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 p=argparse.ArgumentParser();p.add_argument('action',choices=('build','capture'));p.add_argument('--height',type=int,choices=(720,1080),default=720);a=p.parse_args()
 result=core.build() if a.action=='build' else core.capture(a.height)
 print(json.dumps(result,ensure_ascii=False))
