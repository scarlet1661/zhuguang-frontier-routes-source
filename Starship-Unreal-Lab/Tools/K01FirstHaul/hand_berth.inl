// The same surveyed centreline is used after disengaging the pilot.
// Do not invent a docking stage or turn clearance for a hand flown approach.
if(!S.Auto){
    Text(34,310,TEXT("距泊位"),28,Sub,224);
    Text(394,370,WFUI225::Metres(Range),58,Main,349,true);
}else
