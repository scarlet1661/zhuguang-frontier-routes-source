"""Stone Ridge only. Embedding the survey preserves both original pad socket sets."""


def install(change, read, unit):
    build = '    void build(bool mine){'
    solid = '    template<class F>static void solid(bool mine,F emit){'
    mine = 'auto* Mine=SurfaceRoots.FindChecked(Ports[1]).Get();'
    change('HangarSigns.cpp',
           (build, '    '+unit('ridge409.inl')+build+'\n        if(mine){ridgeDeck();ridgeGallery();}'),
           (solid, solid+'\n        if(mine)ridgeBodies(emit);'),
           ('tube(Edge,start+Z*h,end+Z*h,r);',
            'tube(mine?(h>1.5?Porcelain:(h>1.?Mark:Edge)):Edge,start+Z*h,end+Z*h,r);'))
    change('SurfaceArt.cpp', (mine, mine+'\n        '+unit('ridge_lights409.inl')))
