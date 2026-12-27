class SRack351 final:public SLeafWidget {
public:
    SLATE_BEGIN_ARGS(SRack351){}
        SLATE_ARGUMENT(TSharedPtr<FHaulLens252>,Lens)
        SLATE_ARGUMENT(int32,LayoutCode)
        SLATE_ARGUMENT(int32,Place)
        SLATE_ARGUMENT(bool,Deck)
    SLATE_END_ARGS()
    void Construct(const FArguments& a){
        Lens=a._Lens;LayoutCode=a._LayoutCode;Place=a._Place;Deck=a._Deck;
        SetVisibility(EVisibility::HitTestInvisible);
    }
    virtual FVector2D ComputeDesiredSize(float)const override{return Deck?FVector2D(216.,112.):FVector2D(455.,178.);}
    virtual void Tick(const FGeometry&,const double,const float)override{
        if(Lens&&Lens->Ready351!=LayoutCode){
            Lens->Print351(LayoutCode);
            if(Lens->Ready351==LayoutCode)Invalidate(EInvalidateWidgetReason::Paint);
        }
    }
    virtual int32 OnPaint(const FPaintArgs&,const FGeometry& g,const FSlateRect&,
        FSlateWindowElementList& out,int32 z,const FWidgetStyle& skin,bool)const override{
        if(!Lens||Lens->Ready351!=LayoutCode||Place<0||Place>2)return z;
        const auto dye=skin.GetColorAndOpacityTint();
        const auto& ink=Deck?Lens->Deck351.Paint:Lens->Face351.Paint;
        WFOrbitalPrint::Layer(g,out,z,ink,1,1,0.f,1.f,[dye](float,float){return dye;});
        const FVector2f size(g.GetLocalSize());
        const auto uv=Deck?Lens->Locator351:Lens->Targets351[Place];
        const FVector2f centre(float(uv.X)*size.X,float(uv.Y)*size.Y);
        const float rx=Deck?12.f:size.X*.155f,ry=Deck?10.f:size.Y*.433f,k=Deck?7.f:13.f;
        for(int dx:{-1,1})for(int dy:{-1,1}){
            const auto edge=centre+FVector2f(dx*rx,dy*ry);
            TArray<FVector2f> path={edge-FVector2f(dx*k,0.f),edge,edge-FVector2f(0.f,dy*k)};
            FSlateDrawElement::MakeLines(out,z+1,g.ToPaintGeometry(),path,ESlateDrawEffect::None,
                FLinearColor(0,0,0,.9f)*dye,true,5.f);
            FSlateDrawElement::MakeLines(out,z+2,g.ToPaintGeometry(),path,ESlateDrawEffect::None,
                WFBenchColor::Amber*dye,true,2.7f);
        }
        return z+2;
    }
private:
    TSharedPtr<FHaulLens252> Lens;
    int32 LayoutCode=-1,Place=0;
    bool Deck=false;
};
