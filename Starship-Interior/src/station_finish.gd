extends RefCounted
## Exterior-only industrial finishes. Dimensions remain in metres; no ship palette edits.
const SURFACE = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 tint : source_color;
uniform int family = 0;
uniform float base_roughness = .68;
uniform float metalness = 0.0;
uniform float broad_variation = .035;
uniform float stain_strength = .025;
uniform sampler2D detail_map : filter_linear_mipmap_anisotropic, repeat_enable;
instance uniform vec3 bounds_min = vec3(-1.0);
instance uniform vec3 bounds_max = vec3(1.0);
instance uniform float part_seed = 0.0;
varying vec3 local_p;
varying vec3 local_n;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
void vertex(){local_p=VERTEX;local_n=NORMAL;}
void fragment(){
 vec3 axis=abs(normalize(local_n));
 vec3 d=max(min(local_p-bounds_min,bounds_max-local_p),vec3(0.0));
 vec2 uv=local_p.xz;
 float edge=min(d.x,d.z);
 if(axis.x>axis.y && axis.x>axis.z){uv=local_p.zy;edge=min(d.y,d.z);}
 else if(axis.z>axis.y){uv=local_p.xy;edge=min(d.x,d.y);}
 uv+=vec2(part_seed,part_seed*.37);
 float broad=n(uv*.65),micro=texture(detail_map,uv*2.8).r;
 float brushed=texture(detail_map,uv*vec2(.7,38.0)).r;
 float height=0.0;
 ALBEDO=tint.rgb*(1.0+broad_variation*(broad-.5));
 METALLIC=metalness;
 ROUGHNESS=clamp(base_roughness+(micro-.5)*.09,.25,.96);
 SPECULAR=.32;
 if(family==0){
  // Thin enamel: sparse exposed edge, subtle grime; broad faces remain quiet.
  float chip=(1.0-smoothstep(.001,.009,edge))*smoothstep(.66,.88,n(uv*84.0));
  float dirt=stain_strength*smoothstep(.50,.85,n(uv*vec2(2.0,.6)));
  ALBEDO*=1.0-dirt;
  ALBEDO=mix(ALBEDO,vec3(.26,.28,.27),chip*.6);
  METALLIC=mix(0.0,.85,chip);
  ROUGHNESS=mix(ROUGHNESS,.48,chip);
  height=(micro-.5)*.000035;
 }else if(family==1){
  // Brushed steel: directional microfinish, neutral conductor and broad reflections.
  ALBEDO*=.94+.12*brushed;
  ROUGHNESS=clamp(base_roughness+(brushed-.5)*.16,.28,.68);
  height=(brushed-.5)*.00008;
 }else if(family==3){
  // Mineral anti-slip coating, not an oversized repeating diamond pattern.
  METALLIC=0.0;
  ROUGHNESS=.84+.09*micro;SPECULAR=.22;
  ALBEDO*=.96+.08*micro;
  height=(micro-.5)*.00016;
 }else{
  METALLIC=0.0;ROUGHNESS=.90;SPECULAR=.20;
  height=(micro-.5)*.00007;
 }
 vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
 vec3 r1=cross(dy,NORMAL),r2=cross(NORMAL,dx);
 float det=dot(dx,r1);
 if(abs(det)>.0000001){NORMAL=normalize(NORMAL-(r1*dFdx(height)+r2*dFdy(height))/det);}
}
"""

static func palette(ship: Node3D) -> void:
	var shader:=Shader.new()
	shader.code=SURFACE.replace("instance uniform","uniform") if RenderingServer.get_current_rendering_method()=="gl_compatibility" else SURFACE
	# Key, sRGB paint/metal colour, family, roughness, metallic.
	for entry in [
		["station_ivory","999b8f",0,.71,0.0],
		["station_slate","60675f",0,.70,0.0],
		["station_dark","303632",0,.76,0.0],
		["station_mark","a48a52",0,.67,0.0],
		["station_enamel","737e78",0,.48,0.0],
		["station_steel","a3aaa8",1,.52,.80],
		["station_rubber","252a28",4,.90,0.0],
		["station_hose","82714c",4,.90,0.0],
		["station_deck","4d534d",3,.88,0.0]]:
		var m:=ShaderMaterial.new();m.shader=shader;m.set_meta("surface_finish",true)
		m.set_shader_parameter("tint",Color(entry[1]));m.set_shader_parameter("family",entry[2])
		m.set_shader_parameter("base_roughness",entry[3]);m.set_shader_parameter("metalness",entry[4])
		m.set_shader_parameter("detail_map",ship.materials.navy.roughness_texture)
		ship.materials[entry[0]]=m

static func reflections(parent: Node3D) -> void:
	# One bounded capture per berth; exclude interior geometry and do not recapture per frame.
	var probe:=ReflectionProbe.new();probe.name="BerthReflection"
	probe.position=Vector3(7,2,0);probe.size=Vector3(30,15,44)
	probe.interior=false;probe.box_projection=false;probe.enable_shadows=true
	# Layer 8 captures static port surfaces only: no frozen reflection of the departing ship.
	# Capture mask is separate from the receiver mask; never illuminate ship-interior layer 1.
	probe.cull_mask=8;probe.reflection_mask=2;probe.max_distance=100.0;probe.intensity=.65
	probe.update_mode=ReflectionProbe.UPDATE_ONCE
	parent.add_child(probe)
