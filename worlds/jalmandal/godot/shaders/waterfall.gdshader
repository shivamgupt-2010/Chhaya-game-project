shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded;

uniform float turbulence = 1.0;
uniform float seed = 1.0;
uniform float flash = 0.0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	float x = UV.x;
	float y = UV.y;
	float flow = TIME * (1.5 + 0.8 * turbulence);
	float s1 = vn(vec2(x * (18.0 + 10.0 * turbulence) + seed, y * 1.6 + flow));
	float s2 = vn(vec2(x * (46.0 + 16.0 * turbulence) + seed * 2.0, y * 3.4 + flow * 1.7));
	float s3 = vn(vec2(x * 9.0 + seed, y * 0.9 + flow * 0.55));
	float streak = smoothstep(0.22, 0.82, clamp(s1 * 0.45 + s2 * 0.35 + s3 * 0.35, 0.0, 1.0));
	float edge = smoothstep(0.0, 0.20, x) * smoothstep(1.0, 0.80, x);
	float vfade = smoothstep(1.0, 0.93, y) * smoothstep(0.0, 0.07, y);
	vec3 col = mix(vec3(0.16, 0.30, 0.38), vec3(0.62, 0.76, 0.84), streak);
	col += vec3(0.45, 0.62, 0.74) * pow(1.0 - s3, 4.0) * 0.30;
	col += vec3(0.45, 0.58, 0.85) * flash * 0.35;
	ALBEDO = col;
	ALPHA = edge * vfade * clamp((0.42 + 0.58 * streak) * (0.55 + 0.45 * turbulence), 0.0, 1.0) * 0.72;
}
