// A large focusing aperture. Each facet samples a broad arc and a narrow
// secondary reflection from the cold side of the sky. The outgoing direction
// is in the facet's tangent space. It therefore follows the relative heading
// and correctly holds still when the camera only turns about the eye.
[branch] if (ReturnLight.x < -1.5) {
    const float facing=step(-4.5,ReturnLight.x);
    float2 xy=ReturnLight+float2(lerp(6.,3.,facing),0.);
    float3 peak=float3(xy,(2.*facing-1.)*sqrt(saturate(1.-dot(xy,xy))));
    float3 look=normalize(mul(Parameters.TangentToWorld,Parameters.CameraVector));
    float energy=saturate(dot(peak,look));
    float cosV=saturate(abs(look.z));
    float rib=.5+.5*cos(6.28318*(.0042*LimitsCm.y+.0026*LimitsCm.x));
    float3 slope=normalize(float3(peak.x+.087,peak.y-.107,peak.z+.09));
    float secondary=saturate(dot(look,slope));
    float polishing=.62+.34*rib;
    float3 field=float3(.07,.095,.13)+float3(.12,.208,.295)*pow(energy,4.);
    field+=float3(.28,.4,.51)*pow(energy,37.)*polishing;
    field+=float3(.61,.67,.742)*pow(energy,189.)*polishing;
    field+=float3(.22,.153,.103)*pow(secondary,113.)*rib;
    field+=float3(.179,.215,.238)*pow(1.-cosV,3.);
    return field*(.37+Finish.rgb*1.13)*lerp(.37,1.,Pool.r);
}
