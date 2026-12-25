// ZG-FRONTIER-HARBOUR-67. Pier signals of the shared Haven quay. Game thread.
//
// Door      painted number 1..3. Door 1 stands at station Y 0, door 2 at
//           -88 m, door 3 at -176 m; in pilot space at 8800*(Home-(Door-1)).
// Flow      0 idle, 1 a ship inbound through that door, 2 outbound.
// Mine      the door this pilot was given.
// Cleared   this client may move through its own door now. Never pass true
//           before the operator has granted it: the cool arrow is lit from
//           this flag and from nothing else.
// Motion    leaf travel 0..1 of that gate. An arrow breathes while the
//           leaves travel and is steady once they stand open.
// Visible   false stows that door's hardware. Before the first call with
//           true nothing of this kit is on show.
// Dt        frame seconds, only for the phase of that door's own pulse.
//
// Built by dawn() with the Haven pier row and rebuilt with it when the home
// door changes; scrapped when that shell is released. Call per door as often
// as wanted: a material or a component is written only when its value
// changes, nothing is allocated. A door not refreshed for two seconds goes
// dark by itself.
void WFPresentPier67(AWayfarerWorld& World,int32 Door,int32 Flow,bool Mine,bool Cleared,float Motion,bool Visible,float Dt){
    WFBerth::present67(World,Door,Flow,Mine,Cleared,Motion,Visible,Dt);
}
// Link lost: all lamps out at once, hardware stays.
void WFDarkenPiers67(AWayfarerWorld& World){WFBerth::dark67(World);}
// Leaving the shared quay: all hardware off show.
void WFStowPiers67(AWayfarerWorld& World){WFBerth::stow67(World);}
// Doors standing for this world: 3 when built, 0 when not.
int32 WFPierSignals67(AWayfarerWorld& World){return WFBerth::count67(World);}
