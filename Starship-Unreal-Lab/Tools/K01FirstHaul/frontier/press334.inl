// A physical press stays with its original button. Crossing the Slate drag
// threshold cancels it even when the pointer travels back inside the button.
struct FDeckPress334 {
    int32 User=INDEX_NONE;
    uint32 Pointer=0;
    double X=0,Y=0,Limit2=0;
    bool Cancelled=false;
    bool Owns(int32 Who,uint32 Which)const{return User!=INDEX_NONE&&User==Who&&Pointer==Which;}
    void Begin(int32 Who,uint32 Which,double Px,double Py,double Threshold2){
        User=Who;Pointer=Which;X=Px;Y=Py;Limit2=Threshold2>0.?Threshold2:1.;Cancelled=false;
    }
    bool Check(double Px,double Py,bool Inside){
        const double dx=Px-X,dy=Py-Y;
        if(!Inside||!(dx*dx+dy*dy<Limit2))Cancelled=true;
        return !Cancelled;
    }
    void Reset(){User=INDEX_NONE;Cancelled=true;}
};
