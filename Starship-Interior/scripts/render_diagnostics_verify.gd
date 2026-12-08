extends RefCounted
## GAME-012: synthetic-only diagnostic isolation/restoration checks.
## No native window, OS input, user save, real game render-state mutation or GPU claim.

class SyntheticPlayer extends Node3D:
	var camera: Camera3D

class SyntheticFlight extends Node3D:
	var sky: Node3D
	var world: Node3D

class SyntheticGame extends Node3D:
	var ship: Node3D
	var flight: SyntheticFlight
	var player: SyntheticPlayer
	var auto_mode: bool=true
	var mission_reads: int=0
	var mission: Variant:
		get:
			mission_reads+=1
			return null

func fixture(tree: SceneTree, variant: bool) -> Dictionary:
	var viewport:=SubViewport.new();viewport.own_world_3d=true;viewport.size=Vector2i(64,48)
	viewport.msaa_3d=Viewport.MSAA_4X if variant else Viewport.MSAA_2X
	tree.root.add_child(viewport)
	var game:=SyntheticGame.new();game.name="SyntheticDiagnostics";viewport.add_child(game)
	game.ship=Node3D.new();game.ship.name="SyntheticShip";game.add_child(game.ship)
	game.player=SyntheticPlayer.new();game.add_child(game.player)
	game.player.camera=Camera3D.new();game.player.add_child(game.player.camera)
	game.player.position=Vector3(2,3,4);game.player.camera.rotation=Vector3(.12,-.21,.03)
	game.flight=SyntheticFlight.new();game.add_child(game.flight)
	game.flight.sky=Node3D.new();game.flight.add_child(game.flight.sky)
	game.flight.world=Node3D.new();game.flight.add_child(game.flight.world)
	var stars:=MultiMeshInstance3D.new();stars.name="SkyStars";stars.visible=not variant
	var mm:=MultiMesh.new();mm.transform_format=MultiMesh.TRANSFORM_3D;mm.mesh=SphereMesh.new();mm.instance_count=2
	mm.set_instance_transform(0,Transform3D(Basis.IDENTITY,Vector3(450,20,-100)))
	mm.set_instance_transform(1,Transform3D(Basis.IDENTITY,Vector3(-450,30,-200)))
	stars.multimesh=mm;game.flight.sky.add_child(stars)
	var environments: Array=[];var probes: Array=[];var suns: Array=[]
	var environment:=WorldEnvironment.new();environment.name="SyntheticEnvironment"
	environment.environment=Environment.new();environment.environment.ssil_enabled=not variant
	environment.environment.glow_enabled=true;environment.environment.glow_intensity=.27
	game.ship.add_child(environment);environments.append(environment)
	for index in 2:
		var probe:=ReflectionProbe.new();probe.name="SyntheticProbe"+str(index)
		probe.visible=variant if index==0 else not variant;probe.intensity=.23+index*.41
		probe.size=Vector3(5+index,8,11);probe.cull_mask=8;probe.reflection_mask=2
		game.ship.add_child(probe);probes.append(probe)
		var sun:=DirectionalLight3D.new();sun.name="SyntheticSun"+str(index)
		sun.visible=not variant if index==0 else variant;sun.light_energy=.43+index*.82;sun.shadow_enabled=index==0
		game.ship.add_child(sun);suns.append(sun)
	var decoy:=MeshInstance3D.new();decoy.name="UnrelatedOpaqueMesh";decoy.mesh=BoxMesh.new();game.ship.add_child(decoy)
	var neighbor:=Node3D.new();neighbor.name="UnrelatedSibling";viewport.add_child(neighbor)
	var neighbor_viewport:=SubViewport.new();neighbor_viewport.own_world_3d=true;neighbor_viewport.msaa_3d=Viewport.MSAA_8X;neighbor.add_child(neighbor_viewport)
	var neighbor_environment:=WorldEnvironment.new();neighbor_environment.environment=Environment.new();neighbor_environment.environment.ssil_enabled=true;neighbor_viewport.add_child(neighbor_environment)
	var neighbor_probe:=ReflectionProbe.new();neighbor_probe.intensity=.81;neighbor.add_child(neighbor_probe)
	var neighbor_stars:=MultiMeshInstance3D.new();neighbor_stars.name="SkyStars";neighbor_stars.multimesh=mm;neighbor.add_child(neighbor_stars)
	return {"viewport":viewport,"game":game,"stars":stars,"environments":environments,"probes":probes,"suns":suns,"decoy":decoy,"neighbor_viewport":neighbor_viewport,"neighbor_environment":neighbor_environment,"neighbor_probe":neighbor_probe,"neighbor_stars":neighbor_stars}

func observe(tree: SceneTree, sample: Dictionary) -> Dictionary:
	var result: Dictionary={"paused":tree.paused,"msaa":sample.viewport.msaa_3d,"stars_visible":sample.stars.visible,"stars_count":sample.stars.multimesh.instance_count,"visible_star_count":sample.stars.multimesh.visible_instance_count,"ssil":[],"probe_visible":[],"probe_intensity":[],"sun_visible":[],"sun_energy":[],"mission_reads":sample.game.mission_reads,"preserved":{"player_transform":str(sample.game.player.transform),"camera_transform":str(sample.game.player.camera.transform),"camera_fov":sample.game.player.camera.fov,"decoy_visible":sample.decoy.visible,"decoy_transform":str(sample.decoy.transform),"star_transforms":[str(sample.stars.multimesh.get_instance_transform(0)),str(sample.stars.multimesh.get_instance_transform(1))],"glow":[],"probe_bounds":[],"probe_masks":[],"sun_shadows":[],"sibling_environment_ssil":sample.neighbor_environment.environment.ssil_enabled,"sibling_probe_intensity":sample.neighbor_probe.intensity,"sibling_probe_visible":sample.neighbor_probe.visible,"sibling_stars_visible":sample.neighbor_stars.visible,"sibling_viewport_msaa":sample.neighbor_viewport.msaa_3d}}
	for environment in sample.environments:
		result.ssil.append(environment.environment.ssil_enabled)
		result.preserved.glow.append([environment.environment.glow_enabled,environment.environment.glow_intensity])
	for probe in sample.probes:
		result.probe_visible.append(probe.visible);result.probe_intensity.append(probe.intensity)
		result.preserved.probe_bounds.append(str(probe.size));result.preserved.probe_masks.append([probe.cull_mask,probe.reflection_mask])
	for sun in sample.suns:
		result.sun_visible.append(sun.visible);result.sun_energy.append(sun.light_energy);result.preserved.sun_shadows.append(sun.shadow_enabled)
	return result

func snapshot_is_scoped(state: Dictionary, sample: Dictionary) -> bool:
	# Check scope before applying the unmodified snapshot. A future regression
	# fails safely here, rather than mutating the adjacent game/viewport fixtures.
	var owned: Dictionary={"stars":[sample.stars],"environments":[],"probes":sample.probes,"suns":sample.suns}
	for environment in sample.environments:owned.environments.append(environment.environment)
	for key in owned:
		if state.get(key,[]).size()!=owned[key].size():return false
		for entry in state.get(key,[]):
			if not entry.object in owned[key]:return false
	return state.get("viewport")==sample.viewport

func expected_mode(before: Dictionary, mode: String) -> Dictionary:
	var expected: Dictionary=before.duplicate(true)
	if mode=="stars_hidden":expected.stars_visible=false
	elif mode=="ssil_off":expected.ssil.fill(false)
	elif mode=="probes_off":expected.probe_intensity.fill(0.0)
	elif mode=="sun_hidden":expected.sun_visible.fill(false)
	elif mode=="msaa_off":expected.msaa=Viewport.MSAA_DISABLED
	return expected

func main_shift_f12(harness: SceneTree, early_rejection: bool) -> Dictionary:
	var game: Node=harness.game
	if not early_rejection or not game.has_method("capture_render_diagnostics"):
		harness.check("render diagnostics / real main Shift+F12 hook is available after safe headless rejection",false);return {"passed":false}
	if game.render_diagnostics_busy or game.mission_ui.panel.visible:
		harness.check("render diagnostics / main hook starts idle with closed modal",false);return {"passed":false}
	var saved: Dictionary={"auto_mode":game.auto_mode,"busy":game.render_diagnostics_busy,"message":game.message,"message_time":game.message_time,"player_pose":game.player.transform,"camera_pose":game.player.camera.transform,"mission_data":game.mission.data.duplicate(true),"paused":harness.paused}
	var event:=InputEventKey.new();event.physical_keycode=KEY_F12;event.keycode=KEY_F12;event.pressed=true;event.shift_pressed=true
	var row: Dictionary={"method":"direct engine-local InputEventKey, never OS input; no plain F12","attempts":[]}
	game.auto_mode=false
	# Both calls must reach the real hook. A headless early return must not leave
	# the main-level busy guard latched and silently ignore the second request.
	for attempt in 2:
		game.message="synthetic headless diagnostic hook marker"
		game._unhandled_input(event)
		var passed: bool=not game.render_diagnostics_busy and game.message.contains("visible game window") and game.player.transform==saved.player_pose and game.player.camera.transform==saved.camera_pose and game.mission.data==saved.mission_data and harness.paused==saved.paused
		row.attempts.append({"attempt":attempt,"passed":passed,"busy_after":game.render_diagnostics_busy,"message":game.message})
		harness.check("render diagnostics / real Shift+F12 headless refusal releases busy / "+str(attempt),passed)
	game.auto_mode=saved.auto_mode;game.render_diagnostics_busy=saved.busy;game.message=saved.message;game.message_time=saved.message_time
	row.passed=true
	for attempt in row.attempts:row.passed=row.passed and attempt.passed
	harness.check("render diagnostics / main auto mode and transient notification restored",game.auto_mode==saved.auto_mode and game.message==saved.message and game.message_time==saved.message_time)
	return row

func run(harness: SceneTree) -> void:
	if DisplayServer.get_name()!="headless" or not "--logic-only" in OS.get_cmdline_user_args() or not harness.game.auto_mode or not harness.game.mission.path.begins_with("res://artifacts/"):
		harness.check("render diagnostics / approved isolated headless fixture",false);return
	if not ResourceLoader.exists("res://src/render_diagnostics.gd"):
		harness.check("render diagnostics / ART module is present",false);return
	var diagnostics=load("res://src/render_diagnostics.gd")
	var required: Array=["snapshot","apply_mode","restore","capture"]
	var available: Array=[]
	for method in diagnostics.get_script_method_list():available.append(str(method.name))
	for name in required:
		if not name in available:harness.check("render diagnostics / agreed public method exists / "+name,false);return
	var original_paused: bool=harness.paused
	var real_viewport_msaa: int=harness.viewport.msaa_3d
	var report: Dictionary={"schemaVersion":1,"task":"GAME-012","method":"synthetic nodes only; unmodified actual snapshot, public API, no GPU pixels","gpuValidated":false,"cases":[]}
	# Probe null first: even if a future regression removes the headless guard,
	# snapshot(null) cannot reach screenshot directory creation. Do not invoke
	# capture with a live fixture unless this proves the early headless branch.
	var initial_files: PackedStringArray=DirAccess.get_files_at(harness.output_dir)
	initial_files.sort()
	var rejected: Dictionary=await diagnostics.capture(null)
	var early_rejection: bool=not rejected.get("ok",true) and rejected.get("path","unexpected")=="" and str(rejected.get("error","")).contains("visible game window")
	harness.check("render diagnostics / headless capture rejects before even snapshotting a game",early_rejection,JSON.stringify(rejected))
	for case_index in 3:
		var sample: Dictionary=fixture(harness,case_index==1)
		if case_index==2:sample.viewport.msaa_3d=Viewport.MSAA_DISABLED
		harness.paused=case_index==1
		var before: Dictionary=observe(harness,sample)
		var state: Dictionary=diagnostics.snapshot(sample.game)
		var read_only: bool=observe(harness,sample)==before
		harness.check("render diagnostics / snapshot is read-only / "+str(case_index),state.get("ok",false) and read_only)
		if not state.get("ok",false):sample.viewport.free();harness.paused=original_paused;continue
		var owned_complete: bool=state.stars.size()==1 and state.environments.size()==1 and state.probes.size()==2 and state.suns.size()==2 and state.viewport==sample.viewport
		harness.check("render diagnostics / actual snapshot finds owned synthetic targets / "+str(case_index),owned_complete)
		var scoped: bool=snapshot_is_scoped(state,sample)
		harness.check("render diagnostics / snapshot excludes sibling games, environments and probes / "+str(case_index),scoped)
		if not scoped:sample.viewport.free();harness.paused=original_paused;continue
		var row: Dictionary={"case":case_index,"before":before,"modes":[]}
		# Deliberately chain modes without restore calls. Each mode must first
		# restore its snapshot; 'off' may not leak into the next baseline/class.
		for mode in ["baseline","stars_hidden","ssil_off","probes_off","sun_hidden","msaa_off","restored"]:
			var applied: Dictionary=diagnostics.apply_mode(state,mode)
			var actual: Dictionary=observe(harness,sample)
			var expected: Dictionary=expected_mode(before,mode)
			var passed: bool=applied.get("ok",false) and actual==expected and harness.viewport.msaa_3d==real_viewport_msaa
			row.modes.append({"mode":mode,"passed":passed,"actual":actual,"result":applied})
			harness.check("render diagnostics / one-class isolation and reset / "+str(case_index)+" / "+mode,passed,"" if passed else JSON.stringify({"expected":expected,"actual":actual}))
		harness.paused=not bool(before.paused)
		diagnostics.apply_mode(state,"stars_hidden")
		var restored: Dictionary=diagnostics.restore(state)
		var first_restore: bool=restored.get("ok",false) and observe(harness,sample)==before
		diagnostics.restore(state)
		harness.check("render diagnostics / exact original flags, values and pause restore twice / "+str(case_index),first_restore and observe(harness,sample)==before)
		# Exercise ART's actual cancellation helper without emitting window or
		# focus signals, rendering frames, or connecting any native callbacks.
		diagnostics.apply_mode(state,"probes_off")
		harness.paused=true
		diagnostics._abort(state,"synthetic focus loss")
		var cancelled: bool=state.aborted and state.abort_error=="synthetic focus loss" and observe(harness,sample)==before
		row.synthetic_cancel={"passed":cancelled,"aborted":state.aborted,"reason":state.abort_error}
		harness.check("render diagnostics / synthetic cancellation restores visual state and original pause / "+str(case_index),cancelled)
		if early_rejection:
			var capture_before: Dictionary=observe(harness,sample)
			var result: Dictionary=await diagnostics.capture(sample.game)
			var capture_unchanged: bool=not result.get("ok",true) and result.get("path","unexpected")=="" and observe(harness,sample)==capture_before
			row.headless_capture={"result":result,"unchanged":capture_unchanged}
			harness.check("render diagnostics / headless capture leaves synthetic state untouched / "+str(case_index),capture_unchanged)
		row.after=observe(harness,sample)
		report.cases.append(row)
		harness.check("render diagnostics / no mission access / "+str(case_index),sample.game.mission_reads==0)
		sample.viewport.free();harness.paused=original_paused
	report.main_hook=main_shift_f12(harness,early_rejection)
	var final_files: PackedStringArray=DirAccess.get_files_at(harness.output_dir);final_files.sort()
	harness.check("render diagnostics / caller pause, viewport and isolated output restored",harness.paused==original_paused and harness.viewport.msaa_3d==real_viewport_msaa and final_files==initial_files)
	var file:=FileAccess.open(harness.output_dir.path_join("render-diagnostics.json"),FileAccess.WRITE)
	harness.check("render diagnostics / evidence writes only in isolated output",file!=null)
	if file!=null:file.store_string(JSON.stringify(report));file.close()
