"""Fixed OPT02 single-component visibility diagnosis; isolated Shipping, never install."""
import argparse, ctypes, importlib.util, json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('visibility379_base',LAB/'Tools/Review374/capture.py')
core=importlib.util.module_from_spec(s);s.loader.exec_module(core)
core.OUT=LAB/'Automation/Evidence/Review379/visibility'
core.PROBE=Path(__file__).with_name('visibility.inl')
IDS=['01838','01839','01821','01822','01823','02243','02460','02461','02462','02463','02464','02465','02466']
core.SHOTS={108:['baseline']+['hide-'+x for x in IDS]+['restored']}
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 p=argparse.ArgumentParser();p.add_argument('action',choices=('build','capture','gate'));p.add_argument('--height',type=int,choices=(720,1080),default=720);a=p.parse_args()
 result=core.build() if a.action=='build' else core.gate()[1] if a.action=='gate' else core.capture(a.height)
 print(json.dumps(result,ensure_ascii=False))
