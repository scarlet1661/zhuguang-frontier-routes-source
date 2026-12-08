extends RefCounted
## Installed cockpit surfaces share the hull/entry palette, with a darker glare zone.
const Entry=preload("res://src/entry_transition.gd")

static func deck_code() -> String:
	# Coordinates stay in ship metres so the wear field continues across every tile.
	return Entry.DECK.replace("float traffic=path*smoothstep(.27,.73,broad);", """
 float heels=1.0-smoothstep(.18,.62,length((p.xz-vec2(0.0,-7.88))*vec2(1.2,1.0)));
 float aisle=(1.0-smoothstep(.38,1.1,abs(p.x)))*smoothstep(-7.0,-6.0,p.z);
 float traffic=max(heels*.8,aisle*.65)*smoothstep(.27,.73,broad);
""")

static func apply(s: Node3D) -> void:
	var paint:=Entry.coating(s.materials.cabin_slate,"47575e",.68)
	var lining:=Entry.coating(s.materials.cabin_panel,"526167",.70)
	var ivory:=Entry.coating(s.materials.cabin_ivory,"9ca69f",.73)
	var steel:=Entry.coating(s.materials.cabin_edge,"858e8c",.59)
	steel.set_shader_parameter("metalness",.8)
	var surround:=Entry.coating(s.materials.cabin_slate,"405056",.72)
	# Family 4 retains the shared shader's fixed .88 non-metallic rubber finish.
	var graphite:=Entry.coating(s.materials.cabin_insert,"29383c",.88)
	var fabric: ShaderMaterial=s.materials.cabin_pad.duplicate()
	var fabric_shader:=Shader.new()
	fabric_shader.code=fabric.shader.code.replace("uv*2.4","uv*4.8").replace(".85+.24*weave",".94+.09*weave").replace("(weave-.5)*.00055","(weave-.5)*.00018")
	fabric.shader=fabric_shader;fabric.set_shader_parameter("tint",Color("465653"))
	var webbing: ShaderMaterial=fabric.duplicate();webbing.set_shader_parameter("tint",Color("82734f"))
	var seat_seam: StandardMaterial3D=s.materials.stitch.duplicate()
	seat_seam.albedo_color=Color("6c7873");seat_seam.metallic=0.0;seat_seam.roughness=.95
	var replacements: Dictionary={s.materials.cabin_slate:paint,s.materials.cabin_panel:lining,s.materials.cabin_ivory:ivory,s.materials.cabin_edge:steel,s.materials.cabin_insert:graphite}
	var deck_shader:=Shader.new();deck_shader.code=deck_code()
	for mesh in s.find_children("*","MeshInstance3D",true,false):
		if not (mesh.layers & 1) or mesh.get_parent().get_meta("integrated_shell",false):continue
		var center: Vector3=s.global_transform.affine_inverse()*(mesh.global_transform*mesh.mesh.get_aabb().get_center())
		if (center.z< -9.15 or center.z>=-4.3 or absf(center.x)>2.4) and not mesh.get_meta("cockpit_door",false):continue
		var original: Material=mesh.material_override
		if mesh.has_meta("seat_surface"):
			var seat_material: ShaderMaterial={"fabric":fabric,"rubber":graphite,"webbing":webbing}[mesh.get_meta("seat_surface")]
			Entry.assign(mesh,seat_material)
			mesh.set_meta("seat_finish",true)
		if original==s.materials.stitch and absf(center.x)<.6 and center.z> -7.7 and center.z< -6.6:
			mesh.material_override=seat_seam
		if replacements.has(original):
			var material: ShaderMaterial=replacements[original]
			# Screen enclosure paint belongs to the window return, not polished controls.
			if mesh.get_meta("instrument_surround",false):material=surround
			Entry.assign(mesh,material)
			mesh.set_meta("cockpit_finish",true)
		if mesh.get_parent()==s and original==s.materials.rubber and absf(center.y-.004)<.02:
			# Reduce the 45 mm decorative gaps to 12 mm, keeping the existing collision deck.
			var tile: BoxMesh=mesh.mesh.duplicate()
			tile.size+=Vector3(.033,0,.033);mesh.mesh=tile
			mesh.set_meta("cockpit_joint",.012)
			var deck:=ShaderMaterial.new();deck.shader=deck_shader
			deck.set_shader_parameter("floor_origin",mesh.position)
			deck.set_shader_parameter("detail_map",s.materials.rubber.get_shader_parameter("detail_map"))
			mesh.material_override=deck;mesh.set_meta("cockpit_deck",true)
		if original==s.materials.warm_light and center.y>2.4 and center.y<2.46:
			var diffuser: StandardMaterial3D=original.duplicate()
			diffuser.albedo_color=Color("d4dad5");diffuser.emission=Color("dfe2d6")
			diffuser.emission_energy_multiplier=.32;mesh.material_override=diffuser
	for lamp in s.room_lights:
		if lamp.position.z< -9.15 or lamp.position.z>=-4.3:continue
		# Reuse the installed luminaires. Preserve their range, energy and fault behaviour.
		lamp.light_color=Color("d8dfda") if lamp.position.y>2.0 else Color("aec5c6")
		lamp.light_specular=.22 if lamp.position.y>2.0 else .12
		lamp.light_cull_mask=1
		lamp.set_meta("normal_color",lamp.light_color)
		lamp.set_meta("cockpit_lighting",true)
