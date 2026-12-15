"""Shape each cultivar once in plant space, then sample by aisle distance.
Uses the established 175 vessel and basket interface. All lengths in metres.
"""
def rooted(light,unit):
    def sub(a,b):
        nonlocal light
        if light.count(a)!=1:raise ValueError('greenhouse anchor: '+a[:61])
        light=light.replace(a,b)
    # The old triangular stand-ins grew through adjacent sockets and were
    # still visible from the crosswalk. Give them the same rounded profile
    # with a coarser tessellation, not a separate plant.
    a=light.index('    // Upright new growth')
    b=light.index('    // Two side landings',a)
    light=light[:a]+light[b:]
    a=light.index('                                    auto root=trayDatum(point,side,0)-Z*.006;')
    b=light.index('                                }\n',a)
    light=light[:a]+'''                                    // Pin the plug to the top of the real 265 mm deep pan.
                                    // The service side keeps one row next to the return.
                                    // The two working tiers use the reachable table pitch.
                                    const bool middle=j==0&&level<2;
                                    for(int line=0;line<(j<2?2:1);line++){
                                        auto socket=point+side*(.282+.858*line)+Z*.1325;
                                        double form=.786+.321*span+.096*FMath::Cos(id*1.081+line*9.06);
                                        headLeaf(socket,id+line*148,form,span<.54,false,false,middle?1:2);
                                    }
'''+light[b:]
    sub('bool packed=false,bool farRow=false){','bool packed=false,bool farRow=false,int relief=0){')
    sub('packed?14:farRow?', 'packed?14:relief==2?5:relief?7:farRow?')
    sub('rows=farRow?', 'rows=relief==2?4:relief?6:farRow?')
    sub('cols=farRow?', 'cols=relief==2?2:relief?4:farRow?')
    sub('        spun(Glass,packed?at:at-Z*.008,at+Z*(.044*neck),packed?.013:.019,.011,16);',
        '''        const double bias=FMath::Cos(31.257*salt);
        const double bend=FMath::Sin(13.677*salt);
        const double scaleH=(tender?1.07:.986)+.173*bias+.071*vigor;
        const double curl=salt*.274;
        const double az0=FMath::Sin(curl),az1=FMath::Cos(curl);
        const double open=.77+.164*bend;
        if(packed)spun(Glass,at,at+Z*(.044*neck),.013,.011,16);
        else if(relief==0)spun(Mark,at-Z*.006,at+Z*(.038*neck),.014,.011,12);
        else spun(Glass,at,at+Z*(.039*neck),.018,.009,5);''')
    sub('auto& sec=W.Sections[age<.41?Mark:Glass];','auto& sec=W.Sections[age<(packed?.41:.397+.092*bias+.047*v)?Mark:Glass];')
    sub('                    const V3 p0=at+ray*r+(Z+lean)*h;',unit('growth_field.inl').rstrip())
    return light

def other_walks(code):
    # Gallery near the airlock and wall-mounted propagation shelves share
    # the crop, but their pitch is defined by their own root plugs.
    anchor='    void rosette(V3 root,int id,double growth,bool fine){'
    a=code.index(anchor);b=code.index('    void living(){',a)
    code=code[:a]+anchor+'''
        headLeaf(root,id,FMath::Min(growth,.91),growth<.76,false,fine,fine?0:1);
    }
'''+code[b:]
    p='else canopyBlock(root+dir*offset,.32*growth,key,true);'
    assert code.count(p)==1
    return code.replace(p,'else headLeaf(root+dir*offset,key,growth,growth<.76,false,false,2);')
