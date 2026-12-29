extends RefCounted
## Blue-hour weather beats A..H for Jalmandal, mirroring preview/app.js STATES.

const BLEND_TIME := 3.5

const COLOR_KEYS: Array[String] = [
	"sun_color",
	"sky_top",
	"sky_hor",
	"fog_color",
	"hemi_sky",
	"hemi_gnd",
]
const NUM_KEYS: Array[String] = [
	"sun_el",
	"sun_az",
	"sun_energy",
	"fog_density",
	"hemi_energy",
	"wind",
	"gust",
	"exposure",
	"rain",
	"fireflies",
	"stars",
	"glow",
	"halo",
	"rays",
	"mist",
	"lightning",
	"sat",
	"contrast",
]
const VEC_KEYS: Array[String] = ["grade", "tint"]

var states: Dictionary = {}
var current: Dictionary = {}
var target: Dictionary = {}
var prev: Dictionary = {}
var blend := 1.0
var key := "A"


func _init() -> void:
	_build()
	current = _clone(states["A"])
	target = _clone(current)
	prev = _clone(current)


func _build() -> void:
	states = {
		"A":
		{
			"name": "A — BLUE HOUR · ARRIVAL",
			"sun_el": 9.0,
			"sun_az": 256.0,
			"sun_color": Color("#ffc08a"),
			"sun_energy": 3.10,
			"sky_top": Color("#0e244c"),
			"sky_hor": Color("#d8ad84"),
			"fog_color": Color("#3d536f"),
			"fog_density": 0.00195,
			"hemi_sky": Color("#6a92c4"),
			"hemi_gnd": Color("#3b342e"),
			"hemi_energy": 1.24,
			"wind": 0.28,
			"gust": 0.20,
			"exposure": 1.18,
			"rain": 0.0,
			"fireflies": 0.30,
			"stars": 0.45,
			"glow": 1.0,
			"halo": 0.85,
			"rays": 0.22,
			"mist": 0.42,
			"lightning": 0.0,
			"grade": Vector3(0.97, 1.0, 1.05),
			"sat": 1.06,
			"contrast": 1.04,
			"tint": Vector3(0.96, 1.0, 1.04),
		},
		"B":
		{
			"name": "B — LANTERN DUSK",
			"sun_el": 6.0,
			"sun_az": 264.0,
			"sun_color": Color("#ffaa76"),
			"sun_energy": 2.75,
			"sky_top": Color("#122242"),
			"sky_hor": Color("#e2ab7e"),
			"fog_color": Color("#464e66"),
			"fog_density": 0.0023,
			"hemi_sky": Color("#7088b8"),
			"hemi_gnd": Color("#42372c"),
			"hemi_energy": 1.16,
			"wind": 0.36,
			"gust": 0.26,
			"exposure": 1.20,
			"rain": 0.0,
			"fireflies": 0.75,
			"stars": 0.55,
			"glow": 1.15,
			"halo": 1.05,
			"rays": 0.24,
			"mist": 0.50,
			"lightning": 0.0,
			"grade": Vector3(1.0, 0.995, 1.02),
			"sat": 1.08,
			"contrast": 1.05,
			"tint": Vector3(1.0, 0.99, 1.02),
		},
		"C":
		{
			"name": "C — MONSOON DRIZZLE",
			"sun_el": 17.0,
			"sun_az": 248.0,
			"sun_color": Color("#c4d3e6"),
			"sun_energy": 2.15,
			"sky_top": Color("#203248"),
			"sky_hor": Color("#889db0"),
			"fog_color": Color("#55697b"),
			"fog_density": 0.0036,
			"hemi_sky": Color("#7f9cb8"),
			"hemi_gnd": Color("#384046"),
			"hemi_energy": 1.20,
			"wind": 0.72,
			"gust": 0.55,
			"exposure": 1.14,
			"rain": 0.48,
			"fireflies": 0.0,
			"stars": 0.0,
			"glow": 1.25,
			"halo": 1.15,
			"rays": 0.12,
			"mist": 0.78,
			"lightning": 0.0,
			"grade": Vector3(0.96, 1.0, 1.04),
			"sat": 0.96,
			"contrast": 1.03,
			"tint": Vector3(0.96, 1.0, 1.04),
		},
		"D":
		{
			"name": "D — MOONRISE OVER JAL MAHAL",
			"sun_el": 26.0,
			"sun_az": 8.0,
			"sun_color": Color("#c4dcff"),
			"sun_energy": 3.15,
			"sky_top": Color("#0b1c3a"),
			"sky_hor": Color("#5a82b6"),
			"fog_color": Color("#304e70"),
			"fog_density": 0.00175,
			"hemi_sky": Color("#749cd0"),
			"hemi_gnd": Color("#424f5e"),
			"hemi_energy": 1.52,
			"wind": 0.26,
			"gust": 0.16,
			"exposure": 1.26,
			"rain": 0.0,
			"fireflies": 1.0,
			"stars": 0.95,
			"glow": 1.2,
			"halo": 1.15,
			"rays": 0.55,
			"mist": 0.44,
			"lightning": 0.0,
			"grade": Vector3(0.97, 1.0, 1.05),
			"sat": 1.05,
			"contrast": 1.03,
			"tint": Vector3(0.96, 0.995, 1.05),
		},
		"E":
		{
			"name": "E — SANCTUM MIST",
			"sun_el": 20.0,
			"sun_az": 350.0,
			"sun_color": Color("#c2dff4"),
			"sun_energy": 2.45,
			"sky_top": Color("#0e2238"),
			"sky_hor": Color("#6a90a6"),
			"fog_color": Color("#486878"),
			"fog_density": 0.0038,
			"hemi_sky": Color("#7aa6bc"),
			"hemi_gnd": Color("#2a383e"),
			"hemi_energy": 1.24,
			"wind": 0.20,
			"gust": 0.10,
			"exposure": 1.20,
			"rain": 0.10,
			"fireflies": 1.3,
			"stars": 0.55,
			"glow": 1.4,
			"halo": 1.35,
			"rays": 0.50,
			"mist": 0.80,
			"lightning": 0.0,
			"grade": Vector3(0.96, 1.02, 1.04),
			"sat": 1.07,
			"contrast": 1.04,
			"tint": Vector3(0.96, 1.02, 1.04),
		},
		"F":
		{
			"name": "F — BAZAAR NIGHT",
			"sun_el": 38.0,
			"sun_az": 36.0,
			"sun_color": Color("#adc6f0"),
			"sun_energy": 1.95,
			"sky_top": Color("#09152b"),
			"sky_hor": Color("#304c72"),
			"fog_color": Color("#223650"),
			"fog_density": 0.0022,
			"hemi_sky": Color("#5274a8"),
			"hemi_gnd": Color("#342c26"),
			"hemi_energy": 1.12,
			"wind": 0.30,
			"gust": 0.20,
			"exposure": 1.26,
			"rain": 0.0,
			"fireflies": 0.85,
			"stars": 1.0,
			"glow": 1.5,
			"halo": 1.45,
			"rays": 0.38,
			"mist": 0.48,
			"lightning": 0.0,
			"grade": Vector3(0.99, 0.985, 1.04),
			"sat": 1.09,
			"contrast": 1.05,
			"tint": Vector3(0.98, 0.98, 1.04),
		},
		"G":
		{
			"name": "G — STORM & SLUICE",
			"sun_el": 20.0,
			"sun_az": 238.0,
			"sun_color": Color("#a2b6d2"),
			"sun_energy": 1.65,
			"sky_top": Color("#152234"),
			"sky_hor": Color("#5a6c7e"),
			"fog_color": Color("#3f5260"),
			"fog_density": 0.0044,
			"hemi_sky": Color("#6884a0"),
			"hemi_gnd": Color("#303940"),
			"hemi_energy": 1.18,
			"wind": 1.0,
			"gust": 0.9,
			"exposure": 1.20,
			"rain": 1.0,
			"fireflies": 0.0,
			"stars": 0.0,
			"glow": 1.35,
			"halo": 1.25,
			"rays": 0.14,
			"mist": 0.88,
			"lightning": 1.0,
			"grade": Vector3(0.96, 0.995, 1.05),
			"sat": 0.94,
			"contrast": 1.05,
			"tint": Vector3(0.95, 0.99, 1.05),
		},
		"H":
		{
			"name": "H — DROWNED ECLIPSE",
			"sun_el": 15.0,
			"sun_az": 356.0,
			"sun_color": Color("#a2c6e8"),
			"sun_energy": 1.45,
			"sky_top": Color("#08121d"),
			"sky_hor": Color("#254a5c"),
			"fog_color": Color("#1a3240"),
			"fog_density": 0.0044,
			"hemi_sky": Color("#46768c"),
			"hemi_gnd": Color("#1e2c32"),
			"hemi_energy": 1.08,
			"wind": 0.36,
			"gust": 0.26,
			"exposure": 1.34,
			"rain": 0.16,
			"fireflies": 1.5,
			"stars": 1.0,
			"glow": 1.65,
			"halo": 1.55,
			"rays": 0.52,
			"mist": 0.78,
			"lightning": 0.0,
			"grade": Vector3(0.94, 1.0, 1.05),
			"sat": 1.09,
			"contrast": 1.05,
			"tint": Vector3(0.94, 1.0, 1.05),
		},
	}


func set_beat(beat_key: String, instant: bool = false) -> void:
	if not states.has(beat_key):
		return
	key = beat_key
	prev = _clone(current)
	target = _clone(states[beat_key])
	if instant:
		current = _clone(target)
		blend = 1.0
	else:
		blend = 0.0


func step(delta: float) -> void:
	if blend >= 1.0:
		return
	blend = minf(1.0, blend + delta / BLEND_TIME)
	var t := blend * blend * (3.0 - 2.0 * blend)
	for k in COLOR_KEYS:
		current[k] = (prev[k] as Color).lerp(target[k] as Color, t)
	for k in NUM_KEYS:
		current[k] = lerpf(float(prev[k]), float(target[k]), t)
	for k in VEC_KEYS:
		current[k] = (prev[k] as Vector3).lerp(target[k] as Vector3, t)


func _clone(src: Dictionary) -> Dictionary:
	var out := {}
	for k in src.keys():
		out[k] = src[k]
	return out
