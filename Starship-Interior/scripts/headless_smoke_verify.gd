extends "res://scripts/hull_continuity_verify.gd"
## Physics and engine-local UI only. This script must never claim rendered image validation.
func run() -> void:
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args():
		push_error("Headless smoke requires headless display and explicit logic-only mode")
		quit(2);return
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=res://artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output=res://artifacts/"): output_dir=arg.trim_prefix("--capture-output=")
	var branding: bool="--branding-only" in OS.get_cmdline_user_args()
	if save_path.is_empty() or output_dir.is_empty() or (FileAccess.file_exists(save_path) and not branding): quit(2);return
	output_dir=ProjectSettings.globalize_path(output_dir);DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new();viewport.size=Vector2i(1440,900);viewport.own_world_3d=true;root.add_child(viewport)
	check("display backend creates no native window",DisplayServer.get_name()=="headless")
	if "--unity-lab-export" in OS.get_cmdline_user_args():
		await load("res://scripts/unity_lab_export.gd").new().run(self)
		finish(); return
	if "--export-editable-ship" in OS.get_cmdline_user_args():
		await load("res://scripts/ship_scene_export.gd").new().run(self)
		finish(); return
	if "--editable-ship-only" in OS.get_cmdline_user_args():
		await load("res://scripts/ship_scene_verify.gd").new().run(self)
		finish(); return
	if branding:
		await audit_branding(save_path)
		finish();return
	await new_game()
	if "--unity-world-export" in OS.get_cmdline_user_args():
		await load("res://scripts/unity_world_export.gd").new().run(self)
		finish();return
	if "--diagnostics-only" in OS.get_cmdline_user_args() or ResourceLoader.exists("res://src/render_diagnostics.gd"):
		await load("res://scripts/render_diagnostics_verify.gd").new().run(self)
	if "--diagnostics-only" in OS.get_cmdline_user_args():
		finish();return
	await load("res://scripts/seam_seal_verify.gd").new().run(self)
	if "--seams-only" in OS.get_cmdline_user_args():
		finish();return
	await load("res://scripts/stair_access_verify.gd").new().run(self)
	if "--stairs-only" in OS.get_cmdline_user_args():
		finish();return
	await preload("res://scripts/ship_integrity_verify.gd").new().run(self)
	if "--integrity-only" in OS.get_cmdline_user_args() or "--threshold-only" in OS.get_cmdline_user_args():
		finish();return
	await preload("res://scripts/hull_collision_verify.gd").new().run(self)
	if "--hull-only" in OS.get_cmdline_user_args():
		finish();return
	preload("res://scripts/art_wayfinding_verify.gd").new().run(self)
	await preload("res://scripts/gameplay_decision_verify.gd").new().run(self)
	await preload("res://scripts/upgrade_decision_verify.gd").new().run(self)
	if "--cargo-only" in OS.get_cmdline_user_args():
		await preload("res://scripts/cargo_transfer_verify.gd").new().run(self)
		await preload("res://scripts/cargo_unload_verify.gd").new().run(self)
		await preload("res://scripts/cargo_rover_verify.gd").new().run(self)
		await preload("res://scripts/cargo_standard_verify.gd").new().run(self)
		await preload("res://scripts/cargo_bays_verify.gd").new().run(self)
		finish();return
	if "--boarding-only" in OS.get_cmdline_user_args():
		game.flight.set_process(false);game.flight.set_physics_process(false);game.cargo_handling.set_process(false)
		game.player.position=Vector3(0,0,-3.6)
		key(KEY_V);await frames();await cockpit_controls()
		var exporter=preload("res://scripts/hangar_verify.gd").new();exporter.t=self
		await preload("res://scripts/boarding_verify.gd").new().run(self,exporter)
		finish();return
	if "--boarding-preview" in OS.get_cmdline_user_args():
		preload("res://scripts/boarding_animation_export.gd").new().run(self)
		finish();return
	if "--helm-only" in OS.get_cmdline_user_args():
		await preload("res://scripts/helm_layout_verify.gd").new().run(self)
		await preload("res://scripts/hangar_verify.gd").new().run(self)
		await preload("res://scripts/cargo_transfer_verify.gd").new().run(self)
		await preload("res://scripts/cargo_unload_verify.gd").new().run(self)
		await preload("res://scripts/cargo_rover_verify.gd").new().run(self)
		await preload("res://scripts/cargo_standard_verify.gd").new().run(self)
		await preload("res://scripts/cargo_bays_verify.gd").new().run(self)
		finish();return
	if "--frontier-only" in OS.get_cmdline_user_args():
		await preload("res://scripts/meadow_verify.gd").new().run(self)
		finish();return
	export_cockpit_geometry()
	preload("res://scripts/hull_fields_verify.gd").new().run(self)
	await preload("res://scripts/cockpit_door_verify.gd").new().run(self)
	preload("res://scripts/cockpit_form_verify.gd").new().run(self)
	preload("res://scripts/cockpit_enclosure_verify.gd").new().run(self)
	preload("res://scripts/cockpit_junction_verify.gd").new().run(self)
	await preload("res://scripts/cockpit_use_verify.gd").new().run(self)
	await preload("res://scripts/interior_envelope_verify.gd").new().run(self)
	if "--baseline" in OS.get_cmdline_user_args():
		audit_formed_shell();audit_compartment_envelope();finish();return
	check("game test mode does not change system mouse capture",game.auto_mode)
	audit_formed_shell() # CPU arrays/rays only; never call the parent's screenshot run().
	audit_drive_root_seating()
	audit_propulsion_clearance()
	audit_exterior_finish()
	audit_canopy_seating()
	audit_pressure_liner()
	audit_compartment_envelope()
	await route([Vector3(0,0,-3.6),Vector3(0,0,-5.9)],"headless cabin traversal")
	await frames();key(KEY_E);await frames()
	check("headless UI interaction enters pilot seat",game.player.seated)
	audit_cockpit_finish()
	audit_cockpit_furniture()
	key(KEY_E);await frames()
	check("headless UI interaction leaves pilot seat",not game.player.seated)
	await route([Vector3(0,0,-3.6),Vector3(0,0,2.8),Vector3(0,0,7.8),Vector3(0,0,8.7)],"headless access to service bay after lining repair")
	await route([Vector3(0,0,-3.6),Vector3(2,0,0),Vector3(4.8,0,0),Vector3(4.8,-1.635,-4.5),Vector3(10,-1.635,-4.5),Vector3(21,-1.635,0)],"walk through airlock down short stairs to warehouse")
	check("hangar floor supports walking at landing shoe height",absf(game.player.position.y+1.635)<.08,str(game.player.position))
	await route([Vector3(10,-1.635,-4.5),Vector3(4.8,-1.635,-4.5),Vector3(4.8,0,-.4),Vector3(2,0,0),Vector3(0,0,-3.6)],"return onboard by short stairs without jumping")
	await preload("res://scripts/helm_layout_verify.gd").new().run(self)
	await preload("res://scripts/hangar_verify.gd").new().run(self)
	await preload("res://scripts/cargo_transfer_verify.gd").new().run(self)
	await preload("res://scripts/cargo_unload_verify.gd").new().run(self)
	await preload("res://scripts/cargo_rover_verify.gd").new().run(self)
	await preload("res://scripts/cargo_standard_verify.gd").new().run(self)
	await preload("res://scripts/cargo_bays_verify.gd").new().run(self)
	await preload("res://scripts/meadow_verify.gd").new().run(self)
	print("VISUAL_VALIDATION_NOT_PERFORMED / headless logic only")
	finish()

func export_cockpit_geometry() -> void:
	# Flat CPU evidence only: no native window, texture capture or GPU rendering.
	var triangles: Array=[]
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.is_visible_in_tree() or not mesh.mesh:continue
		var t: Transform3D=to_ship*mesh.global_transform
		var center: Vector3=t*mesh.mesh.get_aabb().get_center()
		if center.z< -9.5 or center.z> -4.3 or absf(center.x)>2.6 or center.y<0 or center.y>2.6:continue
		if mesh.get_parent().get_meta("integrated_shell",false):continue
		var color:=Color("48575c")
		var mat: Material=mesh.material_override
		if mat is ShaderMaterial:
			var tint=mat.get_shader_parameter("tint")
			if tint is Color:color=tint
		elif mat is StandardMaterial3D:
			color=mat.albedo_color
			if mat.albedo_texture is ViewportTexture:color=Color("385a64")
			if mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:continue
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var count: int=indices.size() if not indices.is_empty() else verts.size()
			for i in range(0,count,3):
				var pts: Array=[]
				for j in 3:
					var p: Vector3=t*verts[indices[i+j] if not indices.is_empty() else i+j]
					pts.append([p.x,p.y,p.z])
				triangles.append([pts,[color.r,color.g,color.b],true])
	FileAccess.open(output_dir.path_join("cockpit-mesh.json"),FileAccess.WRITE).store_string(JSON.stringify(triangles))

func audit_cockpit_furniture() -> void:
	var textiles:=0;var armrests:=0;var covers:=0;var worktops:=0;var belts:=0
	var finish_ok:=true;var deck_meshes: Array=[]
	var bands_ok:=true;var worktops_seated:=true
	var back_pads: Array[AABB]=[];var restraint_paths: Array=[]
	var pad_meshes: Array[MeshInstance3D]=[];var strap_meshes: Array[MeshInstance3D]=[]
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("seat_surface"):
			var m: ShaderMaterial=mesh.material_override
			var family: int=m.get_shader_parameter("family")
			if mesh.get_meta("seat_surface")=="fabric":
				textiles+=1
				if mesh.position.y>.7 and mesh.position.y<1.5:
					back_pads.append(mesh.transform*mesh.mesh.get_aabb());pad_meshes.append(mesh)
				finish_ok=finish_ok and family==2 and m.shader.code.contains("uv*4.8") and m.shader.code.contains("(weave-.5)*.00018") and m.get_shader_parameter("tint").is_equal_approx(Color("465653"))
			elif mesh.get_meta("seat_surface")=="webbing":
				belts+=1;finish_ok=finish_ok and family==2
				var path: Array=mesh.get_meta("restraint_path")
				restraint_paths.append(path)
				strap_meshes.append(mesh)
				# Inspect original vertex-buffer precision; get_faces() welds/rounds its triangle cache.
				var faces: PackedVector3Array=mesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
				for i in path.size():
					var tangent: Vector3=(path[min(i+1,path.size()-1)]-path[max(i-1,0)]).normalized()
					var width: Vector3=tangent.cross(Vector3.FORWARD).normalized()
					var depth: Vector3=width.cross(tangent).normalized()
					var low:=Vector2(INF,INF);var high:=Vector2(-INF,-INF);var points: Dictionary={}
					for vertex in faces:
						var p: Vector3=vertex-path[i]
						if p.length()>.03 or absf(p.dot(tangent))>.00001:continue
						points[vertex.snapped(Vector3.ONE*.00001)]=true
						var q:=Vector2(p.dot(width),p.dot(depth));low=low.min(q);high=high.max(q)
					var section_ok:=points.size()==4 and absf(high.x-low.x-.045)<.0001 and absf(high.y-low.y-.006)<.0001
					if not section_ok:print("BELT_SECTION ",path[0]," ring=",i," vertices=",points.size()," span=",high-low)
					bands_ok=bands_ok and section_ok
				var end: Vector3=path.back()
				bands_ok=bands_ok and absf(end.x)+.0225<.055 and end.y>.6825 and end.y<.7175 and end.z> -7.195 and end.z< -7.105
			else:
				armrests+=1;finish_ok=finish_ok and family==4
		if mesh.has_meta("console_service_cover"):
			covers+=1
			finish_ok=finish_ok and int(mesh.material_override.get_shader_parameter("family"))==0 and mesh.material_override.get_shader_parameter("tint").is_equal_approx(Color("526167"))
		if mesh.has_meta("console_worktop"):
			worktops+=1;finish_ok=finish_ok and int(mesh.material_override.get_shader_parameter("family"))==4
			var bounds: AABB=mesh.transform*mesh.mesh.get_aabb()
			worktops_seated=worktops_seated and bounds.position.y<1.07 and bounds.position.y>1.068 and bounds.end.z< -5.4 and bounds.position.z> -7.4 and absf(mesh.position.x)-bounds.size.x*.5>=1.81 and absf(mesh.position.x)+bounds.size.x*.5<=2.25
		if mesh.has_meta("cockpit_deck"):
			deck_meshes.append(mesh)
			finish_ok=finish_ok and mesh.material_override.shader.code.contains("float heels=") and mesh.material_override.get_shader_parameter("floor_origin")==mesh.position
	check("seat uses five fine-weave pads and two rubber contact armrests",textiles==5 and armrests==2 and finish_ok)
	check("seat restraints use two continuous flat woven bands",belts==2)
	check("belt sections retain real 45 by 6 mm cross sections through turns and seat in buckle",bands_ok and belts==2)
	var contact_ok:=back_pads.size()==3 and restraint_paths.size()==2
	for path in restraint_paths:
		var anchored:=false
		for pad in back_pads:anchored=anchored or pad.has_point(path[0])
		contact_ok=contact_ok and anchored
		for i in range(1,path.size()-2):
			var supported:=false
			for pad in back_pads:
				var p: Vector3=path[i]
				if p.x-.0225>=pad.position.x and p.x+.0225<=pad.end.x and p.y>=pad.position.y and p.y<=pad.end.y:
					var gap: float=pad.position.z-(p.z+.003)
					supported=gap>=-.0001 and gap<=.004
			contact_ok=contact_ok and supported
	check("restraints emerge inside shoulder pads and rest within 4 mm of back cushions",contact_ok)
	var caps_buried:=true;var cap_samples:=0
	for strap in strap_meshes:
		var path: Array=strap.get_meta("restraint_path")
		var tangent: Vector3=(path[1]-path[0]).normalized()
		var vertices: PackedVector3Array=strap.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var unique: Dictionary={}
		for v in vertices:
			if v.distance_to(path[0])>.03 or absf((v-path[0]).dot(tangent))>.00001:continue
			if unique.has(v):continue
			unique[v]=true;cap_samples+=1
			var front:=INF
			for pad in pad_meshes:
				var data: Array=pad.mesh.surface_get_arrays(0)
				var pts: PackedVector3Array=data[Mesh.ARRAY_VERTEX]
				for t in range(0,pts.size(),3):
					var hit=Geometry3D.ray_intersects_triangle(Vector3(v.x,v.y,-8),Vector3.BACK,pad.transform*pts[t],pad.transform*pts[t+1],pad.transform*pts[t+2])
					if hit!=null:front=minf(front,hit.z)
			caps_buried=caps_buried and is_finite(front) and v.z-front>=.001
	check("all eight strap anchor corners lie behind the actual bevelled cushion surface",caps_buried and cap_samples==8,"samples="+str(cap_samples))
	check("side consoles retain four inset service covers and two continuous worktops",covers==4 and worktops==2)
	check("both worktops contact their console caps without overhanging the sides",worktops_seated and worktops==2)
	var deck_ok:=deck_meshes.size()==6;var joints:=0
	for i in deck_meshes.size():
		var a: MeshInstance3D=deck_meshes[i]
		var ab: AABB=Transform3D(Basis.IDENTITY,a.position)*a.mesh.get_aabb()
		deck_ok=deck_ok and is_equal_approx(ab.end.y,.0165) and ab.position.x>=-2.3 and ab.end.x<=2.3 and ab.position.z>=-8.8 and ab.end.z<=-4.3
		for j in range(i+1,deck_meshes.size()):
			var b: MeshInstance3D=deck_meshes[j]
			var bb: AABB=Transform3D(Basis.IDENTITY,b.position)*b.mesh.get_aabb()
			if is_equal_approx(a.position.z,b.position.z) and absf(a.position.x-b.position.x)<2.01:
				var gap: float=maxf(ab.position.x,bb.position.x)-minf(ab.end.x,bb.end.x)
				deck_ok=deck_ok and absf(gap-.012)<.0001;joints+=1
			elif is_equal_approx(a.position.x,b.position.x):
				var gap: float=maxf(ab.position.z,bb.position.z)-minf(ab.end.z,bb.end.z)
				deck_ok=deck_ok and absf(gap-.012)<.0001;joints+=1
	check("deck joints are 12 mm without overlap or height changes",deck_ok and joints==7,"adjacent joints="+str(joints))
	var preserved:=0
	for mesh in game.ship.cabin.find_children("*","MeshInstance3D",true,false):
		var p: Vector3=to_ship*(mesh.global_transform*mesh.mesh.get_aabb().get_center())
		if p.z> -4.1 and mesh.material_override==game.ship.materials.cabin_pad:preserved+=1
	check("cockpit textile pass leaves habitat upholstery on its original material",preserved>0)

func audit_cockpit_finish() -> void:
	var headliners:=0;var sides:=0;var deck:=0;var treated:=0
	var scope_ok:=true;var materials_ok:=true;var seated_latches:=0
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if mesh.has_meta("cockpit_headliner"):headliners+=1
		if mesh.has_meta("cockpit_side_liner"):sides+=1
		if mesh.has_meta("cockpit_deck"):deck+=1
		if not mesh.has_meta("cockpit_finish"):continue
		treated+=1
		var center: Vector3=to_ship*(mesh.global_transform*mesh.mesh.get_aabb().get_center())
		var doorway: bool=mesh.get_meta("cockpit_door",false) and (game.ship.get_node("CockpitDoorPockets").is_ancestor_of(mesh) or game.ship.doors[0].is_ancestor_of(mesh))
		scope_ok=scope_ok and ((center.z< -4.3 and center.z>=-9.15 and absf(center.x)<=2.4) or (doorway and center.z>=-4.6 and center.z< -3.9 and absf(center.x)<3.6))
		scope_ok=scope_ok and bool(mesh.layers & 1) and not mesh.get_parent().get_meta("integrated_shell",false)
		if mesh.mesh is CylinderMesh and absf(absf(center.x)-2.209)<.0001 and center.y>1.2 and center.y<1.9:
			var depth: float=absf(center.x)+mesh.mesh.height*.5-2.212
			if depth>=0 and depth<.002:seated_latches+=1
		var m: ShaderMaterial=mesh.material_override
		materials_ok=materials_ok and float(m.get_shader_parameter("paint_bump"))<=.000061
		var family: int=m.get_shader_parameter("family")
		if family==0:materials_ok=materials_ok and float(m.get_shader_parameter("base_roughness"))>=.68
		if family==1:materials_ok=materials_ok and is_equal_approx(m.get_shader_parameter("metalness"),.8) and is_equal_approx(m.get_shader_parameter("base_roughness"),.59)
	check("cockpit finish reaches real installed geometry without affecting other rooms",scope_ok and treated>50,"meshes="+str(treated))
	check("cockpit paint and metal retain restrained microtexture and separate roughness",materials_ok)
	check("continuous side and ceiling liners replace fragmented panels",headliners==2 and sides==2)
	check("eight side liner latch shanks seat into the panel face",seated_latches==8,"seated="+str(seated_latches))
	check("cockpit floor uses the same continuous matte deck as adjacent rooms",deck>0,"tiles="+str(deck))
	var light_count:=0;var lights_ok:=true
	game.ship.set_emergency(true)
	for lamp in game.ship.room_lights:
		if lamp.has_meta("cockpit_lighting"):
			light_count+=1;lights_ok=lights_ok and lamp.light_color.is_equal_approx(Color("ff995e"))
	game.ship.set_emergency(false)
	for lamp in game.ship.room_lights:
		if lamp.has_meta("cockpit_lighting"):lights_ok=lights_ok and lamp.light_color.is_equal_approx(lamp.get_meta("normal_color")) and lamp.light_specular<=.22 and lamp.light_cull_mask==1
	check("cockpit emergency lighting restores the new normal colours",lights_ok and light_count>=3)
	var instrument_ok:=true;var screen_rays_clear:=true;var ray_count:=0;var blocked: Array=[]
	var eye: Vector3=to_ship*game.player.camera.global_position
	check("instrument audit uses the actual seated player camera",game.player.seated and eye.distance_to(Vector3(0,1.87,-7.25))<.001,str(eye))
	var geometry: Array=[]
	# Long cabin parts can cross a sightline while their centres lie outside it.
	# Bound the actual rays, then intersect transformed mesh bounds before ray tests.
	var sight_region:=AABB(eye,Vector3.ZERO)
	for id in ["helm","cargo"]:
		var display_face: MeshInstance3D=game.ship.cabin.displays[id].face
		var display_t: Transform3D=to_ship*display_face.global_transform
		for x in [-.49,.49]:
			for y in [-.49,.49]:
				sight_region=sight_region.expand(display_t*Vector3(x*display_face.mesh.size.x,y*display_face.mesh.size.y,0))
	sight_region=sight_region.grow(.004)
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.is_visible_in_tree() or not mesh.mesh:continue
		var t: Transform3D=to_ship*mesh.global_transform
		var c: Vector3=t*mesh.mesh.get_aabb().get_center()
		if not sight_region.intersects(t*mesh.mesh.get_aabb()):continue
		var faces: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,faces.size(),3):geometry.append([t*faces[i],t*faces[i+1],t*faces[i+2],str(mesh.get_path()),str(c)])
	for id in ["helm","cargo"]:
		var display: Dictionary=game.ship.cabin.displays[id]
		var face: MeshInstance3D=display.face
		var m: ShaderMaterial=display.frame.material_override
		instrument_ok=instrument_ok and m.get_shader_parameter("tint").is_equal_approx(Color("405056")) and int(m.get_shader_parameter("family"))==0 and display.viewport.gui_disable_input and display.labels.size()==5
		var face_t: Transform3D=to_ship*face.global_transform
		for x in [-.49,0.0,.49]:
			for y in [-.49,0.0,.49]:
				var target: Vector3=face_t*Vector3(x*face.mesh.size.x,y*face.mesh.size.y,0)
				var direction: Vector3=(target-eye).normalized()
				var distance: float=target.distance_to(eye)
				for tri in geometry:
					var hit=Geometry3D.ray_intersects_triangle(eye,direction,tri[0],tri[1],tri[2])
					if hit is Vector3 and hit.distance_to(eye)<distance-.003:
						screen_rays_clear=false
						var evidence: String=id+" "+str(Vector2(x,y))+" blocked by "+tri[3]+" center="+tri[4]
						if not evidence in blocked:blocked.append(evidence)
				ray_count+=1
	check("physical instruments keep their functional displays and painted surrounds",instrument_ok)
	check("seated pilot has unobstructed instrument centre and corner sightlines",screen_rays_clear,"rays="+str(ray_count)+" "+JSON.stringify(blocked))

func audit_branding(save_path: String) -> void:
	var envelope=JSON.parse_string(FileAccess.get_file_as_string(save_path))
	if not envelope is Dictionary or not envelope.get("payload") is String:check("isolated existing save fixture is valid",false);return
	var before: Dictionary=JSON.parse_string(envelope.payload)
	game=load("res://src/main.tscn").instantiate();game.auto_mode=true
	viewport.add_child(game);game.player.testing=true
	check("application and window title use the final game name",ProjectSettings.get_setting("application/config/name")=="逐光：边境航线" and root.title=="逐光：边境航线")
	var expected_dir: String=OS.get_environment("APPDATA").path_join("Godot/app_userdata/逐光 · 舰内漫游").replace("\\","/")
	check("renamed application resolves the exact existing normal save directory",OS.get_user_data_dir().replace("\\","/")==expected_dir)
	check("client loaded copied real save without recovery or read-only fallback",game.mission.path==save_path and game.mission.warning.is_empty() and not game.mission.read_only)
	for field in ["serial","stage","credits","loaded","paid","receipt","economy"]:
		check("renaming retains existing "+field,game.mission.data.get(field)==before.get(field))
	check("existing flight and station are restored",game.flight.dock==before.flight.dock and game.mission.data.flight==before.flight)
	check("test mode never captures system mouse",game.auto_mode)
	var title: Label=game.hud.menu.find_child("GameTitle",true,false)
	check("main menu shows the complete final title",title!=null and title.text=="逐光：边境航线")
	for size in [Vector2i(1280,800),Vector2i(1440,900)]:
		viewport.size=size;await frames(10)
		var rect: Rect2=game.hud.menu.get_global_rect()
		var fitted: bool=title.get_minimum_size().x<=title.size.x+.1 and rect.position.x>=0 and rect.position.y>=0 and rect.end.x<=size.x+.1 and rect.end.y<=size.y+.1
		check("complete title and menu fit "+str(size),fitted)
	click(game.hud.start_button);await frames()
	check("renamed menu still starts through the real GUI",game.player.active and not game.hud.menu.visible)
	print("VISUAL_VALIDATION_NOT_PERFORMED / headless branding, layout metrics and isolated save only")

func audit_drive_root_seating() -> void:
	var hull: Array=[]
	var fairing: Array=[]
	var assembly:=0
	for node in game.ship.get_children():
		if not node.get_meta("integrated_shell",false):continue
		for item in node.get_children():
			if not item is MeshInstance3D:continue
			for surface in item.mesh.get_surface_count():
				var v: PackedVector3Array=item.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
				if assembly==0:
					for i in range(0,v.size(),3):hull.append([v[i],v[i+1],v[i+2]])
				else:fairing.append_array(v)
		assembly+=1
		if assembly==2:break
	var roots: Array=[Vector3(3.35,3.76,8.2),Vector3(3.35,3.42545,9.4),Vector3(2.856,2.936,10.5),Vector3(2.438,2.628,11.05)]
	var gap: float=-INF
	for side in [-1,1]:
		var lower: Array=[]
		for p in roots:
			var y: float=INF
			for v in fairing:
				if absf(v.x-p.x*side)<.0001 and absf(v.z-p.z)<.0001:y=minf(y,v.y)
			lower.append(Vector3(p.x*side,y,p.z))
		for j in range(roots.size()-1):
			for t in [0.0,.25,.5,.75,1.0]:
				var p: Vector3=lower[j].lerp(lower[j+1],t)
				var top: float=-INF
				for tri in hull:
					var hit=Geometry3D.ray_intersects_triangle(Vector3(p.x,10,p.z),Vector3.DOWN,tri[0],tri[1],tri[2])
					if hit is Vector3:top=maxf(top,hit.y)
				gap=maxf(gap,p.y-top)
	check("drive root return reaches actual bevelled hull at all sampled stations",gap<=.005,"max lower-edge gap = "+str(gap)+"m")
	var closed:=true
	for side in [-1,1]:
		var a:=Vector3(side*3.35,3.76,8.2);var c:=Vector3(side*6.2,1.37,8.2)
		var b:=Vector3(side*4.7,2.85,8.2)*2-(a+c)*.5
		for t in [.25,.5,.75]:
			var top: Vector3=a*(1-t)*(1-t)+b*2*t*(1-t)+c*t*t
			var origin:=top-Vector3(0,.08,.2);var found:=false
			for i in range(0,fairing.size(),3):
				var hit=Geometry3D.ray_intersects_triangle(origin,Vector3.BACK,fairing[i],fairing[i+1],fairing[i+2])
				if hit is Vector3 and absf(hit.z-8.2)<.001:found=true
			closed=closed and found
	check("both raised drive leading edges have real closure geometry",closed)

func audit_propulsion_clearance() -> void:
	var geometry: Array=[]
	var cowls: Array=[]
	var terminals: Dictionary={}
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.get_parent().get_meta("integrated_shell",false):continue
		var t: Transform3D=to_ship*mesh.global_transform
		for surface in mesh.mesh.get_surface_count():
			var v: PackedVector3Array=mesh.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
			for i in range(0,v.size(),3):
				var tri: Array=[t*v[i],t*v[i+1],t*v[i+2]]
				geometry.append(tri)
				if mesh.get_parent().get_parent().name in ["PortDrive","StarboardDrive"]:cowls.append(tri)
				else:
					for p in tri:
						if absf(p.z-11.7)<.0001 and absf(p.x)>3:terminals[p.snapped(Vector3.ONE*.0001)]=true
	var nozzle_clear:=true
	for core in game.ship.exhausts:
		var center: Vector3=to_ship*core.global_position
		for offset in [Vector3.ZERO,Vector3(.45,0,0),Vector3(-.45,0,0),Vector3(0,.45,0),Vector3(0,-.45,0)]:
			var origin: Vector3=center+offset+Vector3(0,0,1.5)
			for tri in geometry:
				var hit=Geometry3D.ray_intersects_triangle(origin,Vector3.FORWARD,tri[0],tri[1],tri[2])
				if hit is Vector3 and hit.z>center.z+.03:nozzle_clear=false
	check("both exhaust apertures remain unobstructed by formed hull and cowls",nozzle_clear and game.ship.exhausts.size()==2)
	var max_z: float=-INF
	for name in ["PortDrive","StarboardDrive"]:
		for mesh in game.ship.get_node(name).find_children("*","MeshInstance3D",true,false):
			var t: Transform3D=to_ship*mesh.global_transform
			var box: AABB=mesh.mesh.get_aabb()
			for i in 8:max_z=maxf(max_z,(t*box.get_endpoint(i)).z)
	check("propulsion assembly retains compact aft envelope",max_z>12.3 and max_z<12.5,"aft extent "+str(max_z))
	var gap: float=-INF
	for p in terminals:
		var center:=Vector3(signf(p.x)*4.7,.78,11.7)
		var direction: Vector3=(p-center).normalized();var shell: float=-INF
		for tri in cowls:
			var hit=Geometry3D.ray_intersects_triangle(center,direction,tri[0],tri[1],tri[2])
			if hit is Vector3 and center.distance_to(hit)<2:shell=maxf(shell,center.distance_to(hit))
		gap=maxf(gap,p.distance_to(center)-shell)
	check("cradle terminal closes inside both actual faceted engine cowls",terminals.size()==10 and gap<=.002,"maximum protrusion "+str(gap)+"m; vertices "+str(terminals.size()))

func audit_exterior_finish() -> void:
	var sane:=true;var scale_ok:=true;var coated:=0;var engine_coated:=0
	var cylindrical_ok:=true
	var circumferential_edges:=0
	var max_uv_jump:=0.0
	var longitudinal_edges:=0;var max_axial_drift:=0.0
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		var mat: Material=mesh.material_override
		if not mat is ShaderMaterial or mat.get_shader_parameter("exterior_finish")!=true:continue
		coated+=1
		var t: Transform3D=to_ship*mesh.global_transform
		var rough: float=mat.get_shader_parameter("base_roughness")
		sane=sane and rough>=.65 and rough<=.72 and mesh.get_meta("finish_domain","")=="ship_metres"
		if absf(t.basis.z.length()-.46)<.001:engine_coated+=1
		var cylindrical: bool=mesh.get_meta("finish_projection","")=="cylinder"
		var shared: Dictionary={}
		for index in mesh.mesh.get_surface_count():
			var a: Array=mesh.mesh.surface_get_arrays(index)
			var v: PackedVector3Array=a[Mesh.ARRAY_VERTEX];var uv: PackedVector2Array=a[Mesh.ARRAY_TEX_UV]
			var tangents: PackedFloat32Array=a[Mesh.ARRAY_TANGENT]
			sane=sane and uv.size()==v.size() and tangents.size()==v.size()*4
			for value in tangents:sane=sane and is_finite(value)
			for i in range(0,v.size(),3):
				for edge in 3:
					var x:=i+edge;var y:=i+(edge+1)%3
					sane=sane and uv[x].is_finite()
					var length: float=(t*v[x]).distance_to(t*v[y])
					if length<.01:continue
					if cylindrical:
						var p: Vector3=t*v[x];var q: Vector3=t*v[y]
						var key: Vector3=p.snapped(Vector3.ONE*.0001)
						var side: float=signf(p.x);var dx: float=(p.x-side*4.7)*side
						var r: float=Vector2(p.x-side*4.7,p.y-.78).length()
						if dx>-.8*r:
							if shared.has(key):max_uv_jump=maxf(max_uv_jump,shared[key].distance_to(uv[x]))
							shared[key]=uv[x]
						cylindrical_ok=cylindrical_ok and absf(uv[x].y-p.z)<.001
						var qr: float=Vector2(q.x-side*4.7,q.y-.78).length()
						var radial:=Vector2(p.x-side*4.7,p.y-.78).normalized()
						var qradial:=Vector2(q.x-side*4.7,q.y-.78).normalized()
						if absf(p.z-q.z)>.05 and radial.distance_to(qradial)<.0001 and dx>-.8*r:
							longitudinal_edges+=1
							max_axial_drift=maxf(max_axial_drift,absf(uv[x].x-uv[y].x))
						if absf(p.z-q.z)<.00001 and absf(r-qr)<.00001:
							circumferential_edges+=1
							var arc_ratio: float=absf(uv[x].x-uv[y].x)/length
							var reference_ratio: float=arc_ratio*r/1.40
							cylindrical_ok=cylindrical_ok and reference_ratio>.95 and reference_ratio<1.06
						continue
					# A dominant-axis projection cannot enlarge an edge or compress it by >sqrt(3).
					# This catches stale local/normalised engine UVs without repeating the mapper.
					var ratio: float=uv[x].distance_to(uv[y])/length
					scale_ok=scale_ok and ratio>.54 and ratio<1.01
	check("exterior paint has consistent matte parameters and finite rebuilt tangents",sane and coated>=12 and engine_coated>=6,"coated meshes "+str(coated)+", scaled engine meshes "+str(engine_coated))
	check("paint grain uses physical metres on both hull and scaled engines",scale_ok)
	check("engine circumferential grain is continuous away from buried inboard seam",cylindrical_ok and max_uv_jump<.002 and circumferential_edges>100,"max UV jump "+str(max_uv_jump)+"m; arc edges "+str(circumferential_edges))
	check("tapered cowl longitudinal grain does not shear with changing radius",longitudinal_edges>20 and max_axial_drift<.003,"axial drift "+str(max_axial_drift)+"m; edges "+str(longitudinal_edges))
	check("widened prow retains planar industrial cheek and chamfer faces",game.ship.get_meta("prow_plane_error",INF)<.02,str(game.ship.get_meta("prow_plane_error",INF)))

func canopy_edge(a: Vector3, b: Vector3) -> String:
	var x:=str(a.snapped(Vector3.ONE*.00001));var y:=str(b.snapped(Vector3.ONE*.00001))
	return x+"/"+y if x<y else y+"/"+x

func audit_canopy_seating() -> void:
	var frame_edges: Dictionary={};var pane_edges: Dictionary={}
	var glass: Array=[];var count:=0;var sane:=true;var matched:=0
	var min_recess:=INF;var max_recess:=-INF
	var outward:=true
	var apertures: Array=[];var frame_faces: Array=[]
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		var pane: bool=mesh.get_meta("canopy_glass",false)
		if not pane and not mesh.get_parent().get_meta("integrated_shell",false):continue
		var t: Transform3D=to_ship*mesh.global_transform
		var q: Array=[];var n:=Vector3.ZERO
		if pane:
			count+=1;q=mesh.get_meta("aperture")
			apertures.append(q)
			n=((q[1]-q[0]).cross(q[3]-q[0])+(q[2]-q[3]).cross(q[2]-q[1])).normalized()
			var mat: StandardMaterial3D=mesh.material_override
			sane=sane and mat.metallic==0 and mat.get_meta("canopy_finish",false) and mat.albedo_texture!=null and mat.roughness_texture!=null
			sane=sane and mat.transparency==BaseMaterial3D.TRANSPARENCY_ALPHA and mesh.cast_shadow==GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var color: Image=mat.albedo_texture.get_image()
			var rough: Image=mat.roughness_texture.get_image()
			var dim: Vector2=mat.get_meta("pane_metres")
			var center:=Vector2i(color.get_width()/2,color.get_height()/2)
			var edge:=Vector2i(int((.121+.003)/dim.x*color.get_width()),center.y)
			var clear_color:=color.get_pixelv(center)
			check("clear optical centre and restrained perimeter bond / "+str(mesh.name),clear_color.a>.24 and clear_color.a<.29 and clear_color.r<.12 and clear_color.b<.17 and rough.get_pixelv(center).r>.11 and rough.get_pixelv(center).r<.15 and color.get_pixelv(edge).a>.65 and rough.get_pixelv(edge).r>.60 and color.has_mipmaps() and rough.has_mipmaps())
			check("optical finish retains smooth geometry and no refractive pass / "+str(mesh.name),not mat.normal_enabled and not mat.refraction_enabled and not mat.clearcoat_enabled and mat.cull_mode==BaseMaterial3D.CULL_DISABLED)
		for surface in mesh.mesh.get_surface_count():
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var v: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL]
			for i in range(0,v.size(),3):
				var tri: Array=[t*v[i],t*v[i+1],t*v[i+2]]
				if not pane and tri[0].z< -7.8 and tri[0].z> -9.3:
					frame_faces.append([tri,(t.basis*normals[i]).normalized()])
				if pane:
					glass.append(tri)
					var geometric: Vector3=(tri[1]-tri[0]).cross(tri[2]-tri[0]).normalized()
					for j in 3:
						# Godot front faces are clockwise, opposite the right-hand cross.
						outward=outward and normals[i+j].is_finite() and normals[i+j].dot(n)>.9 and geometric.dot(normals[i+j])<-.99
					for p in tri:
						# Intersect along the shared offset normal with the authored two-face pane.
						var distance:=INF
						for face in [[q[0],q[1],q[2]],[q[0],q[2],q[3]]]:
							var hit=Geometry3D.ray_intersects_triangle(p-n*.1,n,face[0],face[1],face[2])
							if hit is Vector3:distance=minf(distance,(hit-p).dot(n))
						min_recess=minf(min_recess,distance);max_recess=maxf(max_recess,distance)
				for j in 3:
					if tri[j].distance_to(tri[(j+1)%3])<.00001:continue
					var key:=canopy_edge(tri[j],tri[(j+1)%3])
					if pane:pane_edges[key]=pane_edges.get(key,0)+1
					else:frame_edges[key]=true
	var boundary:=0
	for edge in pane_edges:
		if pane_edges[edge]==1:
			boundary+=1
			if frame_edges.has(edge):matched+=1
	check("three dielectric canopy panes remain transparent and do not cast opaque shadows",sane and count==3)
	check("glass normals face outward with Godot clockwise front winding",outward and count==3)
	check("recessed glazing shares every boundary edge with its seal",boundary>=24 and matched==boundary,str(matched)+" / "+str(boundary)+" glass boundary edges")
	check("glazing stays 26 mm inside original canopy envelope",min_recess>.0255 and max_recess<.0265,str(min_recess)+" .. "+str(max_recess)+"m")
	var clear:=true
	for horizontal in [-.25,0.0,.25]:
		var through:=false
		for tri in glass:
			var hit=Geometry3D.ray_intersects_triangle(Vector3(0,1.87,-7.25),Vector3(horizontal,0,-1).normalized(),tri[0],tri[1],tri[2])
			if hit is Vector3:through=true
		clear=clear and through
	check("pilot forward sightlines pass through recessed glazing",clear)
	var inward_hits:=0;var expected_hits:=0;var front_normal:=Vector3.ZERO;var glass_plane:=0.0
	for q in apertures:
		var n: Vector3=((q[1]-q[0]).cross(q[3]-q[0])+(q[2]-q[3]).cross(q[2]-q[1])).normalized()
		var probes: Array=[Vector2(.02,.5),Vector2(.98,.5),Vector2(.5,.02),Vector2(.5,.98)]
		if absf(q[0].x+q[1].x)<.001:front_normal=n;glass_plane=q[0].dot(n)-.026
		for p in probes:
			var at: Vector3=q[0]+(q[1]-q[0])*p.x+(q[2]-q[1])*p.y if p.x>=p.y else q[0]+(q[2]-q[3])*p.x+(q[3]-q[0])*p.y
			var origin: Vector3=at-n*.12;var found:=false;expected_hits+=1
			for f in frame_faces:
				if f[1].dot(n)>-.3:continue # Count only faces actually visible from inside.
				var hit=Geometry3D.ray_intersects_triangle(origin,n,f[0][0],f[0][1],f[0][2])
				if hit is Vector3 and hit.distance_to(origin)<.16:found=true;break
			if found:inward_hits+=1
	# A straight rib between mapped endpoints is not a constant-u path across a
	# trapezoid's triangle diagonal. Probe the actual rib geometry, not that UV path.
	var rib_solids:=0;var glass_separation:=true
	for side in [-1,1]:
		var vertices: Array=[]
		for f in frame_faces:
			var rib:=true
			for p in f[0]:rib=rib and p.x*side>.6 and p.x*side<1.0 and p.z> -9.2 and p.z< -7.9
			if rib:vertices.append_array(f[0])
		expected_hits+=1
		if vertices.is_empty():continue
		var center:=Vector3.ZERO;var low:=INF;var high:=-INF
		for p in vertices:
			center+=p;low=minf(low,p.dot(front_normal));high=maxf(high,p.dot(front_normal))
		center/=vertices.size()
		if high-low>.0098 and high-low<.0102:rib_solids+=1
		glass_separation=glass_separation and glass_plane-low>.0038 and glass_plane-low<.0042
		for f in frame_faces:
			if f[1].dot(front_normal)>-.3:continue
			var hit=Geometry3D.ray_intersects_triangle(center-front_normal*.12,front_normal,f[0][0],f[0][1],f[0][2])
			if hit is Vector3 and hit.distance_to(center)<.04:inward_hits+=1;break
	check("canopy returns and both bonded ribs have visible inward faces",inward_hits==expected_hits and expected_hits==14,str(inward_hits)+" / "+str(expected_hits)+" inward facing samples")
	check("both original glazing ribs have ten millimetres of closed thickness",rib_solids==2)
	check("opaque rib backs sit four millimetres inside the alpha glass, avoiding coplanar flicker",glass_separation and rib_solids==2)

func audit_pressure_liner() -> void:
	var liner: MeshInstance3D=game.ship.get_node_or_null("ContinuousPressureLiner")
	if liner==null:check("continuous pressure lining exists",false);return
	var v: PackedVector3Array=liner.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array=liner.mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
	var tangents: PackedFloat32Array=liner.mesh.surface_get_arrays(0)[Mesh.ARRAY_TANGENT]
	var mapped:=uv.size()==v.size() and tangents.size()==v.size()*4
	for value in tangents:mapped=mapped and is_finite(value)
	for i in range(0,v.size(),3):mapped=mapped and absf((uv[i+1]-uv[i]).cross(uv[i+2]-uv[i]))>.000001
	check("all pressure liner faces have nondegenerate physical UVs and finite tangents",mapped)
	var targets: Array=[]
	for x in [-2.9,-1.5,0.0,1.5,2.9]:
		for z in [2.1,4.0,5.0,7.0,8.0,9.65]:targets.append([Vector3(x,1.7,z),Vector3.UP,1.5])
	for side in [-1,1]:
		for y in [.15,1.3,2.5]:
			for z in [2.1,2.4,3.99,5.59,7.19,8.59,9.59]:targets.append([Vector3(0,y,z),Vector3(side,0,0),3.5])
	for x in [-2.6,-1.5,0.0,1.5,2.6]:
		for y in [.15,1.8,2.65,2.85]:targets.append([Vector3(x,y,9.5),Vector3.BACK,.4])
	var hits:=0
	for target in targets:
		var found:=false
		for i in range(0,v.size(),3):
			var hit=Geometry3D.ray_intersects_triangle(target[0],target[1],v[i],v[i+1],v[i+2])
			if hit is Vector3 and target[0].distance_to(hit)<target[2]:found=true;break
		if found:hits+=1
	check("cargo and service walls, ceiling seams and aft corners have continuous backing",hits==targets.size(),str(hits)+" / "+str(targets.size())+" interior rays closed")
	var door_clear:=true
	for y in [.1,1.8,2.7]:
		for z in [-.8,0.0,.8]:
			for i in range(0,v.size(),3):
				var hit=Geometry3D.ray_intersects_triangle(Vector3(0,y,z),Vector3.RIGHT,v[i],v[i+1],v[i+2])
				if hit is Vector3:door_clear=false
	check("pressure liner preserves the existing side airlock aperture",door_clear)
	check("pressure liner remains double sided and has no new collision bodies",liner.material_override.shader.code.contains("cull_disabled") and liner.get_child_count()==0)

func audit_compartment_envelope() -> void:
	# Sample actual visible enclosing geometry, never invisible safety colliders or station.
	# Thin decorative/furniture children are excluded so they cannot hide a hull opening.
	var faces:=PackedVector3Array();var sided: Array=[];var names: Array=[];var coincident: Dictionary={}
	var to_ship: Transform3D=game.ship.global_transform.affine_inverse()
	for mesh in game.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.is_visible_in_tree() or mesh.mesh==null:continue
		if mesh.get_parent()!=game.ship and not mesh.get_parent().get_meta("integrated_shell",false):continue
		var mat: Material=mesh.material_override
		var double_sided:=false
		if mat is StandardMaterial3D:
			if mat.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED and not mesh.get_meta("canopy_glass",false):continue
			double_sided=mat.cull_mode==BaseMaterial3D.CULL_DISABLED
		elif mat is ShaderMaterial:double_sided=mat.shader.code.contains("cull_disabled")
		var t: Transform3D=to_ship*mesh.global_transform
		for surface in mesh.mesh.get_surface_count():
			var a: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=a[Mesh.ARRAY_VERTEX];var index=a[Mesh.ARRAY_INDEX]
			var indexed: bool=index!=null and index.size()>0
			var count: int=index.size() if indexed else vertices.size()
			for i in range(0,count,3):
				var tri: Array=[]
				for j in 3:tri.append(t*vertices[index[i+j] if indexed else i+j])
				if (tri[1]-tri[0]).cross(tri[2]-tri[0]).length_squared()<.0000000001:continue
				var keys: Array=[]
				for p in tri:keys.append(str(p.snapped(Vector3.ONE*.000001)))
				keys.sort();var key: String="/".join(keys)
				var both:=double_sided
				if coincident.has(key):
					var other: int=coincident[key];var id: int=other*3
					if (faces[id+1]-faces[id]).cross(faces[id+2]-faces[id]).dot((tri[1]-tri[0]).cross(tri[2]-tri[0]))<0:
						# Separate opaque front/back faces can occupy the same plane.
						# BVH returns either one; do not step through the visible reverse face.
						sided[other]=true;both=true
				else:coincident[key]=sided.size()
				faces.append_array(PackedVector3Array(tri));sided.append(both);names.append(str(mesh.name))
	# Classify the deliberately open boarding aperture, without pretending it is a wall.
	for tri in [[Vector3(3.35,0,-1.12),Vector3(3.35,2.76,-1.12),Vector3(3.35,2.76,1.12)],[Vector3(3.35,0,-1.12),Vector3(3.35,2.76,1.12),Vector3(3.35,0,1.12)]]:
		faces.append_array(PackedVector3Array(tri));sided.append(true);names.append("intentional boarding aperture")
	var bvh:=TriangleMesh.new()
	if not bvh.create_from_faces(faces):check("enclosure BVH builds from visible geometry",false);return
	var report: Dictionary={}
	for room in [["cockpit",[-8.6,-8.0,-7.85,-7.0,-5.4,-4.4]],["habitat",[-4.15,-3.2,-2.0,-.5,1.5]],["cargo",[2.1,3.99,5.59,7.19]],["service",[7.45,8.59,9.55]]]:
		var total:=0;var leaks: Array=[];var openings:=0;var glazing:=0
		for z in room[1]:
			for x in [-.7,0.0,.7]:
				for y in [.25,1.65,2.25]:
					# At the forward console the canopy is below 2m: 2.25m is outside,
					# not an interior viewpoint. Retain standing/seated heights aft of it.
					if z< -8.5 and y>2.0:continue
					var origin:=Vector3(x,y,z)
					for direction in [Vector3.UP,Vector3.DOWN,Vector3.LEFT,Vector3.RIGHT,Vector3.FORWARD,Vector3.BACK,Vector3(-1,.5,0),Vector3(1,.5,0),Vector3(0,.5,-1),Vector3(0,.5,1),Vector3(-1,-.5,0),Vector3(1,-.5,0),Vector3(-1,.6,-1),Vector3(1,.6,-1),Vector3(-1,.6,1),Vector3(1,.6,1)]:
						var dir: Vector3=direction.normalized();var start:=origin;var found:=""
						for attempt in 32:
							var hit:=bvh.intersect_ray(start,dir)
							if hit.is_empty() or hit.position.distance_to(origin)>24:break
							var id: int=hit.face_index
							var cross: Vector3=(faces[id*3+1]-faces[id*3]).cross(faces[id*3+2]-faces[id*3])
							if sided[id] or cross.dot(dir)>0:
								found=names[id];break
							start=hit.position+dir*.0001
						total+=1
						if found.is_empty():
							var trace: Array=[]
							for id in sided.size():
								var a:=faces[id*3];var b:=faces[id*3+1];var c:=faces[id*3+2]
								var hit=Geometry3D.ray_intersects_triangle(origin,dir,a,b,c)
								if hit is Vector3:trace.append({"name":names[id],"distance":origin.distance_to(hit),"visible":sided[id] or (b-a).cross(c-a).dot(dir)>0,"triangle":[str(a),str(b),str(c)]})
							trace.sort_custom(func(a,b):return a.distance<b.distance)
							# Near-coplanar front/back intersections may be below BVH stepping
							# precision. Confirm any miss against all original triangles.
							for hit in trace:
								if hit.visible and hit.distance<24:found=hit.name;break
							if found.is_empty():leaks.append({"origin":str(origin),"direction":str(dir),"trace":trace.slice(0,8)})
						elif found=="intentional boarding aperture":openings+=1
						elif found.begins_with("Canopy"):glazing+=1
		report[room[0]]={"rays":total,"leaks":leaks,"intentionalAirlock":openings,"glazing":glazing}
		check("visible enclosure from inside / "+room[0],leaks.is_empty(),str(total)+" rays; "+str(leaks.size())+" misses; "+str(openings)+" intentional exit rays; "+str(glazing)+" glazing hits")
	var f:=FileAccess.open(output_dir.path_join("enclosure-rays.json"),FileAccess.WRITE)
	f.store_string(JSON.stringify(report,"\t"));f.close()



