shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix;

// Multi-tier cascading waterfall ribbon for Lake Dharagarh gorge (Uncharted Lost Legacy mood)

uniform float u_time = 0.0;
uniform float u_speed = 1.45;
uniform vec3 u_water_col : source_color = vec3(0.55, 0.74, 0.86);
uniform vec3 u_foam_col : source_color = vec3(0.95, 0.97, 0.99);

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
		mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void fragment() {
	vec2 uv1 = vec2(UV.x * 7.0, UV.y * 3.8 - u_time * u_speed);
	vec2 uv2 = vec2(UV.x * 13.0 + 3.1, UV.y * 6.5 - u_time * u_speed * 1.65);
	float s1 = noise(uv1);
	float s2 = noise(uv2);
	float streak = smoothstep(0.32, 0.84, s1 * 0.62 + s2 * 0.38);
	// Feather left/right ribbon edges and top crest/bottom mist plunge
	float edge_x = smoothstep(0.0, 0.16, UV.x) * (1.0 - smoothstep(0.84, 1.0, UV.x));
	float crest = smoothstep(0.0, 0.14, UV.y);
	float plunge = 1.0 - smoothstep(0.80, 1.0, UV.y);
	float foam = smoothstep(0.45, 0.88, streak + (1.0 - crest) * 0.5 + (1.0 - plunge) * 0.6);
	ALBEDO = mix(u_water_col, u_foam_col, foam);
	ALPHA = clamp((0.46 + 0.54 * streak) * edge_x * smoothstep(0.0, 0.08, UV.y), 0.0, 0.88);
}
