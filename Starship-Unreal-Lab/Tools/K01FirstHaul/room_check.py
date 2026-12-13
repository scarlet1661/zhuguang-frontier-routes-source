"""A continuous handover, including the moment the empty cart leaves the rack."""
from journey import Trip, Cockpit
import sys
class Room(Trip):
    def mark(self,name,photo=True):
        s=super().mark(name,photo)
        if name=='placing':
            for k in range(5):
                self.pause(.226);self.photo('to-rack-%d'%k)
        if name=='returning':
            for k in range(6):
                self.pause(.37)
                self.photo(('crop-' if self.route=='meadow_return' else '')+'to-park-%d'%k)
        return s
if __name__=='__main__':
    version,tag=sys.argv[1:]
    with Cockpit(version,tag,tag,1080,14) as c:
        Room(c,'greenhouse').first(True)
