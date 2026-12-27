"""A short same-machine check of the two payment clocks. Uses the existing
through trial (private profiles, loopback, physically moving trays) unchanged.
No control seam in the shipping client. Skip duplicate intermediate photos.
"""
from pathlib import Path
import sys
import through_trial as duel
import liftoff_trial as shift


class Duty(duel.Desk):
    def photo(self,name):
        if name in {"hold-choice","take","yield","fees-paid","rack-done","work","confirm","released","retract"} or "fail" in name:
            return super().photo(name)

    def click(self,prefix,*,exact=False):
        if prefix=="接手卸货":
            self.c.key("F3");self.pause(.38)
            super().click(prefix)
            self.c.action("state","quay")
            self.photo("work")
            page=self.c.action("state","quay")
            assert "运单保留   ·   货管费照付 40 CR" in page["words"],page["words"]
            assert any(x["text"]=="接手 · 退回 40 CR" for x in self.buttons())
            self.c.key("Escape");self.pause(.28)
            assert not any("接手 · 退回" in x["text"] for x in self.buttons())
            self.c.key("F1");self.pause(.38)
        super().click(prefix,exact=exact)
        if prefix=="两港装卸" and not getattr(self,"retracted",False):
            self.retracted=True
            active=lambda v:v["crew"].get("active",{})
            posted=self.read(lambda v:active(v).get("phase")=="open")
            card=active(posted)["handover"]
            assert card["waiting"]==8 and card["refund"]==80 and card["retained"]==0,card
            super().click("撤回退款")
            self.photo("retract")
            view=self.c.action("state","quay")
            assert view["quay"]["parts"]["pilot_balance"]==520
            assert "撤回 · 退 80 CR" in [x["text"] for x in self.buttons()]
            super().click("撤回 · 退 80 CR")
            money=self.read(lambda v:not active(v) and v["parts"]["pilot_balance"]==600)
            assert money["crew"]["job"]=="BR-001"
            duel.store(self.c.target/"refund.json",dict(quoted=card,before=520,after=600))
            super().click(prefix,exact=exact)
        elif prefix=="交还船长":
            bill=self.read()["crew"]["active"]["handover"]
            assert bill["moving"]==8 and bill["posted"]==0 and bill["retained"]==bill["refund"]==40
            if not bill["settled"]:self.photo("hold-choice")


def run(version,scope):
    if scope=="shift":
        shift.Desk=Duty
        shift.trial(version,"passage278-6ca613","release")
    else:
        assert scope=="duty"
        duel.Desk=Duty
        duel.trial(version,"take",retract=True)


if __name__=="__main__":run(*sys.argv[1:])
