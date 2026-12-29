shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh V2.3 — Physically Correct Ancient Indian Ashlar Masonry PBR Shader
// Fixed world->view normal perturbation + crisp coursed sandstone blocks + mortar AO + wet sheen!
uniform vec4 u_base_color : source_color = vec4(0.45, 0.44, 0.38, 1.0);
uniform float u_roughness = 0.86;
uniform float u_metallic = 0.0;
uniform float u_rain_wetness = 0.25;
uniform float u_moss_amount = 0.44;

varying vec3 wpos;
varying vec3 wnrm;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm(vec2 p) {
	return 0.55 * vnoise(p) + 0.30 * vnoise(p * 2.13) + 0.15 * vnoise(p * 4.5);
}

float masonry_height(vec2 uv) {
	float row = floor(uv.y * 1.45);
	vec2 b = vec2(uv.x * 0.72 + mod(row, 2.0) * 0.5, uv.y * 1.45);
	vec2 f = fract(b);
	float seam_x = smoothstep(0.0, 0.055, f.x) * smoothstep(1.0, 0.945, f.x);
	float seam_y = smoothstep(0.0, 0.075, f.y) * smoothstep(1.0, 0.925, f.y);
	float chip = fbm(uv * 2.6) * 0.30;
	return seam_x * seam_y * (0.68 + 0.32 * hash21(floor(b))) + chip;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 n_w = normalize(wnrm);
	vec3 blend = pow(abs(n_w), vec3(4.0));
	blend /= max(blend.x + blend.y + blend.z, 1e-4);

	// True triplanar ashlar heightfield + tangent-correct world->view normal rotation!
	float eps = 0.035;
	float h_x = masonry_height(wpos.zy);
	float h_y = masonry_height(wpos.xz);
	float h_z = masonry_height(wpos.xy);
	float h0 = h_x * blend.x + h_y * blend.y + h_z * blend.z;

	vec3 grad_ws = vec3(
		(h_z - masonry_height(wpos.xy + vec2(eps, 0.0))) * blend.z + (h_y - masonry_height(wpos.xz + vec2(eps, 0.0))) * blend.y,
		(h_x - masonry_height(wpos.zy + vec2(0.0, eps))) * blend.x + (h_z - masonry_height(wpos.xy + vec2(0.0, eps))) * blend.z,
		(h_x - masonry_height(wpos.zy + vec2(eps, 0.0))) * blend.x + (h_y - masonry_height(wpos.xz + vec2(0.0, eps))) * blend.y
	);
	vec3 n_pert_ws = normalize(n_w + grad_ws * 2.1 * (1.0 - u_metallic * 0.85));

	vec2 tri_uv = mix(wpos.xz, mix(wpos.xy, wpos.zy, abs(n_w.x)), 1.0 - abs(n_w.y));
	float n = fbm(tri_uv * 0.36);
	float n_macro = fbm(wpos.xz * 0.085 + wpos.y * 0.04);
	float n_micro = vnoise(tri_uv * 4.5);
	float rain_streak = fbm(vec2(tri_uv.x * 1.45, tri_uv.y * 0.22));
	float wet = clamp(u_rain_wetness, 0.0, 1.0);
	float actual_rain = smoothstep(0.42, 0.92, wet);

	// Sandstone variation, macro patch breakup, deep mortar crevices, vertical rain streaks & mossy ledges
	vec3 col = u_base_color.rgb * mix(0.56, 1.10, h0) * mix(0.76, 1.08, n_macro) * mix(0.88, 1.05, n_micro);
	col *= mix(1.0, 0.64, rain_streak * 0.56 * (1.0 - abs(n_w.y)));
	float moss = smoothstep(0.50, 0.88, n_w.y) * smoothstep(0.28, 0.74, n_macro) * max(u_moss_amount, 0.46);
	col = mix(col, vec3(0.11, 0.24, 0.08) * (0.75 + 0.42 * n), moss);
	// Only darken/gloss when actual rain hits (prevents dry sunlit stone looking like wet plastic!)
	col *= mix(1.0, 0.66, actual_rain * (0.45 + 0.55 * (1.0 - moss)));

	float wet_patch = smoothstep(0.52, 0.78, rain_streak) * actual_rain;
	float r_dry = clamp(mix(max(u_roughness, 0.80), 0.97, moss) + (n_micro - 0.5) * 0.14, 0.68, 0.98);
	float r_map = mix(r_dry, 0.26, max(actual_rain * 0.58, wet_patch * 0.85));
	float ao = clamp(0.36 + 0.64 * h0 - rain_streak * 0.20, 0.22, 1.0);

	ALBEDO = col;
	ROUGHNESS = clamp(r_map, 0.22, 0.98);
	SPECULAR = mix(0.22, 0.68, max(actual_rain * 0.50, wet_patch));
	METALLIC = u_metallic;
	AO = ao;
	NORMAL = normalize((VIEW_MATRIX * vec4(n_pert_ws, 0.0)).xyz);
}
