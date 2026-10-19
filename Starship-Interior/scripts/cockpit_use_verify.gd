extends RefCounted
## GAME-003/004 supplements existing door, centre-route and 18-point screen audits.
## No native input/rendering, no campaign mutation. Run through approved smoke only.
var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("cockpit use / "+title,ok,detail)

func segment_bounds(a: Vector3, b: Vector3) -> AABB:
	return AABB(a.min(b),a.max(b)-a.min(b)).grow(.01)

func triangles(region: AABB, glass_only: bool=false) -> Array:
	var result: Array=[]
	var ship=t.game.ship
	var to_ship: Transform3D=ship.global_transform.affine_inverse()
	var visible_layers: int=t.game.player.camera.cull_mask
	for mesh in ship.find_children("*","MeshInstance3D",true,false):
		# The real canopy is on exterior layer 2; use the camera for both endpoints
		# and opaque obstacles, including any visible exterior structure ahead.
		if not mesh.is_visible_in_tree() or not mesh.mesh or (mesh.layers&visible_layers)==0:continue
		var glass: bool=mesh.get_meta("canopy_glass",false)
		if glass!=glass_only:continue
		var pose: Transform3D=to_ship*mesh.global_transform
		# Bounds, not mesh centres: a long support can reach the eye/body from outside.
		if not region.intersects(pose*mesh.mesh.get_aabb()):continue
		for surface in mesh.mesh.get_surface_count():
			var material: Material=mesh.get_active_material(surface)
			if not glass_only and material is StandardMaterial3D and material.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED:continue
			var arrays: Array=mesh.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
			var ids: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
			var count: int=vertices.size() if ids.is_empty() else ids.size()
			for i in range(0,count,3):
				var points: Array=[]
				for j in 3:points.append(pose*vertices[i+j if ids.is_empty() else ids[i+j]])
				result.append([points[0],points[1],points[2],str(mesh.get_path())])
	return result

func hit_segment(a: Vector3, b: Vector3, faces: Array, hits: Array) -> bool:
	if a.distance_to(b)<.0001:return false
	var blocked:=false
	for tri in faces:
		var point=Geometry3D.segment_intersects_triangle(a,b,tri[0],tri[1],tri[2])
		if point is Vector3:
			blocked=true
			if hits.size()<8:hits.append({"mesh":tri[3],"point":str(point),"from":str(a),"to":str(b)})
	return blocked

func body_clearance(start: Vector3, finish: Vector3, label: String) -> void:
	var region:=segment_bounds(start,finish).grow(.34)
	region.size.y+=1.82
	var faces:=triangles(region)
	var hits: Array=[]
	var blocked:=false
	# Samples stay inside the actual r=.32 / h=1.78 capsule centred at y=.92.
	# Physical movement still uses the full capsule; these catch non-colliding art.
	# The upper hemisphere is centred at 1.49 and ends at 1.81. Wall/roof folds
	# without collisions can miss the old 1.60 sweep and 1.70 vertical endpoints.
	for pair in [[.20,.26],[.92,.30],[1.60,.28],[1.78,.13],[1.805,.05]]:
		var h: float=pair[0];var radius: float=pair[1]
		for offset in [Vector3(0,h,0),Vector3(radius,h,0),Vector3(-radius,h,0),Vector3(0,h,radius),Vector3(0,h,-radius)]:
			blocked=hit_segment(start+offset,finish+offset,faces,hits) or blocked
		blocked=hit_segment(finish+Vector3(-radius,h,0),finish+Vector3(radius,h,0),faces,hits) or blocked
		blocked=hit_segment(finish+Vector3(0,h,-radius),finish+Vector3(0,h,radius),faces,hits) or blocked
	for offset in [Vector3.ZERO,Vector3(.20,0,0),Vector3(-.20,0,0),Vector3(0,0,.20),Vector3(0,0,-.20)]:
		# End inside the curved capsule cap, not at a flat height beyond its sides.
		var top: float=1.49+sqrt(.32*.32-offset.length_squared())-.005
		blocked=hit_segment(finish+offset+Vector3(0,.15,0),finish+offset+Vector3(0,top,0),faces,hits) or blocked
	check("visible geometry clears capsule samples / "+label,not blocked,JSON.stringify(hits))

func forward_view() -> void:
	var ship=t.game.ship
	var eye: Vector3=ship.to_local(t.game.player.camera.global_position)
	var region:=AABB(eye-Vector3(2,.05,8),Vector3(4,.10,8.10))
	var glazing:=triangles(region,true)
	var opaque:=triangles(region)
	var hits: Array=[]
	var clear:=true
	for horizontal in [-.25,0.0,.25]:
		var direction:=Vector3(horizontal,0,-1).normalized()
		var distance:=INF
		var pane_path: String=""
		for tri in glazing:
			var point=Geometry3D.ray_intersects_triangle(eye,direction,tri[0],tri[1],tri[2])
			if point is Vector3 and eye.distance_to(point)<distance:
				distance=eye.distance_to(point);pane_path=tri[3]
		var reaches_glass: bool=is_finite(distance) and distance>.06 and distance<8
		check("forward probe reaches actual glazing / "+str(horizontal),reaches_glass,JSON.stringify({"eye":str(eye),"camera_mask":t.game.player.camera.cull_mask,"glass_triangles":glazing.size(),"distance":str(distance),"pane":pane_path}))
		if not reaches_glass:clear=false;continue
		# Stop before the expected glass; the glass itself is not an obstruction.
		clear=not hit_segment(eye,eye+direction*(distance-.003),opaque,hits) and clear
	check("interior solids preserve forward horizon through canopy",clear,JSON.stringify(hits))

func approach(points: Array, label: String) -> bool:
	for i in points.size():
		var before: Vector3=t.game.ship.to_local(t.game.player.global_position)
		if not await t.walk(points[i]):return false
		var after: Vector3=t.game.ship.to_local(t.game.player.global_position)
		body_clearance(before,after,label+" segment "+str(i))
	return true

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not g.auto_mode or not g.mission.path.begins_with("res://artifacts/"):
		check("requires approved isolated headless harness",false);return
	if g.player.seated or g.orbit.external or g.mission_ui.panel.visible or g.flight.dock.is_empty():
		check("requires docked walking fixture before full playthrough",false);return
	var p=g.player
	var saved: Dictionary={"transform":p.transform,"camera":p.camera.transform,"velocity":p.velocity,"return":p.seated_return,"active":p.active,"direction":p.test_direction,"phase":p.phase}
	var original_data: Dictionary=g.mission.data.duplicate(true)
	var original_token: String=g.mission.disk_token()
	p.active=true;p.test_direction=Vector3.ZERO
	for side in [-1,1]:
		var label: String="left" if side<0 else "right"
		if not await approach([Vector3(0,0,-3.6),Vector3(0,0,-5.7),Vector3(side*.7,0,-6.1)],label+" approach"):break
		g.update_interaction()
		check("legal side approach offers E seat / "+label,g.interaction=="seat",str(p.position))
		var return_point: Vector3=p.global_position
		t.key(KEY_E);await t.frames()
		check("side E reaches preserved pilot eye / "+label,p.seated and g.ship.to_local(p.camera.global_position).distance_to(Vector3(0,1.87,-7.25))<.001)
		if not p.seated:break
		if side<0:forward_view()
		t.key(KEY_E);await t.frames()
		check("E returns to actual side approach / "+label,not p.seated and p.global_position.distance_to(return_point)<.03)
		body_clearance(g.ship.to_local(return_point),g.ship.to_local(p.global_position),label+" standing return")
		if not await approach([Vector3(0,0,-5.7),Vector3(0,0,-3.6)],label+" exit"):break
	check("inspection preserves mission data and isolated save",g.mission.data==original_data and g.mission.disk_token()==original_token)
	p.seated=false;p.transform=saved.transform;p.camera.transform=saved.camera
	p.velocity=saved.velocity;p.seated_return=saved["return"];p.active=saved.active
	p.test_direction=saved.direction;p.phase=saved.phase
