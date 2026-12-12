"""Reopen an isolated run after leaving port. Start from the saved game, never move the ship here."""
from journey import *
def resume():
    version,run,profile=sys.argv[1:4]
    with Cockpit(version,run,profile,720,6) as c:
        trip=Trip(c)
        trip.wait(lambda s:not s['cover'] and s['title'],'continue',65)
        trip.pause(.8)
        trip.mark('loaded')
        trip.press('继续游戏')
        trip.wait(lambda s:s['started'] and not s['title'],'continue')
        trip.pause(.67)
        s=trip.mark('again')
        assert s['sit'] and s['stage']=='rendezvous' and s['credits']==0 and s['slot']==trip.volume
        trip.fly(trip.port)
        trip.transfer(True)
        trip.refresh()
if __name__=='__main__':resume()
