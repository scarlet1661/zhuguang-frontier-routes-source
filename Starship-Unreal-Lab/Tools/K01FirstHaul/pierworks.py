"""Cut the old repetitive forward windows out between frames 18 and 36.
The same pressure wall now carries the port's real industry behind each sill."""
def install(read,write,unit,patch,version):
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'static bool outfit(AWayfarerWorld& Owner,',
            unit('portside.inl')+'\nstatic bool outfit(AWayfarerWorld& Owner,')
    s=patch(s,'if(i==2&&s>0.)return;', 'if(i>0&&s>0.)return;')
    s=patch(s,'bayFront.equip();','''bayFront.equip();
        PierWorks baySide(Workcell,s,zone);
        baySide.refit();''')
    s=patch(s,'for(int branch:{-1,1}){\n            auto* Pool=NewObject<USpotLightComponent>(&Owner);',
        '''for(double location:{bayFront.Orgin-2.036,bayFront.Orgin+2.036,22.971,26.971,31.971}){
            auto* Pool=NewObject<USpotLightComponent>(&Owner);''')
    s=patch(s,'bayFront.Orgin+branch*2.036,3.024,9.915','location,3.465,9.823')
    s=patch(s,'bayFront.Orgin+branch*1.375,1.691,3.82','location-.49,1.751,3.963')
    s=patch(s,'heat?609.f:bay?782.f:518.f','heat?760.f:bay?857.f:608.f')
    # Maintain service lighting in the uncommissioned bay, not full darkness.
    s=patch(s,'Running?518.f:Connect?337.f:9.f','Running?608.f:Connect?431.f:231.f')
    s=patch(s,'FLinearColor(.007f,.021f,.041f)','FLinearColor(.105f,.174f,.245f)')
    s=patch(s,'Connect?FLinearColor(1.f,.412f,.173f):FLinearColor(.886f,1.f,.728f)',
                'Connect?FLinearColor(1.f,.412f,.173f):Running?FLinearColor(.886f,1.f,.728f):FLinearColor(.678f,.764f,1.f)')
    # Rear service edge of the unlit mount must be readable in the visor.
    s=patch(s,'Cell[Mark]=gloss({.843f','''Cell[Lamp]=gloss({.575f,.824f,.937f},.275f,.19f,{.428f,1.594f,2.214f});
            Cell[Mark]=gloss({.843f''')
    write(f,s)
