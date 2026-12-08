extends CharacterBody3D

var camera: Camera3D
var lamp: SpotLight3D
var active := false
var seated := false
var external_view := false
var look_sensitivity := 0.0022
var test_direction := Vector3.ZERO
var testing := false
var phase := 0.0
var seated_return := Vector3.ZERO

func _ready() -> void:
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.78
	var collider := CollisionShape3D.new()
	collider.shape = capsule
	collider.position.y = 0.92
	add_child(collider)
	floor_snap_length = 0.35
	floor_max_angle = deg_to_rad(48)
	camera = Camera3D.new()
	camera.position.y = 1.68
	camera.fov = 76
	camera.near = 0.06
	camera.far = 1800
	add_child(camera)
	lamp = SpotLight3D.new()
	lamp.light_color = Color(0.78, 0.88, 1.0)
	lamp.light_energy = 2.5
	lamp.spot_range = 18
	lamp.spot_angle = 34
	lamp.shadow_enabled = true
	lamp.visible = false
	camera.add_child(lamp)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and active and not external_view and (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or (seated and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT))):
		rotate_y(-event.relative.x * look_sensitivity)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * look_sensitivity, -1.35, 1.35)

func _physics_process(delta: float) -> void:
	if seated or external_view:
		return
	var direction := Vector3.ZERO
	var speed := 4.1
	if testing:
		direction = test_direction
	elif active and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var axis := Input.get_vector("left", "right", "forward", "back")
		direction = (transform.basis * Vector3(axis.x, 0, axis.y)).normalized()
		if Input.is_action_pressed("sprint"):
			speed = 6.6
		if Input.is_action_just_pressed("jump") and is_on_floor():
			velocity.y = 4.5
	velocity.x = move_toward(velocity.x, direction.x * speed, delta * 22)
	velocity.z = move_toward(velocity.z, direction.z * speed, delta * 22)
	if not is_on_floor():
		velocity.y -= 14.0 * delta
	move_and_slide()
	if active and is_on_floor() and direction.length() > 0.1:
		phase += delta * speed * 2.0
		camera.position.y = 1.68 + sin(phase) * 0.018
	else:
		camera.position.y = lerpf(camera.position.y, 1.68, delta * 10)
	if position.y < -15:
		position = Vector3(1.3, 0.1, -0.2)
		velocity = Vector3.ZERO

func face(target: Vector3) -> void:
	look_at(Vector3(target.x, global_position.y, target.z), Vector3.UP)
	camera.rotation.x = 0

func sit(at: Vector3) -> void:
	seated_return = global_position
	seated = true
	global_position = at
	rotation = Vector3.ZERO
	camera.rotation = Vector3.ZERO
	camera.position.y = 1.75

func stand() -> void:
	seated = false
	global_position = seated_return
	camera.position.y = 1.68
