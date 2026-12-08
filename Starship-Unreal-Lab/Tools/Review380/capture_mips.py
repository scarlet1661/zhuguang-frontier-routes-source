"""Same test executable and poses, only the label atlas residency changes."""
import argparse,ctypes,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
s=importlib.util.spec_from_file_location('cargo380_capture',Path(__file__).with_name('capture.py'));c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
c.ASSET_OUT=c.OUT/'mips';c.ASSET_HOST=c.LAB/'Automation/Work/Cargo380MipAssets';c.RESULT_LABEL='shipping-mips'
ctypes.windll.kernel32.SetErrorMode(0x8003)
p=argparse.ArgumentParser();p.add_argument('--height',type=int,choices=[720,1080],default=720)
r=c.capture(p.parse_args().height);print(json.dumps({k:r[k] for k in ['passed','sha256','height','pid'] if k in r}))
