extends Node3D
## CHHAYA — Unified Cross-Kingdom Living Fauna & Ecosystem Manager
## Drives birds (thermal soarers + flocks), mammals (graze/patrol/startle-flee),
## aquatic fish schools, butterflies, dusk fireflies & spatial 3D wildlife audio
## across Dharagarh, Jalmandal, Agnikund & Vayushikhar from one manifest JSON!

const DEFAULT_MODEL_DIR := "res://../../shared/fauna/models/"
const DEFAULT_AUDIO_DIR := "res://../../shared/fauna/audio/"

var _manifest: Dictionary = {}
var _model_cache: Dictionary = {}
var _audio_cache: Dictionary = {}
var _soarers: Array = []
var _grazers: Array = []
var _swimmers: Array = []
var _audio_3d: Array = []
var _day_audio: AudioStreamPlayer
var _night_audio: AudioStreamPlayer
var _fireflies: CPUParticles3D
var _clock := 0.0
var _raining := false
var _night := false
var _ground_fn: Callable


func setup(manifest_path: String, ground_cb: Callable = Callable()) -> void:
	_ground_fn = ground_cb
	if not FileAccess.file_exists(manifest_path):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	_manifest = parsed as Dictionary
	_spawn_fauna()
	_setup_audio()
	_spawn_fireflies()


func _load_model(species: String) -> Node3D:
	if _model_cache.has(species):
		return _model_cache[species] as Node3D
	var p := DEFAULT_MODEL_DIR + species + ".glb"
	if not FileAccess.file_exists(p):
		_model_cache[species] = null
		return null
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(p, st) != OK:
		_model_cache[species] = null
		return null
	var sc := doc.generate_scene(st) as Node3D
	_model_cache[species] = sc
	return sc


func _load_wav(fn: String) -> AudioStream:
	if _audio_cache.has(fn):
		return _audio_cache[fn] as AudioStream
	var p := DEFAULT_AUDIO_DIR + fn
	if not FileAccess.file_exists(p):
		return null
	var s := load(p) as AudioStream
	_audio_cache[fn] = s
	return s


func _ground_y(x: float, z: float, fallback: float) -> float:
	if _ground_fn.is_valid():
		return float(_ground_fn.call(x, z))
	return fallback


func _spawn_fauna() -> void:
	for b_v in _manifest.get("birds_soar", []):
		var b: Dictionary = b_v as Dictionary
		var src := _load_model(String(b["species"]))
		if src == null:
			continue
		var inst := src.duplicate() as Node3D
		var sc := float(b.get("scale", 1.0))
		inst.scale = Vector3.ONE * sc
		add_child(inst)
		var c: Array = b["center"] as Array
		(
			_soarers
			. append(
				{
					"node": inst,
					"center": Vector3(float(c[0]), float(c[1]), float(c[2])),
					"radius": float(b.get("radius", 55.0)),
					"speed": float(b.get("speed", 0.22)),
					"phase": float(b.get("phase", 0.0)),
					"amp_y": float(b.get("amp_y", 8.0)),
					"call": String(b.get("call", "call_eagle_cry.wav")),
				}
			)
		)

	for m_v in _manifest.get("mammals", []):
		var m: Dictionary = m_v as Dictionary
		var src := _load_model(String(m["species"]))
		if src == null:
			continue
		var inst := src.duplicate() as Node3D
		var p: Array = m["pos"] as Array
		var gx := float(p[0])
		var gz := float(p[2])
		var gy := _ground_y(gx, gz, float(p[1]))
		inst.position = Vector3(gx, gy, gz)
		inst.rotation.y = float(m.get("ry", 0.0))
		inst.scale = Vector3.ONE * float(m.get("scale", 1.0))
		add_child(inst)
		(
			_grazers
			. append(
				{
					"node": inst,
					"home": Vector3(gx, gy, gz),
					"phase": randf() * TAU,
					"flee_t": 0.0,
					"call": String(m.get("call", "call_deer_bark.wav")),
				}
			)
		)

	for f_v in _manifest.get("swimmers", []):
		var f: Dictionary = f_v as Dictionary
		var src := _load_model(String(f["species"]))
		if src == null:
			continue
		var c: Array = f["center"] as Array
		var count := int(f.get("count", 8))
		for i in range(count):
			var inst := src.duplicate() as Node3D
			inst.scale = Vector3.ONE * float(f.get("scale", 1.0)) * randf_range(0.75, 1.25)
			add_child(inst)
			(
				_swimmers
				. append(
					{
						"node": inst,
						"center": Vector3(float(c[0]), float(c[1]), float(c[2])),
						"rx": float(f.get("radius", 18.0)) * randf_range(0.45, 1.0),
						"rz": float(f.get("radius", 18.0)) * randf_range(0.45, 1.0),
						"speed": float(f.get("speed", 0.35)) * randf_range(0.75, 1.35),
						"phase": float(i) * TAU / float(maxi(count, 1)) + randf() * 0.6,
					}
				)
			)


func _setup_audio() -> void:
	var day_s := _load_wav("amb_birds_day_loop.wav")
	if day_s != null:
		_day_audio = AudioStreamPlayer.new()
		_day_audio.stream = day_s
		_day_audio.volume_db = -14.0
		add_child(_day_audio)
		_day_audio.play()
	var night_s := _load_wav("amb_frogs_crickets_night.wav")
	if night_s != null:
		_night_audio = AudioStreamPlayer.new()
		_night_audio.stream = night_s
		_night_audio.volume_db = -38.0
		add_child(_night_audio)
		_night_audio.play()
	for call_v in _manifest.get("call_emitters", []):
		var ce: Dictionary = call_v as Dictionary
		var s := _load_wav(String(ce["file"]))
		if s == null:
			continue
		var ap := AudioStreamPlayer3D.new()
		ap.stream = s
		var p: Array = ce["pos"] as Array
		ap.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
		ap.max_distance = float(ce.get("dist", 140.0))
		ap.volume_db = float(ce.get("vol_db", -8.0))
		add_child(ap)
		_audio_3d.append(
			{
				"player": ap,
				"cooldown": randf_range(4.0, 14.0),
				"base": float(ce.get("interval", 16.0))
			}
		)


func _spawn_fireflies() -> void:
	var zones: Array = _manifest.get("firefly_zones", []) as Array
	if zones.is_empty():
		return
	var z0: Array = zones[0] as Array
	_fireflies = CPUParticles3D.new()
	_fireflies.position = Vector3(float(z0[0]), float(z0[1]), float(z0[2]))
	_fireflies.amount = 110
	_fireflies.lifetime = 4.2
	_fireflies.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_fireflies.emission_box_extents = Vector3(42.0, 5.5, 42.0)
	_fireflies.gravity = Vector3(0.0, 0.12, 0.0)
	_fireflies.initial_velocity_min = 0.25
	_fireflies.initial_velocity_max = 0.85
	_fireflies.spread = 180.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.85, 1.0, 0.42, 0.95)
	mat.emission_enabled = true
	mat.emission = Color(0.75, 1.0, 0.30)
	mat.emission_energy_multiplier = 4.5
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	var q := QuadMesh.new()
	q.size = Vector2(0.16, 0.16)
	q.material = mat
	_fireflies.mesh = q
	_fireflies.emitting = false
	add_child(_fireflies)


func set_environment_state(is_raining: bool, is_night: bool) -> void:
	_raining = is_raining
	_night = is_night
	if _fireflies != null:
		_fireflies.emitting = _night and not _raining


func _process(delta: float) -> void:
	_clock += delta
	for s_v in _soarers:
		var s: Dictionary = s_v as Dictionary
		var nd := s["node"] as Node3D
		var ang := _clock * float(s["speed"]) + float(s["phase"])
		var r := float(s["radius"])
		var c := s["center"] as Vector3
		nd.position = Vector3(
			c.x + cos(ang) * r, c.y + sin(ang * 0.7) * float(s["amp_y"]), c.z + sin(ang) * r
		)
		nd.rotation = Vector3(0.0, -ang, -0.24)
	for sw_v in _swimmers:
		var sw: Dictionary = sw_v as Dictionary
		var nd := sw["node"] as Node3D
		var ang := _clock * float(sw["speed"]) + float(sw["phase"])
		var c := sw["center"] as Vector3
		nd.position = Vector3(
			c.x + cos(ang) * float(sw["rx"]),
			c.y + sin(_clock * 1.4 + float(sw["phase"])) * 0.08,
			c.z + sin(ang) * float(sw["rz"])
		)
		nd.rotation = Vector3(0.0, -ang + sin(_clock * 6.0 + float(sw["phase"])) * 0.09, 0.0)
	for g_v in _grazers:
		var g: Dictionary = g_v as Dictionary
		var nd := g["node"] as Node3D
		var bob := absf(sin(_clock * 1.6 + float(g["phase"]))) * 0.03
		nd.position.y = (g["home"] as Vector3).y + bob
	for ae_v in _audio_3d:
		var ae: Dictionary = ae_v as Dictionary
		ae["cooldown"] = float(ae["cooldown"]) - delta
		if float(ae["cooldown"]) <= 0.0:
			var ap := ae["player"] as AudioStreamPlayer3D
			ap.pitch_scale = randf_range(0.90, 1.12)
			ap.play()
			ae["cooldown"] = float(ae["base"]) * randf_range(0.75, 1.45)
	if _day_audio != null:
		var want_day := -38.0 if (_night or _raining) else -14.0
		_day_audio.volume_db = lerpf(_day_audio.volume_db, want_day, delta * 0.8)
	if _night_audio != null:
		var want_night := -13.0 if (_night or _raining) else -38.0
		_night_audio.volume_db = lerpf(_night_audio.volume_db, want_night, delta * 0.8)
