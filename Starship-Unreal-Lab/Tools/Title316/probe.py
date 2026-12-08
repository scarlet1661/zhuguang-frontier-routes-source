"""Validate the title-screen contract with the native loader before any author asset is installed."""
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'UI298'))
import cold311
trade=cold311.trade
OUT=trade.E/'Title316'
SOURCES=cold311.SOURCES
WIDGET=cold311.WIDGET
CAPTURE=False
CAPTURE_REASON='Native start/quit binding, artwork and Slate focus pending.'
BUILD_WAIT=600


def instrument(hud,sales):
    hud,_=cold311.guards.instrument(hud,sales)
    return hud,'#include "WayfarerStartMenu.h"\n'+(HERE/'start_probe.inl').read_text('utf8')


def validate_native(r):
    assert len(r['cases'])==5 and all(c['passed'] and c['unchanged'] and c['writes']==0 for c in r['cases'])
    trade.write(OUT/'start-states.json',dict(passed=True,cases=r['cases'],rendered=False))
    return dict(startStates=5,saveWrites=0)


if __name__=='__main__':
    seed=Path(trade.read(trade.E/'Cold311/verified.json')['native'])
    assert seed.resolve().is_relative_to((trade.E/'Cold311').resolve()) and trade.read(seed)['passed']
    os.environ['WF316_INPUT']=str(seed)
    cold311.guards.NEGATIVE=False
    cold311.guards.suite296.OUT=Path('title316')
    cold311.guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
    trade.main(suite=sys.modules[__name__])
