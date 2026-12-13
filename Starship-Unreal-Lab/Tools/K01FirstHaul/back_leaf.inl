static void aft(Metal& M,double Side){
    M.place({-4765,0,0},V3(0,Side,0),V3::UpVector,V3::XAxisVector);
    pressureWeb(M,-Side,false);
    if(Side>0){
        M.pad(HardSteel,688,631,898,244,17.,28.,6.,2.);
        M.pad(Seal,688,631,878,227,27.96,34.4,5.,2.);
        Machined Fab(M);
        for(double a:{-1.,1.})for(double b:{-1.,1.})
            Fab.nut(688+a*427.,631+b*92.,34.36,5.);
    }
}
// Supplemental skins only. Port basis in centimetres: +X faces arriving
