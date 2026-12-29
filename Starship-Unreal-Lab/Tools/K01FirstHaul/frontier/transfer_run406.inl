    int Pans=-1,Packed=-1,Personal=-1;
    void material(){
        Line63 racks=Now;
        // The top row moves into the cradle. Keep ready stock and material
        // being processed separate. An in-flight kit cannot also be on a shelf.
        const int ore=Cycle.on()?Cycle.waiting():FMath::Min(Now.Ready,12);
        if(!Cycle.on())racks.Ready-=ore;
        racks.Free=FMath::Max(0,Now.Free-Cycle.heldBack());
        if(const auto k=racks.load();k!=Goods){
            Metal W;lineLoad(W,racks);sheet(Load.Get(),W,true);Goods=k;Rebuilt++;
        }
        const int n=Cycle.outgoing()?Cycle.Made:0,kept=n?Cycle.Kept:0;
        const int pans=Now.Online?ore:0;
        if(Pans!=pans||Packed!=n||Personal!=kept){
            Metal W; Transfer406 D(W);if(n)D.orders(n,kept);else if(pans)D.feed(pans);
            sheet(Strip.Get(),W);Pans=pans;Packed=n;Personal=kept;Rebuilt++;
        }
    }
    void draw(const Line63& To,bool Fresh){
        if(Owner->Loading&&To.shell()!=Frame){
            Next=To;Held=true;HeldLive=Fresh;Live=Live&&Fresh;Cycle.Armed=false;light();return;
        }
        Held=false;
        if(!Fresh&&Now.Online&&To.Online){Live=false;light();return;}
        if(Live&&Fresh&&To.Online&&Now.Online&&To.Shift>=0&&To.Shift<Now.Shift)return;
        const bool Had=Now.Online;
        Now=To;Live=Fresh;
        Cycle.see(Now,Live);
        if(const auto k=Now.shell();k!=Frame){
            Metal W;lineShell(W,Now);sheet(Shell.Get(),W);Frame=k;Rebuilt++;park(!Now.World);
        }
        if(Now.Online!=Had){
            for(int i=0;i<6;i++){Metal W;if(Now.Online)Mill63(W).gear(i,V3::ZeroVector);sheet(Gear[i].Get(),W);}
            for(int i=0;i<3;i++){Metal W;if(Now.Online){Mill63 D(W);D.ram(i,0.);D.ram(i+3,0.);}sheet(Ram[i].Get(),W);}
            Metal A,B;if(Now.Online){Transfer406(A).pallet();Transfer406(B).forks();}
            sheet(Cart.Get(),A);sheet(Lift.Get(),B);
            for(int i=0;i<6;i++){Metal W;if(Now.Online)Transfer406(W).shutter(i%3);sheet(Gates[i].Get(),W);}
        }
        move(0.);light();
    }
    void move(double Step){
        const bool was=runs();
        if(was)Cycle.tick(Step);
        if(was!=runs())light();
        if(Step==0.||Pans!=Cycle.waiting()||Packed!=(Cycle.outgoing()?Cycle.Made:0)||was!=runs())
            material();
        const double a=2.*UE_PI*Cycle.stroke();
        Mill63 D(Spare);
        for(int k=0;k<6;k++)
            Gear[k]->SetRelativeLocationAndRotation(D.hub(k)*100.,FQuat(V3::YAxisVector,k%2?a:-a));
        for(int j=0;j<3;j++)
            Ram[j]->SetRelativeLocation(V3(0.,0.,100.*Mill63::Throw*FMath::Sin(a+Mill63::tip(j%2?j+3:j))));
        const V3 bed=V3(Cycle.x(),0.,Cycle.z())*100.;
        Lift->SetRelativeLocation(V3(0.,0.,bed.Z));
        Cart->SetRelativeLocation(bed);Strip->SetRelativeLocation(bed);
        for(int i=0;i<6;i++){
            const double f=i<3?Cycle.front(Now.Blocked):Cycle.rear(Now.Blocked);
            Gates[i]->SetRelativeLocation(V3(i>=3?-100.*Transfer406::Stroke:0.,0.,69.2*(1+i%3)*f));
        }
    }
