"""Resume the MAIN348 order in the isolated NullRHI regression world."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

def run(folder, partial=False, onward=False):
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here.parent))
    from UI297 import verify as guards
    guards.NEGATIVE = False
    guards.suite296.OUT = Path("return309")
    seed = folder.parent / "Parts349" / "accepted-main348.json"
    digest = guards.trade.sha(seed)
    if digest != "695e2978d025bbdb6889c6b108a73d9bc284ff3a6b98d8d3257722d3047cc046":
        raise ValueError("Different processing-order save")
    def instrument(hud, sales):
        hud, sales = guards.instrument(hud, sales)
        anchor = '    if(!Fixture(TEXT("widget")))return {};'
        setup = (here / "parts349_native.inl").read_text("utf8")
        if onward:
            if not partial:
                raise ValueError("The onward journey requires the one-unit sale")
            setup += (here / "remainder351_native.inl").read_text("utf8")
        sales = guards.trade.one(sales, anchor, setup + chr(10) + anchor)
        target = '{"initialComparison",Projection}'
        return hud, guards.trade.one(sales, target, '{"parts349",OrderTrip},' + target)
    def validate(report):
        trip = report["parts349"]
        assert trip["passed"] and len(trip["ports"]["rows"]) >= 3, trip
        if partial:
            assert trip["cost"] == 202 and trip["ledgerCost"] == 606 and trip["remainingUnits"] == 3
            assert trip["endBalance"] == 3555 + trip["price"] and trip["profit"] == trip["price"] - 202
        result = dict(guards.validate_native(report), parts349=trip, orderSaveSHA256=digest)
        if onward:
            result["resale"] = trip["resale"]
            for row in result["resale"]:
                assert row["persisted"] and row["cancelled"] and row["sales"] == 2, row
                assert row["forecast"] == row["proceeds"] == row["quote"] and row["cost"] == 606, row
        return result
    os.environ["WF349_INPUT"] = str(seed)
    os.environ["WF349_SALE_UNITS"] = "1" if partial else "4"
    guards.suite296.prior.check_ubt_trace_access(["UnrealBuildTool.dll"])
    guards.trade.main(suite=SimpleNamespace(HERE=here, SOURCES=guards.SOURCES,
        WIDGET=guards.WIDGET, OUT=folder/"stability", BUILD_WAIT=600, CAPTURE=False,
        CAPTURE_REASON="Gameplay and persisted ledger only; no graphics.", instrument=instrument,
        validate_native=validate))

if __name__ == "__main__":
    import argparse
    import ctypes
    parser = argparse.ArgumentParser(description="Repeat the onward sale using the isolated processing order.")
    parser.add_argument("case", choices=["resale351"])
    parser.parse_args()
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    lab = Path(__file__).resolve().parents[2]
    run(lab / "Automation/Evidence/Resale351", partial=True, onward=True)
