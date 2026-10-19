extends RefCounted
## Scoped finish pass: reuse the installed panels, furniture and collision geometry.
const Finish = preload("res://src/ship_finish.gd")
const DECK = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform sampler2D detail_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 floor_origin;
uniform vec4 tint : source_color = vec4(0.255,0.298,0.314,1.0);
varying vec3 p;
void vertex(){p=VERTEX+floor_origin;}
void fragment(){
 float micro=texture(detail_map,p.xz*6.0).r;
 float broad=texture(detail_map,p.xz*.29).r;
 float path=1.0-smoothstep(.38,1.4,abs(p.z+.05));
 path=max(path*.75,1.0-smoothstep(.35,1.25,abs(p.x)));
 float traffic=path*smoothstep(.27,.73,broad);
 ALBEDO=tint.rgb*(.95+.10*micro+.025*traffic);
 ROUGHNESS=clamp(.85+(micro-.5)*.08-traffic*.055,.75,.92);
 METALLIC=0.0;SPECULAR=.24;
 float height=(micro-.5)*.00022;
 vec3 dx=dFdx(VERTEX),dy=dFdy(VERTEX);
 vec3 r1=cross(dy,NORMAL),r2=cross(NORMAL,dx);
 float det=dot(dx,r1);
 if(abs(det)>.0000001){NORMAL=normalize(NORMAL-(r1*dFdx(height)+r2*dFdy(height))/det);}
}
"""

static func coating(source: ShaderMaterial,color: String,roughness: float) -> ShaderMaterial:
	var result: ShaderMaterial=source.duplicate()
	result.set_shader_parameter("tint",Color(color))
	result.set_shader_parameter("base_roughness",roughness)
	result.set_shader_parameter("rough_variation",.10)
	result.set_shader_parameter("broad_variation",.03)
	result.set_shader_parameter("stain_strength",.035)
	result.set_shader_parameter("paint_bump",.00006)
	return result

static func assign(mesh: MeshInstance3D,material: ShaderMaterial) -> void:
	mesh.material_override=material
	Finish.configure(mesh)

static func apply(s: Node3D) -> void:
	var paint: ShaderMaterial=coating(s.materials.cabin_slate,"47575e",.68)
	var ivory: ShaderMaterial=coating(s.materials.cabin_ivory,"9ca69f",.73)
	var steel: ShaderMaterial=coating(s.materials.cabin_edge,"858e8c",.59)
	steel.set_shader_parameter("metalness",.8)
	var top: ShaderMaterial=coating(s.materials.cabin_top,"636f6d",.72)
	var replacements: Dictionary={s.materials.cabin_slate:paint,s.materials.cabin_panel:paint,s.materials.cabin_ivory:ivory,s.materials.cabin_ceramic:ivory,s.materials.cabin_edge:steel,s.materials.cabin_top:top}
	var deck_shader:=Shader.new();deck_shader.code=DECK
	for mesh in s.find_children("*","MeshInstance3D",true,false):
		var center: Vector3=s.global_transform.affine_inverse()*(mesh.global_transform*mesh.mesh.get_aabb().get_center())
		if center.z< -4.1 or center.z>2.0 or abs(center.x)>3.4: continue
		if replacements.has(mesh.material_override): assign(mesh,replacements[mesh.material_override])
		if mesh.get_parent()==s and mesh.material_override==s.materials.rubber and abs(center.y-.004)<.02:
			var deck:=ShaderMaterial.new();deck.shader=deck_shader
			deck.set_shader_parameter("floor_origin",mesh.position)
			deck.set_shader_parameter("detail_map",s.materials.rubber.get_shader_parameter("detail_map"))
			mesh.material_override=deck;mesh.set_meta("entry_deck",true)
		# Neutral diffusers belong to the circulation zone; task lights stay warm.
		if center.y>2.6 and mesh.material_override in [s.materials.warm_light,s.materials.cyan]:
			var diffuser: StandardMaterial3D=mesh.material_override.duplicate()
			diffuser.albedo_color=Color("d4dad5");diffuser.emission=Color("dfe2d6")
			diffuser.emission_energy_multiplier=.45;mesh.material_override=diffuser
	for leaf in s.doors[1].panels:
		for child in leaf.get_children():
			if child is MeshInstance3D and child.get_child_count()>0 and not child.has_meta("airlock_overlap"):
				assign(child,paint)
	var liner: ShaderMaterial=paint.duplicate()
	var liner_shader:=Shader.new()
	liner_shader.code=Finish.code().replace("render_mode diffuse_burley, specular_schlick_ggx;","render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;")
	liner.shader=liner_shader
	for child in s.get_children():
		if child is MeshInstance3D and (str(child.name).begins_with("BoardingJamb") or str(child.name).begins_with("BoardingReturn") or child.name=="BoardingThreshold"):
			assign(child,liner)
	for lamp in s.room_lights:
		if lamp is SpotLight3D and lamp.position.z>=-4.1 and lamp.position.z<2.0:
			lamp.light_color=Color("e4ded1");lamp.light_energy=1.05;lamp.light_specular=.35
		elif lamp.position.distance_to(Vector3(-1.4,2.4,-1))<.1:
			lamp.light_color=Color("e4daca");lamp.light_energy=.65;lamp.light_specular=.25
		lamp.set_meta("normal_color",lamp.light_color)
	# A single recessed wash lights the closed inner door and threshold without filling the hull.
	var housing: MeshInstance3D=s.box(Vector3(2.53,2.62,0),Vector3(.18,.07,1.70),"cabin_slate",false)
	housing.name="EntryLightHousing";housing.layers=1;assign(housing,paint)
	var diffuser: MeshInstance3D=s.box(Vector3(2.53,2.579,0),Vector3(.10,.012,1.52),"warm_light",false)
	diffuser.layers=1
	var glow: StandardMaterial3D=s.materials.warm_light.duplicate()
	glow.albedo_color=Color("a7b2af");glow.emission=Color("e4ded1");glow.emission_energy_multiplier=.22
	diffuser.material_override=glow
	var wash:=SpotLight3D.new();wash.name="EntryWash";s.add_child(wash)
	wash.position=Vector3(2.50,2.53,0);wash.look_at(s.to_global(Vector3(3.35,1.0,0)))
	wash.light_color=Color("e4ded1");wash.light_energy=.85;wash.light_cull_mask=1
	wash.spot_range=3.8;wash.spot_angle=76;wash.light_specular=.25
	wash.shadow_enabled=true;wash.shadow_bias=.05;wash.shadow_normal_bias=.6;wash.light_size=.22
	wash.set_meta("normal_color",wash.light_color);s.room_lights.append(wash)
