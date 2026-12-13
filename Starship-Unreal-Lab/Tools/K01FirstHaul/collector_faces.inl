// Clamp the cool reflector into its own 4 by 3 metal cells. The pressure
// drum retains its original planting colours. Rolled trim follows each bank.
M.pad(HardSteel,y,j*1690.,Half*.50-202.,1505.,48.,72.,54.,7.);
const double tilt=(j+1)*.012-.011;
const V3 Fold=V*FMath::Cos(tilt)+Normal*FMath::Sin(tilt);
const V3 FrontNormal=Normal*FMath::Cos(tilt)-V*FMath::Sin(tilt);
M.place(Hinge+V*(j*1690.)+Normal*72.,Y,Fold,FrontNormal);
const double width=Half*.50-226.;
for(int row:{-1,1}){
    M.pad(Porcelain,y,row*363.,width,695.,-21.,39.,13.,5.);
    M.pad(Edge,y,row*680.,width+6.,34.,31.,65.,5.,3.);
    for(int t:{-1,1}){
        M.pad(HardSteel,y+t*width*.445,row*636.,67.,108.,36.,72.,15.,6.);
        M.pad(Edge,y+t*width*.445,row*624.,37.,47.,71.,86.,9.,5.);
    }
}
M.pad(Seal,y,0,width+18.,40.,-8.,58.,3.,3.);
M.pad(Edge,y,0,width+14.,17.,56.,67.,2.,2.);
M.place(Hinge,Y,V,Normal);
