"""The live typographic scale is shared by HUD, workbench and physical screens.
The existing HarmonyOS SC family includes the full live Chinese vocabulary and
tabular 0-9 at each weight. Barlow is reserved for fixed Latin callouts.
"""
def apply(read,write,unit,patch,version):
    def edit(name,*pairs):
        s=read('Wayfarer'+name)
        for a,b in pairs:s=patch(s,a,b)
        write('Wayfarer'+name,s)
    edit('ClientHUD.cpp',
        ('Info.TypefaceFontName=Height>=25?TEXT("Bold"):TEXT("Regular");',
         'Info.TypefaceFontName=Height>=23?TEXT("Bold"):TEXT("Medium");Info.LetterSpacing=Height>=23?18:6;'),
        ('Info.TypefaceFontName=Size>=26?TEXT("Bold"):Size>=18?TEXT("Medium"):TEXT("Regular");return Info;',
         'Info.TypefaceFontName=Size>=24?TEXT("Bold"):Size>=15?TEXT("Medium"):TEXT("Regular");Info.LetterSpacing=Size>=24?26:5;return Info;'))
    edit('Title316.inl',
        ('auto Face=Style(Size);Face.LetterSpacing=Track;return Face;',
         'auto Face=Style(Size);Face.TypefaceFontName=Size>=34?TEXT("Bold"):TEXT("Medium");Face.LetterSpacing=Track;return Face;'),
        ('TEXT("逐光"),65,142,','TEXT("逐光"),65,92,'),
        ('TEXT("边境航线"),22,410,','TEXT("边境航线"),23,298,'))
    edit('Workbench298.inl',
        ('if(Digits){\n        const FString Path=FPaths::ProjectContentDir()',
         '''if(Digits&&Text.IsNumeric()){
        Face.TypefaceFontName=TEXT("Bold");
        Face.LetterSpacing=21;
    }else if(Digits&&FCString::IsPureAnsi(*Text)){
        const FString Path=FPaths::ProjectContentDir()'''),
        ('const FSlateFontInfo FaceInfo=Numeric&&FCString::IsPureAnsi(*Value)&&FPaths::FileExists(Face)?FSlateFontInfo(Face,26):Style(22);',
         'const FSlateFontInfo FaceInfo=Numeric&&FCString::IsPureAnsi(*Value)&&!Value.IsNumeric()&&FPaths::FileExists(Face)?FSlateFontInfo(Face,26):Style(Numeric?24:22);'))
    edit('Instrument225.h',
        ('Info.TypefaceFontName=TEXT("Regular");',
         'Info.TypefaceFontName=Size>=38?TEXT("Bold"):TEXT("Medium");Info.LetterSpacing=Size>=38?17:3;'))
    edit('CabinPresentation.cpp',
        ('FSlateFontInfo Info(Typeface,Pt);Info.TypefaceFontName=TEXT("Regular");',
         'FSlateFontInfo Info(Typeface,Pt);Info.TypefaceFontName=Pt>=42?TEXT("Bold"):TEXT("Medium");Info.LetterSpacing=7;'),
        ('FSlateFontInfo Info(Font,48);Info.TypefaceFontName=TEXT("Regular");',
         'FSlateFontInfo Info(Font,48);Info.TypefaceFontName=TEXT("Medium");Info.LetterSpacing=16;'))
    edit('CargoLabelPresentation.inl',
        ('Title.TypefaceFontName=Count.TypefaceFontName=TEXT("Medium");',
         'Title.TypefaceFontName=TEXT("Medium");Count.TypefaceFontName=TEXT("Bold");Title.LetterSpacing=18;'))
