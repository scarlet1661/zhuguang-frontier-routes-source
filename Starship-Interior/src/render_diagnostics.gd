extends RefCounted
## User-triggered captures of the existing viewport. No save data or input mutation.
## snapshot -> state; all public results contain {ok,path,error}.
const MODES: Array[String]=["baseline","stars_hidden","ssil_off","probes_off","sun_hidden","msaa_off","restored"]
const STABLE_FRAMES:=8
const MAX_STABLE_FRAMES:=12
static var _busy: bool=false

static func snapshot(game: Node) -> Dictionary:
	if not is_instance_valid(game) or not game.is_inside_tree():return {"ok":false,"path":"","error":"Game is not in a scene tree"}
	var tree: SceneTree=game.get_tree()
	var viewport: Viewport=game.get_viewport()
	var camera: Camera3D=viewport.get_camera_3d()
	var state: Dictionary={"ok":true,"path":"","error":"","game":game,"tree":tree,"window":game.get_window(),"viewport":viewport,"camera":camera,"camera_pose":camera.global_transform if is_instance_valid(camera) else Transform3D.IDENTITY,"paused":tree.paused,"msaa_3d":viewport.msaa_3d,"viewport_size":viewport.get_visible_rect().size,"stars":[],"environments":[],"probes":[],"suns":[],"aborted":false,"abort_error":"","guards":[],"draw_count":0}
	var seen_environments: Dictionary={}
	var pending: Array[Node]=[game]
	while not pending.is_empty():
		var node: Node=pending.pop_back()
		if node is MultiMeshInstance3D and node.name=="SkyStars":state.stars.append({"object":node,"visible":node.visible})
		elif node is WorldEnvironment and node.environment!=null:
			var environment: Environment=node.environment
			if not seen_environments.has(environment.get_instance_id()):
				seen_environments[environment.get_instance_id()]=true
				state.environments.append({"object":environment,"ssil_enabled":environment.ssil_enabled})
		elif node is ReflectionProbe:state.probes.append({"object":node,"intensity":node.intensity})
		elif node is DirectionalLight3D:state.suns.append({"object":node,"visible":node.visible})
		for child in node.get_children():pending.append(child)
	return state

static func _restore_visuals(state: Dictionary) -> void:
	for entry in state.get("stars",[]):
		if is_instance_valid(entry.object):entry.object.visible=entry.visible
	for entry in state.get("environments",[]):
		if is_instance_valid(entry.object):entry.object.ssil_enabled=entry.ssil_enabled
	for entry in state.get("probes",[]):
		if is_instance_valid(entry.object):entry.object.intensity=entry.intensity
	for entry in state.get("suns",[]):
		if is_instance_valid(entry.object):entry.object.visible=entry.visible
	if is_instance_valid(state.get("viewport")):state.viewport.msaa_3d=state.msaa_3d

static func apply_mode(state: Dictionary, mode: String) -> Dictionary:
	if not state.get("ok",false):return {"ok":false,"path":"","error":"Invalid diagnostic snapshot"}
	# Restore only visual values here. capture owns the temporary scene pause.
	_restore_visuals(state)
	if not mode in MODES:return {"ok":false,"path":"","error":"Unknown diagnostic mode: "+mode}
	if mode=="stars_hidden":
		for entry in state.stars:
			if is_instance_valid(entry.object):entry.object.visible=false
	elif mode=="ssil_off":
		for entry in state.environments:
			if is_instance_valid(entry.object):entry.object.ssil_enabled=false
	elif mode=="probes_off":
		for entry in state.probes:
			if is_instance_valid(entry.object):entry.object.intensity=0.0
	elif mode=="sun_hidden":
		for entry in state.suns:
			if is_instance_valid(entry.object):entry.object.visible=false
	elif mode=="msaa_off":
		if is_instance_valid(state.viewport):state.viewport.msaa_3d=Viewport.MSAA_DISABLED
	return {"ok":true,"path":"","error":""}

static func restore(state: Dictionary) -> Dictionary:
	if not state.get("ok",false):return {"ok":false,"path":"","error":"Invalid diagnostic snapshot"}
	_restore_visuals(state)
	if is_instance_valid(state.get("tree")):state.tree.paused=state.paused
	return {"ok":true,"path":"","error":""}

static func _abort(state: Dictionary, reason: String) -> void:
	if not state.aborted:
		state.aborted=true
		state.abort_error=reason
	# Signals still run when the SceneTree is paused. Restore immediately, even if
	# the capture coroutine will not resume because the window/tree is closing.
	restore(state)

static func _guard(state: Dictionary, object: Object, signal_name: StringName, callback: Callable) -> void:
	var error: Error=object.connect(signal_name,callback)
	if error!=OK:
		_abort(state,"Cannot guard diagnostic lifetime: "+str(signal_name))
		return
	state.guards.append({"object":object,"signal_name":signal_name,"callback":callback})

static func _disconnect_guards(state: Dictionary) -> void:
	for entry in state.guards:
		if is_instance_valid(entry.object) and entry.object.is_connected(entry.signal_name,entry.callback):entry.object.disconnect(entry.signal_name,entry.callback)
	state.guards.clear()

static func _context_error(state: Dictionary) -> String:
	if state.aborted:return state.abort_error
	if not is_instance_valid(state.game) or not state.game.is_inside_tree():return "Game scene exited"
	if not is_instance_valid(state.viewport) or not is_instance_valid(state.window):return "Capture viewport exited"
	if not state.window.has_focus():return "Capture cancelled because the window lost focus"
	if not is_instance_valid(state.camera) or state.viewport.get_camera_3d()!=state.camera:return "Active camera changed"
	if not state.camera.global_transform.is_equal_approx(state.camera_pose):return "Camera pose changed"
	if state.viewport.get_visible_rect().size!=state.viewport_size:return "Viewport size changed"
	return ""

static func _xyz(vector: Vector3) -> Array:
	return [vector.x,vector.y,vector.z]

static func _xyzw(vector: Vector4) -> Array:
	return [vector.x,vector.y,vector.z,vector.w]

static func _camera_metadata(state: Dictionary) -> Dictionary:
	var camera: Camera3D=state.camera
	var projection: Projection=camera.get_camera_projection()
	return {"position":_xyz(camera.global_position),"basis_columns":[_xyz(camera.global_basis.x),_xyz(camera.global_basis.y),_xyz(camera.global_basis.z)],"projection_columns":[_xyzw(projection.x),_xyzw(projection.y),_xyzw(projection.z),_xyzw(projection.w)],"projection_kind":camera.projection,"fov":camera.fov,"near":camera.near,"far":camera.far,"keep_aspect":camera.keep_aspect,"viewport_size":[state.viewport_size.x,state.viewport_size.y],"rendering_method":RenderingServer.get_current_rendering_method(),"display_backend":DisplayServer.get_name()}

static func _write_metadata(path: String, metadata: Dictionary) -> Error:
	var file: FileAccess=FileAccess.open(path.path_join("metadata.json"),FileAccess.WRITE)
	if file==null:return FileAccess.get_open_error()
	file.store_string(JSON.stringify(metadata,"\t"))
	var error: Error=file.get_error()
	file.close()
	return error

static func _finish(state: Dictionary, path: String, error: String, metadata: Dictionary) -> Dictionary:
	restore(state)
	_disconnect_guards(state)
	metadata["ok"]=error.is_empty()
	metadata["error"]=error
	metadata["restoration_attempted"]=true
	if not path.is_empty():
		var write_error: Error=_write_metadata(path,metadata)
		if write_error!=OK:
			error+=("; " if not error.is_empty() else "")+"Cannot write metadata: "+str(write_error)
	_busy=false
	return {"ok":error.is_empty(),"path":path,"error":error}

static func capture(game: Node) -> Dictionary:
	# Reject before a snapshot, scene mutation or filesystem operation. Tests may
	# exercise snapshot/apply/restore headlessly, but capture never renders there.
	if DisplayServer.get_name().to_lower()=="headless":return {"ok":false,"path":"","error":"GPU diagnostics require the user's visible game window"}
	if _busy:return {"ok":false,"path":"","error":"A diagnostic capture is already running"}
	_busy=true
	var state: Dictionary=snapshot(game)
	if not state.ok:
		_busy=false
		return {"ok":false,"path":"","error":state.error}
	var context_error: String=_context_error(state)
	if not context_error.is_empty():return _finish(state,"",context_error,{})
	var metadata: Dictionary={"schema_version":1,"camera":_camera_metadata(state),"modes":[],"original_paused":state.paused,"original_msaa_3d":state.msaa_3d,"captured_object_counts":{"stars":state.stars.size(),"environments":state.environments.size(),"probes":state.probes.size(),"suns":state.suns.size()}}
	_guard(state,state.window,&"focus_exited",func():_abort(state,"Capture cancelled because the window lost focus"))
	_guard(state,state.window,&"close_requested",func():_abort(state,"Capture cancelled because the window is closing"))
	_guard(state,state.game,&"tree_exiting",func():_abort(state,"Capture cancelled because the game scene exited"))
	_guard(state,state.window,&"tree_exiting",func():_abort(state,"Capture cancelled because the viewport exited"))
	_guard(state,RenderingServer,&"frame_post_draw",func():state.draw_count=int(state.draw_count)+1)
	if state.aborted:return _finish(state,"",state.abort_error,metadata)
	var stamp: String=Time.get_datetime_string_from_system().replace(":","-")+"-"+str(Time.get_ticks_usec())
	var path: String=OS.get_user_data_dir().path_join("screenshots").path_join("diagnostic-"+stamp)
	if DirAccess.dir_exists_absolute(path):return _finish(state,"","Diagnostic directory already exists",metadata)
	var directory_error: Error=DirAccess.make_dir_recursive_absolute(path)
	if directory_error!=OK:return _finish(state,"","Cannot create diagnostic directory: "+str(directory_error),metadata)
	state.tree.paused=true
	for mode in MODES:
		context_error=_context_error(state)
		if not context_error.is_empty():return _finish(state,path,context_error,metadata)
		var applied: Dictionary=apply_mode(state,mode)
		if not applied.ok:return _finish(state,path,applied.error,metadata)
		state.draw_count=0
		var stable: bool=false
		for frame in MAX_STABLE_FRAMES:
			await state.tree.process_frame
			context_error=_context_error(state)
			if not context_error.is_empty():return _finish(state,path,context_error,metadata)
			if frame+1>=STABLE_FRAMES and state.draw_count>=6:
				stable=true
				break
		if not stable:return _finish(state,path,"No stable rendered frame for mode: "+mode,metadata)
		var texture: ViewportTexture=state.viewport.get_texture()
		if texture==null:return _finish(state,path,"Viewport texture is unavailable",metadata)
		var image: Image=texture.get_image()
		if image==null or image.is_empty():return _finish(state,path,"Viewport image is empty",metadata)
		var filename: String=mode+".png"
		var image_error: Error=image.save_png(path.path_join(filename))
		if image_error!=OK:return _finish(state,path,"Cannot write "+filename+": "+str(image_error),metadata)
		metadata.modes.append({"mode":mode,"file":filename,"rendered_frames":state.draw_count})
	return _finish(state,path,"",metadata)
