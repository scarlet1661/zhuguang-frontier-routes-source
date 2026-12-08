"""Reuse the three presentation regressions without repeating scene renders."""
import sys
from pathlib import Path
TOOLS=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(TOOLS))
from UI297 import verify as suite
suite.NEGATIVE=False
suite.CAPTURE=False
suite.CAPTURE_REASON='Dock-only retry label; actual Shipping views are captured by Orders359/accept.py.'
suite.BUILD_WAIT=600
suite.OUT=suite.trade.E/'Orders359/stability'
suite.suite296.OUT=Path('native')
if __name__=='__main__':
    suite.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    suite.trade.main(suite=suite)
