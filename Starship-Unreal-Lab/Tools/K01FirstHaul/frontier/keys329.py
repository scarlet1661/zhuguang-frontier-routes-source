"""Local physical keys and player prompts, a single table across the client."""
API='''namespace WFKeys329 {
FString Display(const FString&);
FString Cap(const FString&);
FString Bound(int32);
FString Title(int32);
FKey Logical(FKey);
bool InvalidLayout();
bool Set(int32,FKey,FString&);
}
'''
def install(change,read,unit):
    pivot='#include "WayfarerCharacter.h"'
    s=read('WayfarerCharacter.cpp')
    first=s.index('    Input->BindKey(EKeys::F,IE_Pressed')
    last=s.index('    Input->BindKey(EKeys::Tab,IE_Pressed',first)
    assert s[first:last].count('BindKey(')==6
    old='void AWayfarerCharacter::WorkbenchKey(FKey Key){RouteWorkbenchKey(Key);}'
    change('Character.cpp',
        (pivot,pivot+'\n'+unit('keys329.inl')),
        (s[first:last],'''    for(const FKey& Button329:WFKeys329::Candidates())
        Input->BindKey(Button329,IE_Pressed,this,&AWayfarerCharacter::WorkbenchKey);
    for(const FKey Key:{EKeys::Up,EKeys::Down,EKeys::Left,EKeys::Right,EKeys::Enter,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five})
        Input->BindKey(Key,IE_Pressed,this,&AWayfarerCharacter::WorkbenchKey);
'''),
        *[(f'    Input->BindKey(EKeys::{key},IE_Pressed,this,&AWayfarerCharacter::{op});\n','')
          for key,op in [('J','Journal'),('M','DeckMap'),('V','ToggleView'),('H','WorkbenchKey')]],
        (old,'''void AWayfarerCharacter::WorkbenchKey(FKey Physical){
    const FKey Action329=WFKeys329::Logical(Physical);
    if(!Action329.IsValid())return;
    if(Action329==EKeys::E)Interact();
    else if(Action329==EKeys::X)StopFlight();
    else if(Action329==EKeys::C||Action329==EKeys::R)Travel();
    else if(Action329==EKeys::F)ToggleTorch();
    else if(Action329==EKeys::M)DeckMap();
    else if(Action329==EKeys::J)Journal();
    else if(Action329==EKeys::V)ToggleView();
    else RouteWorkbenchKey(Action329);
}'''))
    # Keep the semantic IDs and text comparisons in the UI. Only change
    # keyboard event ingress and the final visible labels.
    change('Workbench298.inl',
           ('[SNew(STextBlock).Text(T(Key)).Font(Typeface)','[SNew(STextBlock).Text(FText::FromString(WFKeys329::Cap(Key))).Font(Typeface)'),
           ('const FKey key=evt.GetKey();','const FKey key=WFKeys329::Logical(evt.GetKey());'))
    pre='virtual FReply OnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event)override{'
    open_='''    if(Id==TEXT("credits")||Id==TEXT("settings")||Id==TEXT("more")||Id==TEXT("back")){'''
    motion='        Item(TEXT("motion"),Motion->Reduced?'
    reset='                Body->AddSlot().AutoHeight().Padding(0,5,0,9)[Button(TEXT("恢复视角默认值"),[this](){WFLook302::Edit(-1,0);Rebuild();})];'
    focus='if(TitlePendingFocus&&!WFEntry::IsCovering())FocusTitle();'
    change('ClientHUD.cpp',
        ('#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n'+API),
        ('FText T(const FString& Text){return FText::FromString(Text);}','FText T(const FString& Text){return FText::FromString(WFKeys329::Display(Text));}'),
        (pre,pre+'''
        if(EditKeys329(Event))return FReply::Handled();
        const auto Mapped329=WFKeys329::Logical(Event.GetKey());
        '''),
        ('const auto Key=Event.GetKey();','const auto Key=Mapped329;'),
        ('if(WorkbenchInput(Event.GetKey(),Event.IsRepeat()))','if(WorkbenchInput(Mapped329,Event.IsRepeat()))'),
        ('if(Event.GetKey()==EKeys::V&&Runtime.IsValid()', 'if(Mapped329==EKeys::V&&Runtime.IsValid()'),
        (focus,'''if(TakeFocus329&&BindingDesk329&&FSlateApplication::IsInitialized()){
            TakeFocus329=false;FSlateApplication::Get().SetUserFocus(0,AsShared(),EFocusCause::SetDirectly);
        }
        '''+focus),
        ('void SelectTitle(const FString& Id){',unit('keyMenu329.inl')+'\nvoid SelectTitle(const FString& Id){'),
        (open_,'''    if(TitleSettings&&Id==TEXT("controls")){ShowKeys329();return;}
'''+open_),
        (motion,'''        Item(TEXT("controls"),TEXT("按键设置"),2,531,611,247,60,19);
'''+motion),
        ('InfoText.Empty();Root->ClearChildren();','''InfoText.Empty();Root->ClearChildren();
        if(BindingDesk329){
            if(G.Paused&&!G.ReportOpen&&!Runtime->PursuitPractice.IsSet()){DrawKeys329();return;}
            BindingDesk329=false;WaitingKey329=false;TakeFocus329=false;
        }'''),
        (reset,'''                Body->AddSlot().AutoHeight().Padding(0,5,0,9)[SNew(SHorizontalBox)
                    +SHorizontalBox::Slot().FillWidth(1.f).Padding(0,0,4,0)[Button(TEXT("恢复视角默认值"),[this](){WFLook302::Edit(-1,0);Rebuild();})]
                    +SHorizontalBox::Slot().FillWidth(1.f).Padding(4,0,0,0)[Button(TEXT("按键设置"),[this](){ShowKeys329();})]];'''))
    # This private header has a single consumer, the cabin paint pass.
    # Expand from the current selection, never copy a second instrument model.
    panel=read('WayfarerInstrument225.h')
    prefix='auto Text=[&](double X,double Y,const FString& Value,int Size,'
    assert panel.startswith('#pragma once\n') and panel.count(prefix)==1
    instrument=panel.removeprefix('#pragma once\n').replace(prefix,prefix.replace('Value','Raw329'))
    i=instrument.index('{\n',instrument.index('auto Text=[&](double X,double Y,const FString& Raw329'))+2
    instrument=instrument[:i]+'            const FString Value=WFKeys329::Display(Raw329);\n'+instrument[i:]
    change('CabinPresentation.cpp',('#include "WayfarerInstrument225.h"','namespace WFKeys329 {FString Display(const FString&);}\n'+instrument))

def observer(hud,patch):
    # No game command, profile setter or UI bypass. Accept keyboard events
    # through the fixture's existing Slate and PlayerController path.
    edge='EKeys::Tab,EKeys::Enter,EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,EKeys::SpaceBar};'
    if 'void Feedback413()' in hud:
        # This branch runs only in the existing offscreen test observer.
        # Send F8 through the same input binding as the player. Enter a fixed
        # dummy note via Slate, never read OS input or clipboard.
        key='if(Op==TEXT("state"))FirstHaulAck=Op;'
        hud=patch(hud,key,key+'''
    if(Op==TEXT("state")&&Arg==TEXT("note413")&&Note413.IsValid()){
        Note413->SetText(FText::FromString(TEXT("左侧货箱边缘闪烁")));
    }''')
        if 'void CommitCut414(' in hud:
            from pathlib import Path
            capture=(Path(__file__).resolve().parent/'report_witness414.inl').read_text('utf-8-sig')
            hud=patch(hud,'    O::State(Packet);',capture+'\n    O::State(Packet);')
        edge413='EKeys::F8,'+edge
    else:edge413=edge
    return patch(hud,edge,'''EKeys::B,EKeys::F,EKeys::G,EKeys::I,EKeys::K,EKeys::L,EKeys::N,EKeys::O,EKeys::P,EKeys::Q,EKeys::T,EKeys::U,EKeys::Y,EKeys::Z,
            EKeys::F1,EKeys::F2,EKeys::F3,EKeys::F5,EKeys::F6,EKeys::F7,
            '''+edge413)
