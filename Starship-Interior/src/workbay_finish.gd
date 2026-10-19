extends RefCounted
## Extend the approved habitat finishes onto existing working-compartment geometry.
## Indicator materials, textiles, collision, cargo visibility and upgrade state stay authoritative.
const Entry = preload("res://src/entry_transition.gd")

static func apply(s: Node3D) -> void:
	var paint: ShaderMaterial=Entry.coating(s.materials.cabin_slate,"47575e",.68)
	var panel: ShaderMaterial=Entry.coating(s.materials.cabin_panel,"526167",.70)
	var ivory: ShaderMaterial=Entry.coating(s.materials.cabin_ivory,"9ca69f",.73)
	var steel: ShaderMaterial=Entry.coating(s.materials.cabin_edge,"858e8c",.59)
	steel.set_shader_parameter("metalness",.8)
	var machinery: ShaderMaterial=Entry.coating(s.materials.service_metal,"7c8989",.61)
	machinery.set_shader_parameter("metalness",.8)
	var coolant: ShaderMaterial=Entry.coating(s.materials.coolant_pipe,"587e83",.66)
	var replacements: Dictionary={s.materials.cabin_slate:paint,s.materials.cabin_panel:panel,s.materials.cabin_ivory:ivory,s.materials.cabin_edge:steel,s.materials.service_metal:machinery,s.materials.coolant_pipe:coolant}
	var deck_shader:=Shader.new();deck_shader.code=Entry.DECK
	for mesh in s.find_children("*","MeshInstance3D",true,false):
		var center: Vector3=s.global_transform.affine_inverse()*(mesh.global_transform*mesh.mesh.get_aabb().get_center())
		# Includes prebuilt hidden upgrades, excludes the hull and dock through material identity.
		if center.z<=2.0 or center.z>9.8 or abs(center.x)>3.4: continue
		if replacements.has(mesh.material_override):
			Entry.assign(mesh,replacements[mesh.material_override]);mesh.set_meta("workbay_finish",true)
		if mesh.get_parent()==s and mesh.material_override==s.materials.rubber and abs(center.y-.004)<.02:
			var deck:=ShaderMaterial.new();deck.shader=deck_shader
			deck.set_shader_parameter("floor_origin",mesh.position)
			deck.set_shader_parameter("detail_map",s.materials.rubber.get_shader_parameter("detail_map"))
			mesh.material_override=deck;mesh.set_meta("workbay_deck",true)
		# Only architectural and actual service diffusers; never recolour state-driven indicators.
		var ceiling: bool=center.y>2.6 and mesh.material_override==s.materials.cyan
		var task: bool=center.z>7.3 and center.y>2.06 and center.y<2.13 and mesh.material_override==s.materials.warm_light
		if ceiling or task:
			var diffuser: StandardMaterial3D=mesh.material_override.duplicate()
			diffuser.albedo_color=Color("cbd5d4")
			diffuser.emission=Color("d4e0df") if center.z<7.3 else Color("dfdfd5")
			diffuser.emission_energy_multiplier=.32 if ceiling else .28
			mesh.material_override=diffuser
	for lamp in s.room_lights:
		if lamp.position.z<=2.0 or lamp.position.z>9.8: continue
		if lamp is SpotLight3D:
			lamp.light_color=Color("d4e0df") if lamp.position.z<7.3 else Color("dfdfd5")
			lamp.light_energy=1.08 if lamp.position.z<7.3 else .94
			lamp.light_specular=.35
		elif lamp is OmniLight3D:
			lamp.light_color=Color("d4e0df") if lamp.position.z<7.3 else Color("dfdfd5")
			lamp.light_energy=.56 if lamp.position.z<7.3 else .62
			lamp.light_specular=.28
		lamp.light_cull_mask=1
		lamp.set_meta("normal_color",lamp.light_color)
		lamp.set_meta("workbay_lighting",true)
