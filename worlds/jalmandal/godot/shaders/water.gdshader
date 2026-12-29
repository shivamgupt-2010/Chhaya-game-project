shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

uniform vec3 shallow_color : source_color = vec3(0.11, 0.31, 0.35);
uniform vec3 deep_color : source_color = vec3(0.02, 0.07, 0.11);
uniform vec3 sky_horizon : source_color = vec3(0.45, 0.58, 0.72);
uniform vec3 sun_dir = vec3(-0.96, 0.16, 0.24);
uniform vec3 sun_color : source_color = vec3(1.0, 0.80, 0.60);
uniform float wave_scale = 0.22;
uniform float wave_speed = 0.35;
uniform float rain_amount = 0.0;

varying vec3 world_pos;

float h2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	vec4 wp = MODEL_MATRIX * vec4(VERTEX, 1.0);
	float w = sin(wp.x * 0.16 + TIME * 1.1) * 0.03 + cos(wp.z * 0.19 - TIME * 0.9) * 0.03;
	VERTEX.y += w;
	world_pos = wp.xyz;
}

void fragment() {
	vec2 p1 = world_pos.xz * wave_scale + vec2(TIME * wave_speed * 0.4, -TIME * wave_speed * 0.25);
	vec2 p2 = world_pos.xz * (wave_scale * 2.1) + vec2(-TIME * wave_speed * 0.5, TIME * wave_speed * 0.32);
	float r1 = n2(p1) - 0.5;
	float r2 = n2(p2) - 0.5;
	vec3 n = normalize(vec3((r1 + r2) * 0.22, 1.0, (r1 - r2) * 0.22));
	vec3 v = normalize(CAMERA_POSITION_WORLD - world_pos);
	float fres = pow(1.0 - max(dot(v, n), 0.0), 4.0);
	float dist = length(CAMERA_POSITION_WORLD - world_pos);
	vec3 body = mix(shallow_color, deep_color, smoothstep(10.0, 120.0, dist));
	vec3 col = mix(body, sky_horizon * 0.72, clamp(fres * 0.65, 0.0, 0.62));
	vec3 h = normalize(normalize(sun_dir) + v);
	col += sun_color * pow(max(dot(n, h), 0.0), 180.0) * 0.85;
	if (rain_amount > 0.01) {
		float ring = smoothstep(0.95, 0.99, sin(n2(world_pos.xz * 0.7 + floor(TIME * 2.0)) * 24.0));
		col += vec3(0.45, 0.58, 0.66) * ring * rain_amount * 0.16;
	}
	ALBEDO = col;
	ROUGHNESS = 0.09;
	METALLIC = 0.08;
}
