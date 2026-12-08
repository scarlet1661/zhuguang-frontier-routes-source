extends RefCounted
## Shared finishes, in metres: painted panels, brushed hardware, textile and non-slip deck.
## Wear is sparse and edge-biased; surface scale does not grow with furniture dimensions.
const SURFACE = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 tint : source_color;
uniform int family = 0;
uniform float base_roughness = 0.55;
uniform float metalness = 0.0;
uniform float broad_variation = 0.06;
uniform float rough_variation = 0.19;
uniform float paint_bump = 0.00016;
uniform float stain_strength = 0.055;
uniform sampler2D detail_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fabric_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D blanket_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool patterned = false;
instance uniform vec3 bounds_min = vec3(-1.0);
instance uniform vec3 bounds_max = vec3(1.0);
instance uniform float part_seed = 0.0;
varying vec3 local_p;
varying vec3 local_n;
float hash21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise2(vec2 p){vec2 i=floor(p);vec2 f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);}
void vertex(){local_p=VERTEX;local_n=NORMAL;}
void fragment(){
 vec3 n=abs(normalize(local_n));
 vec2 uv=local_p.xz;
 vec3 d=max(min(local_p-bounds_min,bounds_max-local_p),vec3(0.0));
 float edge=min(d.x,d.z);
 if(n.x>n.y && n.x>n.z){uv=local_p.zy;edge=min(d.y,d.z);}
 else if(n.z>n.y){uv=local_p.xy;edge=min(d.x,d.y);}
 uv+=vec2(part_seed,part_seed*.37);
 float broad=noise2(uv*3.2);
 float micro=texture(detail_map,uv*2.1).r;
 float grain=texture(detail_map,uv*vec2(.45,15.0)).r;
 float height=0.0;
 ALBEDO=tint.rgb*(1.0-broad_variation*.5+broad_variation*broad);
 METALLIC=metalness;
 ROUGHNESS=clamp(base_roughness+(micro-.5)*rough_variation,.18,.98);
 SPECULAR=.4;
 if(family==0){
  float chipped=(1.0-smoothstep(.001,.008,edge))*smoothstep(.72,.91,noise2(uv*95.0));
  float scuffed=(1.0-smoothstep(.005,.045,edge))*smoothstep(.55,.8,noise2(uv*31.0));
  ALBEDO=mix(ALBEDO,vec3(.23,.25,.26),chipped*.46);
  ALBEDO*=1.0-stain_strength*smoothstep(.56,.83,noise2(uv*9.0));
  METALLIC=mix(0.0,.85,chipped);
  ROUGHNESS=clamp(ROUGHNESS-scuffed*.12+(.5-broad)*.06,.33,.82);
  height=(micro-.5)*paint_bump;
 }else if(family==1){
  ALBEDO*=.94+.12*grain;
  ROUGHNESS=clamp(base_roughness+(grain-.5)*.23+(micro-.5)*.10,.35,.65);
  height=(grain-.5)*.00010;
 }else if(family==2){
  float weave=texture(fabric_map,uv*2.4).r;
  ALBEDO*=.85+.24*weave;
  if(patterned){ALBEDO*=texture(blanket_map,UV*.75).rgb*1.2;}
  ROUGHNESS=.88+.10*weave;
  METALLIC=0.0;
  SPECULAR=.18;
  height=(weave-.5)*.00055;
 }else if(family==3){
  vec2 grid=abs(fract(uv*18.0)-.5);
  float diamond=grid.x+grid.y;
  float aa=max(fwidth(diamond),.025);
  float tread=1.0-smoothstep(.045,.045+aa,abs(diamond-.32));
  ALBEDO*=.87+.16*tread;
  ROUGHNESS=.79+.10*micro;
  height=tread*.00065;
 }else{
  ROUGHNESS=.88;
  SPECULAR=.23;
  height=(micro-.5)*.00009;
 }
 // Derivative bump in view space stays correct on differently oriented metal panels.
 vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
 vec3 r1=cross(dy,NORMAL),r2=cross(NORMAL,dx);
 float det=dot(dx,r1);
 if(abs(det)>.0000001){NORMAL=normalize(NORMAL-(r1*dFdx(height)+r2*dFdy(height))/det);}
}
"""

static func tag(s: Node3D) -> void:
	for key in s.materials:
		if s.materials[key] is StandardMaterial3D: s.materials[key].set_meta("finish_key",key)

static func code() -> String:
	return SURFACE.replace("instance uniform","uniform") if RenderingServer.get_current_rendering_method()=="gl_compatibility" else SURFACE

static func configure(item: MeshInstance3D) -> void:
	if not item.material_override is ShaderMaterial or not item.material_override.has_meta("surface_finish"): return
	var bounds: AABB=item.mesh.get_aabb()
	var p: Vector3=bounds.get_center()+item.position
	var seed: float=fposmod(p.dot(Vector3(2.13,1.71,3.17)),19.0)
	if RenderingServer.get_current_rendering_method()=="gl_compatibility":
		# GLES has a small instance uniform buffer; ordinary material uniforms avoid overflow.
		var material: ShaderMaterial=item.material_override.duplicate()
		material.set_shader_parameter("bounds_min",bounds.position)
		material.set_shader_parameter("bounds_max",bounds.end)
		material.set_shader_parameter("part_seed",seed)
		item.material_override=material
	else:
		item.set_instance_shader_parameter("bounds_min",bounds.position)
		item.set_instance_shader_parameter("bounds_max",bounds.end)
		item.set_instance_shader_parameter("part_seed",seed)

static func walk(node: Node, replacement: Dictionary) -> void:
	if node is MeshInstance3D:
		var old: Material=node.material_override
		if old is StandardMaterial3D and old.has_meta("finish_key"):
			var key: String=old.get_meta("finish_key")
			if replacement.has(key):
				var chosen: ShaderMaterial=replacement[key]
				# Hull liners and open cloth sheets were intentionally visible from both sides.
				if old.cull_mode==BaseMaterial3D.CULL_DISABLED:
					var double_key: String=key+"/two_sided"
					if not replacement.has(double_key):
						var copy: ShaderMaterial=chosen.duplicate()
						var double_shader:=Shader.new()
						double_shader.code=code().replace("render_mode diffuse_burley, specular_schlick_ggx;","render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;")
						copy.shader=double_shader
						replacement[double_key]=copy
					chosen=replacement[double_key]
				node.material_override=chosen
				configure(node)
	for child in node.get_children(): walk(child,replacement)

static func apply(s: Node3D) -> void:
	var shader:=Shader.new()
	shader.code=code()
	var fabric_shader:=Shader.new()
	fabric_shader.code=code().replace("render_mode diffuse_burley, specular_schlick_ggx;","render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;")
	var replacements: Dictionary={}
	var raw: Array=["port_metal","cabin_edge","service_metal","trim","copper","ship_metal"]
	var fabric: Array=["cloth","cushion","blanket","felt","cabin_pad","cabin_fabric","cabin_curtain","cargo_webbing"]
	var rubber: Array=["seal","cabin_seal","cabin_insert","recess"]
	var paints: Array=["port_deck","port_shell","port_panel","port_dark","port_mark","hull","white","wall","navy","dark","ochre","warm","floor","cabin_slate","cabin_ivory","cabin_top","cabin_accent","cabin_panel","cabin_ceramic","coolant_pipe"]
	var colors: Dictionary={"cabin_slate":"3e505a","cabin_panel":"52626b","cabin_ivory":"aaada3","cabin_top":"77796e","cabin_edge":"969c9d","service_metal":"a0a5a3","cabin_accent":"926a39","rubber":"363e40","navy":"35444e","dark":"293238","trim":"828c90"}
	var detail: Texture2D=s.materials.navy.roughness_texture
	var weave: Texture2D=s.materials.cushion.roughness_texture
	var pattern: Texture2D=s.materials.blanket.albedo_texture
	for key in s.materials:
		if not (key in raw or key in fabric or key in rubber or key in paints or key=="rubber"): continue
		var source: StandardMaterial3D=s.materials[key]
		var family:=1 if key in raw else 2 if key in fabric else 3 if key=="rubber" else 4 if key in rubber else 0
		var m:=ShaderMaterial.new()
		m.shader=fabric_shader if family==2 else shader
		m.set_meta("surface_finish",true)
		m.set_shader_parameter("tint",Color(colors[key]) if colors.has(key) else source.albedo_color)
		m.set_shader_parameter("family",family)
		m.set_shader_parameter("base_roughness",.46 if family==1 else .55)
		m.set_shader_parameter("metalness",.9 if family==1 else 0.0)
		m.set_shader_parameter("detail_map",detail)
		m.set_shader_parameter("fabric_map",weave)
		m.set_shader_parameter("blanket_map",pattern)
		m.set_shader_parameter("patterned",key=="blanket")
		replacements[key]=m
	walk(s,replacements)
	for key in replacements:
		if not key.ends_with("/two_sided"): s.materials[key]=replacements[key]
	# Fixtures remain emissive, but avoid white clipping and glowing safety paint.
	for key in ["light","warm_light","cyan"]: s.materials[key].emission_energy_multiplier*=.5
	s.materials.amber.emission_energy_multiplier=.04
	s.materials.screen.metallic=0.0
	s.materials.screen.roughness=.82
	s.materials.screen.metallic_specular=.12
	lighting(s)

static func environment(s: Node3D) -> void:
	for child in s.get_children():
		if child is WorldEnvironment:
			var env: Environment=child.environment
			env.tonemap_mode=Environment.TONE_MAPPER_ACES
			env.ambient_light_energy=.34
			env.ambient_light_color=Color("bbc3c6")
			env.ssao_radius=.38
			env.ssao_intensity=1.1
			env.ssil_intensity=1.0
			env.glow_intensity=.09
			env.glow_bloom=0.0
		elif child is DirectionalLight3D:
			child.light_cull_mask=2

static func lighting(s: Node3D) -> void:
	environment(s)
	for lamp in s.room_lights:
		lamp.light_cull_mask=1
		if lamp is SpotLight3D:
			lamp.light_energy*=.70
			lamp.light_specular=.7
			lamp.shadow_normal_bias=.4
		elif lamp is OmniLight3D:
			lamp.light_specular=.45
			if lamp.light_energy>=.48:
				lamp.shadow_enabled=true
				lamp.shadow_bias=.025
				lamp.omni_shadow_mode=OmniLight3D.SHADOW_CUBE
				lamp.light_size=.22
	s.point_light(Vector3(0,2.22,-5.4),Color("bfcbd0"),.52,3.8)
	s.room_lights.back().light_cull_mask=1
	s.room_lights.back().light_specular=.25
	# Bounded local reflections give exposed metal something other than black space to reflect.
	for entry in [["Cockpit",Vector3(0,1.3,-6.6),Vector3(4.5,2.5,4.8)],["Habitat",Vector3(0,1.4,-1.1),Vector3(6.4,2.8,6.2)],["Cargo",Vector3(0,1.4,4.65),Vector3(6.4,2.8,5.2)],["Service",Vector3(0,1.4,8.55),Vector3(6.4,2.8,2.45)]]:
		var probe:=ReflectionProbe.new()
		probe.name="Reflection_"+entry[0]
		probe.position=entry[1]
		probe.size=entry[2]
		probe.interior=true
		probe.box_projection=true
		probe.enable_shadows=true
		probe.cull_mask=1
		probe.max_distance=12.0
		probe.intensity=.55
		probe.update_mode=ReflectionProbe.UPDATE_ONCE
		s.add_child(probe)
