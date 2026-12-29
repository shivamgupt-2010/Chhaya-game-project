extends Node3D
## First-person explorer for Jalmandal with deck/terrain height queries, colliders, and lamp toggle.

const WALK_SPEED := 5.6
const SPRINT_SPEED := 10.2
const BOAT_SPEED := 15.0
const EYE_HEIGHT := 1.70
const PLAYER_RADIUS := 0.48
const MOUSE_SENS := 0.0024

var yaw := 0.0
var pitch := 0.0
var lamp_on := false
var boat_mode := false
var world_ref: Node = null
var cam: Camera3D = null
var lamp: OmniLight3D = null


func _ready() -> void:
	cam = Camera3D.new()
	cam.fov = 66.0
	cam.far = 5200.0
	cam.position = Vector3(0.0, EYE_HEIGHT, 0.0)
	add_child(cam)
	lamp = OmniLight3D.new()
	lamp.light_color = Color("#ffcf9a")
	lamp.light_energy = 0.0
	lamp.omni_range = 16.0
	lamp.omni_attenuation = 1.6
	cam.add_child(lamp)
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= event.relative.x * MOUSE_SENS
		pitch = clampf(pitch - event.relative.y * MOUSE_SENS, -1.25, 1.25)
		rotation.y = yaw
		cam.rotation.x = pitch
	elif event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			else:
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_F:
			lamp_on = not lamp_on
			lamp.light_energy = 3.2 if lamp_on else 0.0
		elif event.keycode == KEY_B:
			boat_mode = not boat_mode
		elif event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(delta: float) -> void:
	var move := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move.y += 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move.y -= 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move.x += 1.0
	if move.length_squared() > 0.0:
		move = move.normalized()
		var base_sp := BOAT_SPEED if boat_mode else WALK_SPEED
		var speed := base_sp * (1.8 if Input.is_key_pressed(KEY_SHIFT) else 1.0)
		var fwd := Vector3(-sin(yaw), 0.0, -cos(yaw))
		var right := Vector3(cos(yaw), 0.0, -sin(yaw))
		var step_vec := (fwd * move.y + right * move.x) * speed * delta
		var nx := clampf(global_position.x + step_vec.x, -995.0, 995.0)
		var nz := clampf(global_position.z + step_vec.z, -995.0, 995.0)
		if boat_mode:
			if world_ref != null and world_ref.ground_y(nx, nz) < 0.35:
				global_position.x = nx
				global_position.z = nz
		elif world_ref != null and world_ref.can_walk(nx, nz, global_position.y, PLAYER_RADIUS):
			global_position.x = nx
			global_position.z = nz
	if boat_mode:
		global_position.y = lerpf(global_position.y, 0.25, clampf(delta * 8.0, 0.0, 1.0))
	elif world_ref != null:
		var sy: float = world_ref.surface_y(global_position.x, global_position.z)
		global_position.y = lerpf(global_position.y, sy, clampf(delta * 10.0, 0.0, 1.0))
