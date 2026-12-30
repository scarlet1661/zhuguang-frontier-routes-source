"""Only a fresh airborne neighbour may return a clock age, never a coordinate change."""
from unittest.mock import patch
import test_joint as lane

class Passing(lane.MarketCase):
    def test_existing_client_and_forged_clock(self):
        import time
        fixed=patch("freight_lane.time.monotonic",return_value=time.monotonic())
        fixed.start();self.addCleanup(fixed.stop)
        self.pose(lane.B,"",(32,0,-550))
        def read(**opts):
            result=self.pose(lane.A,"",(8,0,-808),**opts)
            self.assertEqual(len(result["peers"]),1)
            return result["peers"][0]
        old=read()
        self.assertNotIn("seenMs426",old)
        self.assertEqual(read(sightRev=True),old)
        self.assertEqual(read(sightRev=2),old)
        self.assertEqual(read(sightRev=1,seenMs426=99999),dict(old,seenMs426=0))
        self.assertEqual(read(),old)

    def test_monotonic_age_stale_cutoff_and_no_reappearance(self):
        import time
        with patch("freight_lane.time.monotonic",return_value=time.monotonic()) as sample:
            self.pose(lane.B,"",(88,0,-600))
            sample.return_value+=.119
            def see():return self.pose(lane.A,"",(0,0,-670),sightRev=1)["peers"]
            peer=see()[0]
            self.assertEqual(peer.pop("seenMs426"),119)
            sample.return_value+=.34
            self.assertEqual(see(),[peer])
            sample.return_value+=4.1
            self.assertEqual(see(),[])
            self.pose(lane.B,"",(88,0,-602))
            self.assertEqual(see()[0]["seenMs426"],0)
            self.pose(lane.B)
            self.assertEqual(see(),[])

    def test_existing_range_and_port_boundaries(self):
        for xyz,visible in [((0,0,-5300),True),((0,0,-5301),False)]:
            self.pose(lane.B,"",xyz)
            group=self.pose(lane.A,"",(0,0,-300),sightRev=1)["peers"]
            self.assertEqual(bool(group),visible)
        self.pose(lane.B,"",(88,0,-300))
        self.assertEqual(self.pose(lane.A,sightRev=1)["peers"],[])

class DistrictPulse(lane.MarketCase):
    def restart(self):
        from district_host import DistrictLane
        self.g=DistrictLane(self.db,clock=lambda:self.now)
        self.session={};self.seq={}
        for pilot in (lane.A,lane.B,lane.C):self.connect(pilot)

    def test_mixed_clients_stay_on_position_queue_but_not_other_actions(self):
        from concurrent.futures import ThreadPoolExecutor
        with patch.object(self.g,"_arrive",wraps=self.g._arrive) as admit:
            with ThreadPoolExecutor(2) as pool:
                first=pool.submit(self.pose,lane.A,"",(0,0,-700),sightRev=1)
                other=pool.submit(self.pose,lane.B,"",(88,0,-680))
                first.result();other.result()
            self.assertEqual(admit.call_count,2)
            self.assertEqual(len(self.pose(lane.A,"",(0,0,-701),sightRev=1)["peers"]),1)
            self.pose(lane.B,"",(88,0,-682),unrecognised=True)
            self.assertEqual(admit.call_count,3)
