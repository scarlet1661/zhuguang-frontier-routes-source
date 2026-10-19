extends SceneTree

var game: Node3D
var checks: Array = []
var failed := false

func _initialize() -> void:
	call_deferred("run")

func record(name_text: String, success: bool, detail: String = "") -> void:
	checks.append({"check":name_text,"passed":success,"detail":detail})
	print(("PASS " if success else "FAIL ")+name_text+" "+detail)
	failed = failed or not success

func walk(target: Vector3, title: String, max_frames: int = 850) -> bool:
	var p: CharacterBody3D = game.player
	for i in max_frames:
		var offset := target-p.global_position
		offset.y = 0
		if offset.length() < 0.24:
			p.test_direction = Vector3.ZERO
			for j in 8: await physics_frame
			record(title,true,str(p.global_position))
			return true
		p.test_direction = offset.normalized()
		await physics_frame
	p.test_direction = Vector3.ZERO
	record(title,false,"target="+str(target)+" actual="+str(p.global_position))
	return false

func run() -> void:
	game = load("res://src/main.tscn").instantiate()
	root.add_child(game)
	game.auto_mode = true
	game.player.testing = true
	game.hud.menu.hide()
	Engine.time_scale = 3.0
	for i in 10: await physics_frame
	record("spawn supported on boarding deck",game.player.is_on_floor())
	var route := [
		[Vector3(8,0,-18),"walk exterior boarding gantry"],
		[Vector3(3,0,-18),"enter via automatic airlock"],
		[Vector3(0,0,-18),"equipment vestibule"],
		[Vector3(0,0,-24),"pass automatic bridge door"],
		[Vector3(-2.2,0,-26.9),"approach pilot seat"]]
	for item in route:
		if not await walk(item[0],item[1]): return finish()
	game.interact()
	record("sit in pilot seat",game.player.seated)
	game.interact()
	record("leave pilot seat",not game.player.seated)
	route = [
		[Vector3(0,0,-24),"return bridge aisle"],
		[Vector3(0,0,-18),"exit bridge door"],
		[Vector3(0,0,-10.4),"main crew passage"],
		[Vector3(-3.1,0,-10.4),"enter sleeping cabin"],
		[Vector3(-7,0,-10),"reach four bunks"],
		[Vector3(-3.1,0,-10.4),"exit sleeping cabin"],
		[Vector3(0,0,-10.4),"return main passage"],
		[Vector3(7,0,-10.4),"enter washroom"],
		[Vector3(0,0,-10.4),"exit washroom"],
		[Vector3(0,0,4.5),"walk into commons"],
		[Vector3(-5,0,4.5),"walk around pool table"],
		[Vector3(0,0,4.5),"return commons aisle"],
		[Vector3(5,0,4.5),"reach galley dining area"],
		[Vector3(0,0,4.5),"return to cargo route"],
		[Vector3(0,0,8.5),"enter cargo observation gallery"],
		[Vector3(8.5,0,8.5),"turn to starboard gallery"],
		[Vector3(8.5,0,21.5),"cross full cargo gallery"],
		[Vector3(0,0,21.5),"aft gallery"],
		[Vector3(0,0,26.6),"enter engineering"],
		[Vector3(4.9,0,26.6),"reach power console"]]
	for item in route:
		if not await walk(item[0],item[1]): return finish()
	game.interact()
	record("emergency lighting enabled",game.ship.emergency)
	game.interact()
	record("normal lighting restored",not game.ship.emergency)
	route = [
		[Vector3(0,0,26.6),"engineering central aisle"],
		[Vector3(0,0,34.5),"enter aft observation cabin"],
		[Vector3(3.5,0,35),"approach docked snub console"]]
	for item in route:
		if not await walk(item[0],item[1]): return finish()
	game.interact()
	record("snub status interaction",game.message.contains("雨燕"))
	route = [
		[Vector3(0,0,34.5),"observation return"],
		[Vector3(0,0,21.5),"engineering return"],
		[Vector3(8.5,0,21.5),"starboard return"],
		[Vector3(8.5,0,8.5),"gallery return"],
		[Vector3(-8.5,0,8.5),"reach port cargo ramp"],
		[Vector3(-8.5,-3,19.4),"descend cargo ramp"],
		[Vector3(-5.3,-3,19),"enter lower cargo deck"]]
	for item in route:
		if not await walk(item[0],item[1]): return finish()
	record("lower cargo deck elevation",absf(game.player.position.y+3)<0.2,str(game.player.position))
	route = [
		[Vector3(-8.5,-3,19.4),"return to ramp base"],
		[Vector3(-8.5,0,8.5),"ascend cargo ramp"],
		[Vector3(0,0,8.5),"back to main deck"],
		[Vector3(0,0,-18),"full return through habitation"],
		[Vector3(15,0,-18),"exit back to exterior platform"]]
	for item in route:
		if not await walk(item[0],item[1]): return finish()
	# Collision check against an exterior safety rail using the real controller.
	await walk(Vector3(22,0,-18),"return to original boarding area")
	game.player.test_direction = Vector3(0,0,-1)
	for i in 180: await physics_frame
	game.player.test_direction = Vector3.ZERO
	record("deck safety rail blocks walking off edge",game.player.position.z > -27 and game.player.is_on_floor(),str(game.player.position))
	game.player.testing = false
	game.pause()
	record("pause releases mouse",Input.mouse_mode==Input.MOUSE_MODE_VISIBLE and not game.player.active)
	var e := InputEventKey.new()
	e.physical_keycode = KEY_ESCAPE
	e.pressed = true
	game._unhandled_input(e)
	record("escape resumes exploration",game.player.active and not game.hud.menu.visible)
	e.physical_keycode = KEY_M
	game._unhandled_input(e)
	record("deck map opens and stops movement",game.hud.map_open and not game.player.active)
	game._unhandled_input(e)
	record("deck map closes",not game.hud.map_open and game.player.active)
	record("all nine interior regions visited",game.visited.size()==9,str(game.visited.keys()))
	finish()

func finish() -> void:
	var file := FileAccess.open("res://artifacts/verification.json",FileAccess.WRITE)
	file.store_string(JSON.stringify({"engine":Engine.get_version_info().string,"passed":not failed,"checks":checks,"method":"Real CharacterBody3D physics traversal, no OS keyboard or mouse input; no route teleportation."},"\t"))
	file.close()
	quit(1 if failed else 0)
