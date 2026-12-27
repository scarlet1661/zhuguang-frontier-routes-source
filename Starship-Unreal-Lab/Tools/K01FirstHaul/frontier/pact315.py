"""Attach the warehouse display to the selected charter terms. Never rewrite a receipt."""
import re

def install(change,read,unit):
    wb=read("WayfarerWorkbench298.inl")
    period=re.findall(r"\bb\.Expiry=x\.Shift\+([1-9][0-9]*);",read("WayfarerEconomy.h"))
    if len(period)!=1:
        raise ValueError("recheck departure rule for the unsigned quote")
    anchor="static FString BoatState298(const ZGCharter::Book& b,int at){"
    first=wb.index('        if(b.Pledged||(!b.Stop&&b.Plan.Runs-b.Run>=3)){')
    last=wb.rindex('        Ruling(Mid,10.f);',first,wb.index('const int plant=Ch::origin(b.Plan.Lane);',first))
    if '班未结清则停航' not in wb[first:last] or '12 班内发完' not in wb[first:last]:
        raise ValueError("signed and unsigned UI anchors changed")
    change("Workbench298.inl",
           (anchor,unit("pact315.inl").replace('CHARTER_PERIOD',period[0])+anchor),
           (wb[first:last],"        "+unit("pact_panel315.inl")))
