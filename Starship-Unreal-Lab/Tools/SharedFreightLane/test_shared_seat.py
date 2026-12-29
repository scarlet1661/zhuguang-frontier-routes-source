"""Transient helm handover on the real lane. No platform identity or player saves."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json

import test_pulse as p
from test_joint import A, B, C
from district_host import DistrictLane, running
from freight_lane import FreightLane
from private_room import visiting

AXES = [1, 0, 1, 0, -1, 0]


class Crew(TestCase):
    def setUp(self):
        self.resources = stack = ExitStack()
        self.addCleanup(stack.close)
        self.path = Path(stack.enter_context(TemporaryDirectory())) / "shift.db"
        self.clients, self.s, self.n, self.r = {}, {}, {}, {}

    def begin(self, district=False):
        self.lane = DistrictLane(self.path) if district else FreightLane(self.path, joint=True)
        self.resources.callback(self.lane.db.close)
        for k in (A, B, C):
            self.clients[k] = self.lane
            self.login(k)

    def login(self, k):
        self.s[k] = p.join(self.clients[k], k)["session"]
        self.r[k], self.n[k] = {}, 0

    def message(self, key, op="", ticket=None, **fields):
        self.n[key] += 1
        msg = p.helm(self.s[key], int(key[0]), self.n[key])
        state = msg["pose"]
        state.update(visible=False, speed=0, stage="available")
        state["flight"]["dock"] = "haven"
        msg["helmSeat"] = {"ready": True, "ship": "test-" + key[0], "eye": [11, 50, 320],
                           "act": op, "ticket": self.r[key].get("ticket", "") if ticket is None else ticket,
                           **fields}
        return msg

    def receive(self, k, msg):
        code, reply = self.clients[k].handle(p.POST, msg, k)
        self.assertEqual(code, 200, reply)
        self.assertEqual(reply["seq"], msg["seq"])
        self.r[k] = reply["helmSeat"]
        return self.r[k]

    def send(self, key, *args, **kw):
        return self.receive(key, self.message(key, *args, **kw))

    def invite(self):
        self.assertEqual(self.send(A)["phase"], "alone")
        self.assertEqual(self.send(A,"open")["phase"], "open")
        offer, = self.send(B)["offers"]
        self.assertEqual(offer["ship"], self.r[A]["ship"])
        return offer["ticket"]

    def aboard(self):
        self.assertEqual(self.send(B,"request",self.invite())["phase"], "request")
        self.assertEqual(self.send(A)["phase"], "request")
        self.assertEqual(self.send(A,"accept")["phase"], "crew")
        self.assertFalse(self.send(B)["steering"])
        self.assertFalse(self.send(A,"give")["steering"])
        pilot = self.send(B)
        self.assertTrue(pilot["steering"])
        self.assertEqual(pilot["ship"], self.r[A]["ship"])
        self.assertEqual(set(pilot), {"ship","ticket","phase","captain","steering",
                                       "eye","q","speed","berth","angle"})
        return pilot["ticket"]

    def exchange(self):
        first = self.aboard()
        self.send(B,controls=AXES)
        host = self.send(A)
        self.assertEqual(host["controls"], AXES)
        self.assertEqual(host["batch"], self.n[B])
        turn = self.message(A,eye=[12,87,201])
        turn["pose"]["flight"].update(yaw=31,dock="")
        turn["pose"].update(visible=True,speed=89)
        self.receive(A,turn)
        self.assertEqual(self.send(B)["eye"], [12,87,201])
        self.assertEqual(self.r[B]["angle"],31)
        late = self.message(B,controls=AXES)
        self.assertTrue(self.send(A,"take")["steering"])
        self.assertFalse(self.receive(B,late)["steering"])
        self.assertEqual(self.clients[B].handle(p.POST,late,B)[0],409)
        self.assertNotIn("controls",self.send(A))
        self.send(A,"give")
        self.send(B,ticket=first,controls=AXES)
        self.assertNotIn("controls",self.send(A))
        self.send(B,controls=AXES)
        self.assertIn("controls",self.send(A))
        self.assertFalse(self.send(B,"return")["steering"])
        self.assertTrue(self.send(A)["steering"])
        self.assertEqual(self.send(B,"leave")["phase"],"alone")
        self.assertEqual(self.send(A)["phase"],"alone")
        for k in (A,B):
            msg = self.message(k)
            msg["pose"]["flight"]["dock"]=""
            msg["pose"].update(speed=20,visible=True)
            self.assertEqual(self.receive(k,msg)["phase"],"alone")

    def test_district_tls(self):
        host, code = self.resources.enter_context(running(self.path,"127.0.0.1","yard",local=True))
        self.lane = host.world
        for k in (A,B):
            client=self.resources.enter_context(visiting(code,"yard",local=True,district=True))
            client.hello(k)
            self.clients[k]=client
            self.login(k)
        self.exchange()

    def test_one_helm(self):
        self.begin()
        self.exchange()

    def test_competing_visitors(self):
        self.begin(True)
        invite = self.invite()
        with ThreadPoolExecutor(2) as ex:
            replies=list(ex.map(lambda k:self.send(k,"request",invite),(B,C)))
        self.assertEqual(sorted(r["phase"] for r in replies),["alone","request"])
        self.assertEqual(self.send(A,"give")["phase"],"request")
        self.send(A,"accept")
        remaining = [k for k in (B,C) if self.send(k)["phase"]=="crew"]
        self.assertEqual(len(remaining),1)
        self.assertEqual(self.send(remaining[0],"give")["phase"],"crew")

    def test_deny_authority_and_money(self):
        self.begin(True)
        self.aboard()
        old=self.lane.db.total_changes
        for msg in (dict(quayOrder={"op":"buy","pilot":A}),dict(landed=12),
                    dict(cart={}),dict(havenExit={"request":"x"}),dict(helmSeat=None)):
            body=self.message(B,controls=AXES)
            if msg.get("helmSeat",1) is None:body.pop("helmSeat")
            else:body.update(msg)
            self.assertEqual(self.lane.handle(p.POST,body,B)[0],409)
        for path in self.lane.quay_paths:
            self.assertEqual(self.lane.handle(path,dict(session=self.s[B],pilot=A,op="buy"),B)[0],409)
        for kw in (dict(controls=AXES+[0]),dict(controls=[True]*6),dict(controls=[-2]*6),
                   dict(eye=[1,2,10**500]),dict(payment=1),dict(act="dock")):
            self.assertEqual(self.lane.handle(p.POST,self.message(B,**kw),B)[0],400)
        forged=self.message(B)
        forged["session"]=self.s[A]
        self.assertEqual(self.lane.handle(p.POST,forged,B)[0],409)
        self.assertEqual(self.lane.db.total_changes,old)
        self.assertNotIn("controls",self.send(A))

    def test_gauge_is_ephemeral_and_only_follows_own_captain(self):
        self.begin()
        captain=[8,8,4,8,0,0,0,8,0,0]
        other=[0,8,0,8,0,0,0,8,0,0]
        self.aboard()
        self.assertNotIn("gauge",self.send(A,gauge=captain))
        first=self.send(B,gauge=other)
        self.assertEqual(first["gauge"],captain)
        first["gauge"][0]=3
        self.assertEqual(self.send(B)["gauge"],captain)
        self.assertNotIn("gauge",self.send(C))
        operations=self.lane.db.total_changes
        for g in ([1,0]*5,[],[True,8]*5,[0,129]*5,[0,-1]*5,
                  [0,3.5]*5,other+[1],"all",dict(price=90),[None]*10):
            self.assertEqual(self.lane.handle(p.POST,self.message(A,gauge=g),A)[0],400)
        self.assertEqual(self.lane.db.total_changes,operations)
        self.assertEqual(self.send(B)["gauge"],captain)
        self.send(A,"take",gauge=captain)
        self.assertEqual(self.send(B)["gauge"],captain)
        self.assertNotIn("gauge",self.send(B,"leave"))
        self.assertNotIn("gauge",self.send(B))
        self.assertNotIn("gauge",self.send(A))

    def test_both_replaced(self):
        self.begin()
        for key in (A,B):
            old=self.aboard()
            stale=self.message(key)
            self.login(key)
            self.assertEqual(self.lane.handle(p.POST,stale,key)[0],409)
            for visitor in (A,B):
                self.assertEqual(self.send(visitor,ticket=old,controls=AXES)["phase"],"alone")

    def test_timeout_and_change(self):
        self.begin()
        self.aboard()
        self.send(B,controls=AXES)
        slot=next(iter(self.lane.seat.pairs.values()))
        seq,at,values=slot["controls"]
        slot["controls"]=seq,at-.6,values
        self.assertNotIn("controls",self.send(A))
        self.lane.sessions[slot["visitor"]]["seatAt"]-=3
        self.assertEqual(self.send(A)["phase"],"alone")
        self.assertEqual(self.send(B)["phase"],"alone")
        self.aboard()
        self.assertEqual(self.send(A,ship="another")["phase"],"alone")
        self.assertEqual(self.send(B)["phase"],"alone")
        first_grant=self.aboard()
        ref=self.r[B]["ship"]
        self.assertEqual(self.send(B,ready=False)["phase"],"alone")
        self.assertEqual(self.send(A)["phase"],"alone")
        rows=[q for q in self.lane.db.iterdump() if q.startswith("INSERT")]
        self.assertTrue(rows)
        for marker in (first_grant,ref,"helmSeat","test-1","test-2"):
            self.assertNotIn(marker,json.dumps(rows))
