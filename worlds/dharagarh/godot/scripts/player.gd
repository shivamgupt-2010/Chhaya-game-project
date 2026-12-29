extends Node3D
## First-person walker for Dharagarh. Mirrors the preview controls:
## desktop — click to capture mouse, WASD/arrows, Shift to run, Esc releases the mouse;
## mobile  — left 45% of the screen is a drag joystick, right side drags to look.
## Ground height comes from the baked height_core.bin (world.ground_at) and obstacles are
## resolved against world.json colliders (world.resolve_collisions), the same data as the preview.

var world  # world.gd root (untyped: dynamic calls to ground_at / resolve_collisions)
var cam: Camera3D
var yaw := 0.0
var pitch := 0.0
var eye_height := 1.7
var walk_speed := 5.2
var run_speed := 8.4
var look_sens := 0.0022
var touch_look_sens := 0.0042
var touch_move := Vector2.ZERO
var bob_time := 0.0

var _move_touch := -1
var _move_origin := Vector2.ZERO
var _look_touch := -1
var _look_last := Vector2.ZERO


func setup(camera: Camera3D, spawn: Vector3, start_yaw: float) -> void:
	cam = camera
	yaw = start_yaw
	pitch = 0.0
	var gy: float = world.ground_at(spawn.x, spawn.z) + eye_height
	global_position = Vector3(spawn.x, gy, spawn.z)
	rotation = Vector3(0.0, yaw, 0.0)
	if cam != null:
		cam.position = Vector3.ZERO
		cam.rotation = Vector3.ZERO


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventMouseMotion:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			var mm := event as InputEventMouseMotion
			yaw -= mm.relative.x * look_sens
			pitch = clampf(pitch - mm.relative.y * look_sens, -1.25, 1.25)
	elif event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and key.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventScreenTouch:
		_handle_touch(event as InputEventScreenTouch)
	elif event is InputEventScreenDrag:
		_handle_drag(event as InputEventScreenDrag)


func _handle_touch(ev: InputEventScreenTouch) -> void:
	if ev.pressed:
		var vw: float = get_viewport().get_visible_rect().size.x
		if ev.position.x < vw * 0.45 and _move_touch < 0:
			_move_touch = ev.index
			_move_origin = ev.position
		elif _look_touch < 0:
			_look_touch = ev.index
			_look_last = ev.position
	else:
		if ev.index == _move_touch:
			_move_touch = -1
			touch_move = Vector2.ZERO
		if ev.index == _look_touch:
			_look_touch = -1


func _handle_drag(ev: InputEventScreenDrag) -> void:
	if ev.index == _move_touch:
		var d: Vector2 = (ev.position - _move_origin) / 64.0
		touch_move = Vector2(clampf(d.x, -1.0, 1.0), clampf(d.y, -1.0, 1.0))
	elif ev.index == _look_touch:
		var dl: Vector2 = ev.position - _look_last
		_look_last = ev.position
		yaw -= dl.x * touch_look_sens
		pitch = clampf(pitch - dl.y * touch_look_sens, -1.25, 1.25)


func _process(delta: float) -> void:
	var move := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move.x += 1.0
	move += touch_move
	if move.length() > 1.0:
		move = move.normalized()
	var running := Input.is_key_pressed(KEY_SHIFT)
	var speed := run_speed if running else walk_speed
	var fwd := Vector2(-sin(yaw), -cos(yaw))
	var right := Vector2(cos(yaw), -sin(yaw))
	var vel := (fwd * (-move.y) + right * move.x) * speed
	var nx := global_position.x + vel.x * delta
	var nz := global_position.z + vel.y * delta
	var solved: Vector2 = world.resolve_collisions(nx, nz, global_position.y - eye_height, 0.38)
	solved.x = clampf(solved.x, -598.0, 598.0)
	solved.y = clampf(solved.y, -598.0, 598.0)
	global_position.x = solved.x
	global_position.z = solved.y
	var bob := 0.0
	if move.length() > 0.05:
		bob_time += delta * (11.0 if running else 8.2)
		bob = sin(bob_time) * (0.045 if running else 0.03)
	var floor_y: float = world.ground_at(solved.x, solved.y)
	# Bridge / raised-terrace / enterable-floor raycast check so player walks on bridges & keep floors!
	var space := get_world_3d().direct_space_state
	if space != null:
		var q := PhysicsRayQueryParameters3D.create(
			Vector3(solved.x, global_position.y + 1.2, solved.y),
			Vector3(solved.x, floor_y - 2.0, solved.y)
		)
		var hit := space.intersect_ray(q)
		if not hit.is_empty():
			floor_y = maxf(floor_y, float((hit["position"] as Vector3).y))
	global_position.y = floor_y + eye_height + bob
	rotation = Vector3(0.0, yaw, 0.0)
	if cam != null:
		cam.rotation = Vector3(pitch, 0.0, 0.0)
		var target_fov := 75.0 if (running and move.length() > 0.1) else 68.0
		cam.fov = lerpf(cam.fov, target_fov, minf(1.0, delta * 7.5))
