extends Node
## Global wind and gust envelope (autoload "Wind") for Jalmandal foliage, reeds, vines, and cloth.

var time := 0.0
var wind_strength := 0.28
var gust := 0.20
var target_wind := 0.28
var target_gust := 0.20
var wind_dir := Vector3(0.55, 0.0, 0.83)


func _process(delta: float) -> void:
	time += delta
	var k := clampf(delta * 1.4, 0.0, 1.0)
	wind_strength = lerpf(wind_strength, target_wind, k)
	gust = lerpf(gust, target_gust, k)


func set_weather(wind: float, g: float) -> void:
	target_wind = wind
	target_gust = g


## Smooth gust envelope in world XZ space, returning 0.0..1.6.
func sample_gust(wx: float, wz: float) -> float:
	var slow := 0.5 + 0.5 * sin(time * 0.35 + wx * 0.045 + wz * 0.038)
	var fast := 0.5 + 0.5 * sin(time * 2.1 + wx * 0.28 + wz * 0.24)
	return clampf(
		wind_strength * (0.55 + 0.45 * slow) + gust * slow * slow + 0.05 * fast * wind_strength,
		0.0,
		1.6
	)
