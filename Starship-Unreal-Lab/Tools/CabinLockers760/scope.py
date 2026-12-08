"""K-01 fronts with a dedicated cabinet pull in the installed cabin."""
from pathlib import Path
from dataclasses import dataclass

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01CabinLockers760"
BASE=LAB/"Automation/Evidence/K01CockpitSideCabinetStudy/paddle-a/paint-match"
SEAT=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit/one-package/bundle"
def part(n):
    return f"part_{n:05d}"

@dataclass(frozen=True)
class Front:
    room: str
    panel: int
    handle: int
    frame: int
    inward: int
    cx: float
    cz: float
    radius: float
    turned: bool=False
    along: float=1.
    across: float=1.

FRONTS=(
    Front("驾驶舱左舷前柜",2266,1198,2265,-1,691,72.5,2),
    Front("驾驶舱左舷后柜",2268,1199,2267,-1,591,72.5,2),
    Front("驾驶舱右舷前柜",2273,1213,2272, 1,691,72.5,2),
    Front("驾驶舱右舷后柜",2275,1214,2274, 1,591,72.5,2),
    Front("卧铺下前抽屉",149,1299,148,-1,290,35.5,7),
    Front("卧铺下后抽屉",151,1300,150,-1,204.5,32,7,False,.88,1.),
    Front("厨房下柜·盆侧",169,1334,168,-1,-24,75.5,8.5),
    Front("厨房下柜·壶侧",171,1335,170,-1,-104,75.5,8.5),
    Front("厨房吊柜·委托终端侧",174,1340,173,-1,2.3,185,6.5,True,.80,.50),
    Front("厨房吊柜·餐具侧",176,1341,175,-1,-129,185,6.5,True,.80,.50),
    Front("水与空气设备柜",196,1376,195,1,342,153,10,True),
)
POSES=(
    ("flight-port",(612,-30,148),(638,-173,62)),
    ("flight-starboard",(612,30,148),(638,173,62)),
    ("bunk",(249,-16,119),(228,-178,38)),
    ("galley",(-61,32,141),(-64,-211,115)),
    ("life",(276,103,154),(320,288,154)),
)
PRESERVE=(2272,2265,148,195,2554,2555,2582,2583,64,69)
REUSED={part(2273),part(1213)}

# Only this drawer and upper door changed following the first in-client label check.
ADJUSTED={part(i) for i in (151,1300,176,1341)}

