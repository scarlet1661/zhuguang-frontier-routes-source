"""ZG-DESK-118. The feed racks beside the depot on the shared project page: three stages, each open to its own crew.
Two sources change. Without board.baton from the port every page stays as it is.

Not called relay: that is the id of Farwatch, and relay_project is the pilot's own building site there."""


def install(change, read, unit):
    change('GameRuntime.cpp',
        ('            else if(S(Link->Intent,"kind")==TEXT("build_depot")&&In(S(Ack,"error"),{"quay-revision-conflict","quay-conflict"}))\n',
         '''            else if(S(Link->Intent,"kind").StartsWith(TEXT("baton_"))&&S(Ack,"error")==TEXT("quay-conflict"))
                Link->QuayProblem=S(Link->Intent,"kind")==TEXT("baton_drill")?TEXT("矿面已变，没有开钻"):
                    S(Link->Intent,"kind")==TEXT("baton_release")?TEXT("认领已结束"):TEXT("余量已变，没有认领");
            else if(S(Link->Intent,"kind")==TEXT("build_depot")&&In(S(Ack,"error"),{"quay-revision-conflict","quay-conflict"}))
'''))
    change('Workbench298.inl',
        ('\nvoid Joint298(TSharedRef<SVerticalBox> sheet,TSharedRef<SVerticalBox> side){\n',
         '\n' + unit('baton118_page.inl') + '\nvoid Joint298(TSharedRef<SVerticalBox> sheet,TSharedRef<SVerticalBox> side){\n'),
        ('        if(!Shifts60(sheet,side,Board,edit)){Depot271(sheet,side,Board,edit);Past60(side,Board);}\n',
         '        if(!Baton118(sheet,side,Board,edit)&&!Shifts60(sheet,side,Board,edit)){Depot271(sheet,side,Board,edit);Past60(side,Board);}\n'),
        # the ways in that mean the depot
        ('void Open60(const FString& site){Site60=site;', 'void Open60(const FString& site){Project118=0;Site60=site;'),
        ('TEXT("返回共建"),[this,site](){Site60=site;QuaySheet=5;', 'TEXT("返回共建"),[this,site](){Project118=0;Site60=site;QuaySheet=5;'),
        # beside the make-up shift on the order page
        ('''                        [this,port=S(mine287,"port")](){Open60(port);},!WFLane::QuayBusy());
                }
''', '''                        [this,port=S(mine287,"port")](){Open60(port);},!WFLane::QuayBusy());
                }
                Prompt118(Detail);
'''))
