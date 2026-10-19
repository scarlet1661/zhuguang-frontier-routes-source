extends Node3D
var game: Node3D
var camera: Camera3D
var external:=false
var orbit_yaw:=-.68
var elevation:=.36
var distance:=31.0
var dragging:=false

func _ready() -> void:
	camera=Camera3D.new()
	camera.fov=52
	camera.near=.15
	camera.far=30000
	add_child(camera)
	update_camera()
	game.player.camera.make_current()

func update_camera() -> void:
	var center:=Vector3(0,1,0)
	camera.position=center+Vector3(sin(orbit_yaw)*cos(elevation),sin(elevation),-cos(orbit_yaw)*cos(elevation))*distance
	if is_instance_valid(game.flight):camera.position=game.flight.hangar_camera(camera.position)
	camera.look_at(center)

func set_external(value: bool) -> void:
	external=value
	dragging=false
	game.player.external_view=value
	game.player.velocity=Vector3.ZERO
	game.flight.stop_inputs()
	if value: camera.make_current()
	else:
		game.player.camera.make_current()
		if not game.player.seated: game.flight.leave_seat()
	if not game.auto_mode:
		Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if value or game.player.seated or not game.player.active else Input.MOUSE_MODE_CAPTURED

func _unhandled_input(event: InputEvent) -> void:
	if not external or game.flight.blocked():
		dragging=false
		return
	if event is InputEventMouseButton:
		if event.button_index==MOUSE_BUTTON_RIGHT: dragging=event.pressed
		if event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP,MOUSE_BUTTON_WHEEL_DOWN]:
			distance=clampf(distance*(.9 if event.button_index==MOUSE_BUTTON_WHEEL_UP else 1.1),22,160)
			update_camera()
	if event is InputEventMouseMotion and dragging:
		orbit_yaw-=event.relative.x*.006
		elevation=clampf(elevation+event.relative.y*.006,-1.25,1.25)
		update_camera()

func _process(_delta: float) -> void:
	update_camera()
	if game.flight.blocked(): dragging=false
	for glow in game.ship.exhausts:
		var lit: bool=game.flight.dock.is_empty()
		glow.visible=lit
		glow.scale=Vector3.ONE*(.7+game.flight.speed/600.0)
