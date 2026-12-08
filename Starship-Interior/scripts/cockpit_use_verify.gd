extends RefCounted
## GAME-003/004/006/007 supplements door, centre-route and 18-point screen audits.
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

func xyz(point: Vector3) -> Array:
	return [point.x,point.y,point.z]

func side_window_view() -> Array:
	var eye: Vector3=t.game.ship.to_local(t.game.player.camera.global_position)
	var region:=AABB(Vector3(-3.1,.5,-9.4),Vector3(6.2,2.1,2.3)).expand(eye)
	var glazing:=triangles(region,true);var opaque:=triangles(region)
	var evidence: Array=[]
	# Fixed directions from the v70 export, not from the candidate rib control points.
	# These hit the side panes; forward_view's three rays all hit the windshield.
	var angles: Array=[Vector2(60,-10),Vector2(60,-5),Vector2(60,0),Vector2(65,-5),Vector2(65,0),Vector2(65,5),Vector2(70,0),Vector2(70,5),Vector2(70,10)]
	for side in [-1,1]:
		var expected: String="CanopyPort" if side<0 else "CanopyStarboard"
		var endpoints_ok:=true;var clear:=true;var rows: Array=[]
		for angle in angles:
			var az: float=deg_to_rad(angle.x);var el: float=deg_to_rad(angle.y)
			var direction:=Vector3(side*sin(az)*cos(el),sin(el),-cos(az)*cos(el))
			var distance:=INF;var pane: String="";var hits: Array=[]
			for tri in glazing:
				var point=Geometry3D.ray_intersects_triangle(eye,direction,tri[0],tri[1],tri[2])
				if point is Vector3 and eye.distance_to(point)<distance:
					distance=eye.distance_to(point);pane=tri[3]
			var reaches: bool=is_finite(distance) and distance>.06 and distance<4 and pane.get_file()==expected
			endpoints_ok=endpoints_ok and reaches
			# Same conservative opaque-face intersection policy as the existing use audit.
			# A backface-only conflict is diagnostic, not proof of a rendered obstruction.
			var blocked: bool=hit_segment(eye+direction*t.game.player.camera.near,eye+direction*(distance-.003),opaque,hits) if reaches else true
			clear=clear and not blocked
			rows.append({"azimuth":side*angle.x,"elevation":angle.y,"direction":xyz(direction),"pane":pane,"distance":distance if reaches else -1.0,"reaches":reaches,"clear":not blocked,"hits":hits})
		check("fixed side-window probes reach actual glazing / "+expected,endpoints_ok,JSON.stringify(rows))
		check("side-window visible sectors remain unobstructed / "+expected,clear,JSON.stringify(rows))
		evidence.append({"pane":expected,"eye":xyz(eye),"camera_mask":t.game.player.camera.cull_mask,"probes":rows})
	return evidence

func clip_polygon(points: Array, plane: Plane) -> Array:
	var clipped: Array=[]
	for i in points.size():
		var a: Vector3=points[i];var b: Vector3=points[(i+1)%points.size()]
		var da: float=plane.distance_to(a);var db: float=plane.distance_to(b)
		if da>=0:clipped.append(a)
		if da*db<0:clipped.append(a.lerp(b,da/(da-db)))
	return clipped

func readable_area(id: String) -> Dictionary:
	# Nine point rays can miss a narrow diagonal between points. Clip actual triangles
	# to the eye/rectangle pyramid to cover the same readable area continuously.
	var ship=t.game.ship
	var face: MeshInstance3D=ship.cabin.displays[id].face
	var pose: Transform3D=ship.global_transform.affine_inverse()*face.global_transform
	var inverse: Transform3D=pose.affine_inverse()
	var eye: Vector3=ship.to_local(t.game.player.camera.global_position)
	var local_eye: Vector3=inverse*eye
	var size: Vector2=face.mesh.size
	var corners: Array=[];var planes: Array=[]
	var region:=AABB(eye,Vector3.ZERO)
	for uv in [Vector2(-.49,-.49),Vector2(.49,-.49),Vector2(.49,.49),Vector2(-.49,.49)]:
		var p:=Vector3(uv.x*size.x,uv.y*size.y,0)
		corners.append(p);region=region.expand(pose*p)
	var valid: bool=local_eye.z>.06 and size.x>0 and size.y>0 and face.is_visible_in_tree() and (face.layers&t.game.player.camera.cull_mask)!=0
	check(id+" area uses a visible real display face",valid,JSON.stringify({"eye_local":xyz(local_eye),"size":str(size),"face":str(face.get_path())}))
	if not valid:return {"valid":false}
	for i in 4:
		var normal: Vector3=(corners[i]-local_eye).cross(corners[(i+1)%4]-local_eye).normalized()
		if normal.dot(-local_eye)<0:normal=-normal
		planes.append(Plane(normal,normal.dot(local_eye)))
	# Keep the existing 3 mm display endpoint tolerance; never count the screen itself.
	planes.append(Plane(Vector3.BACK,.003))
	var toward_screen: Vector3=-local_eye.normalized()
	planes.append(Plane(toward_screen,toward_screen.dot(local_eye)+t.game.player.camera.near))
	var blockers: Array=[];var block_count:=0
	var geometry:=triangles(region.grow(.004))
	for tri in geometry:
		var polygon: Array=[inverse*tri[0],inverse*tri[1],inverse*tri[2]]
		for plane in planes:
			polygon=clip_polygon(polygon,plane)
			if polygon.size()<3:break
		if polygon.size()<3:continue
		var area:=0.0
		for i in range(1,polygon.size()-1):
			area+=(polygon[i]-polygon[0]).cross(polygon[i+1]-polygon[0]).length()*.5
		if area<1e-10:continue
		block_count+=1
		if blockers.size()<12:
			var points: Array=[]
			for point in polygon:points.append(xyz(pose*point))
			blockers.append({"mesh":tri[3],"clipped_ship_points":points,"area_m2":area})
	var result: Dictionary={"valid":true,"eye":xyz(eye),"face":str(face.get_path()),"readable_fraction":.98,"triangles":geometry.size(),"blocking_triangles":block_count,"blockers":blockers,"method":"conservative double-sided opaque triangles clipped to actual display rectangle and eye"}
	check(id+" readable area is clear between original point probes",block_count==0,JSON.stringify(result))
	return result

func legwell_clearance() -> Dictionary:
	# Preserve an observed empty core between the unchanged seat and console in v71.
	# The existing walking/E fixture never enters this forward seated space. These
	# samples are regression guards, not an invented avatar or continuous-volume proof.
	var region:=AABB(Vector3(-.28,.15,-7.90),Vector3(.56,.50,.26))
	var geometry:=triangles(region.grow(.004))
	var segments: Array=[];var evidence: Array=[];var clear:=true
	for y in [.15,.40,.65]:
		for z in [-7.90,-7.77,-7.64]:segments.append([Vector3(-.28,y,z),Vector3(.28,y,z)])
		for x in [-.28,0.0,.28]:segments.append([Vector3(x,y,-7.90),Vector3(x,y,-7.64)])
	for x in [-.28,0.0,.28]:
		for z in [-7.90,-7.77,-7.64]:segments.append([Vector3(x,.15,z),Vector3(x,.65,z)])
	for pair in segments:
		var hits: Array=[]
		var blocked:=hit_segment(pair[0],pair[1],geometry,hits)
		clear=clear and not blocked
		evidence.append({"from":xyz(pair[0]),"to":xyz(pair[1]),"clear":not blocked,"hits":hits})
	var result: Dictionary={"bounds_min":xyz(region.position),"bounds_max":xyz(region.end),"segments":evidence,"clear":clear,"method":"fixed v71 empty-core samples against camera-visible opaque triangles; not a full human volume"}
	check("console preserves sampled seated legwell core",clear,JSON.stringify(result))
	return result

func junction_views() -> void:
	var report: Dictionary={"side_windows":side_window_view(),"cargo_area":readable_area("cargo"),"helm_area":readable_area("helm"),"legwell":legwell_clearance(),"gpu_validated":false}
	var file:=FileAccess.open(t.output_dir.path_join("cockpit-junction-use.json"),FileAccess.WRITE)
	if file!=null:file.store_string(JSON.stringify(report,"\t"))
	else:check("junction evidence file can be written",false,str(FileAccess.get_open_error()))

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
		if side<0:
			forward_view()
			junction_views()
		t.key(KEY_E);await t.frames()
		check("E returns to actual side approach / "+label,not p.seated and p.global_position.distance_to(return_point)<.03)
		body_clearance(g.ship.to_local(return_point),g.ship.to_local(p.global_position),label+" standing return")
		if not await approach([Vector3(0,0,-5.7),Vector3(0,0,-3.6)],label+" exit"):break
	check("inspection preserves mission data and isolated save",g.mission.data==original_data and g.mission.disk_token()==original_token)
	p.seated=false;p.transform=saved.transform;p.camera.transform=saved.camera
	p.velocity=saved.velocity;p.seated_return=saved["return"];p.active=saved.active
	p.test_direction=saved.direction;p.phase=saved.phase
