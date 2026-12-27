// The keyboard cursor belongs to the live Slate control, not its selected item.
class SQuayButton333 final : public SButton {
public:
    virtual int32 OnPaint(const FPaintArgs& Args,const FGeometry& Geo,const FSlateRect& Clip,
                           FSlateWindowElementList& List,int32 Layer,const FWidgetStyle& CueStyle333,
                           bool Enabled)const override{
        const int32 end=SButton::OnPaint(Args,Geo,Clip,List,Layer,CueStyle333,Enabled);
        const auto cause=HasUserFocus(0);
        if(!cause.IsSet()||cause.GetValue()==EFocusCause::Mouse||!IsEnabled()||!Enabled)return end;
        const FVector2f sz(Geo.GetLocalSize());
        if(sz.X<16||sz.Y<16)return end;
        const float len=FMath::Min(13.f,.25f*FMath::Min(sz.X,sz.Y));
        for(int a=0;a<2;++a)for(int b=0;b<2;++b){
            const float x=a?sz.X-3.f:3.f,y=b?sz.Y-3.f:3.f;
            const TArray<FVector2f> edge={{x+(a?-len:len),y},{x,y},{x,y+(b?-len:len)}};
            FSlateDrawElement::MakeLines(List,end+1,Geo.ToPaintGeometry(),edge,ESlateDrawEffect::None,FLinearColor::Black,true,6.f);
            FSlateDrawElement::MakeLines(List,end+2,Geo.ToPaintGeometry(),edge,ESlateDrawEffect::None,CueStyle333.GetColorAndOpacityTint(),true,3.f);
        }
        return end+2;
    }
};
