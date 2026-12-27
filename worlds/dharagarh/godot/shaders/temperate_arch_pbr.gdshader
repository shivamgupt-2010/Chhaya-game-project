shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh V2.2 — Procedural Ancient Indian Stone Masonry PBR Shader
// Reel 12-Technique Upgrade: Procedural Noise, Ashlar Block Normal Map,
// Spatially Varying Roughness Map (wet slate vs dry sandstone vs velvet moss),
// Crevice & Base-Contact Ambient Occlusion, Weathering & Dynamic Rain Wetness!
uniform vec4 u_base_color : source_color = vec4(0.45, 0.44, 0.38, 1.0);
uniform float u_roughness = 0.86;
uniform float u_metallic = 0.0;
uniform float u_rain_wetness = 0.25;
uniform float u_moss_amount = 0.42;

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

// Procedural ashlar masonry heightfield (stone blocks + mortar joints + weathered chipping)
float masonry_height(vec2 uv) {
	float row = floor(uv.y * 1.45);
	vec2 b = vec2(uv.x * 0.72 + mod(row, 2.0) * 0.5, uv.y * 1.45);
	vec2 f = fract(b);
	float seam_x = smoothstep(0.0, 0.05, f.x) * smoothstep(1.0, 0.95, f.x);
	float seam_y = smoothstep(0.0, 0.07, f.y) * smoothstep(1.0, 0.93, f.y);
	float chip = fbm(uv * 2.4) * 0.32;
	return seam_x * seam_y * (0.72 + 0.28 * hash21(floor(b))) + chip;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 tri_uv = mix(wpos.xz, mix(wpos.xy, wpos.zy, abs(wnrm.x)), 1.0 - abs(wnrm.y));
	float h0 = masonry_height(tri_uv);
	float hx = masonry_height(tri_uv + vec2(0.03, 0.0));
	float hy = masonry_height(tri_uv + vec2(0.0, 0.03));

	// True finite-difference Normal Map perturbation
	vec3 bump = vec3((h0 - hx) * 1.85, 0.0, (h0 - hy) * 1.85);
	NORMAL = normalize(NORMAL + bump * (1.0 - u_metallic * 0.8));

	float n = fbm(tri_uv * 0.38);
	float rain_streak = fbm(vec2(tri_uv.x * 1.4, tri_uv.y * 0.22));
	float wet = clamp(u_rain_wetness, 0.0, 1.0);

	// Weathering: mortar darkening, rain streaks & velvety moss on upward ledges
	vec3 col = u_base_color.rgb * mix(0.66, 1.12, h0) * mix(0.84, 1.08, n);
	col *= mix(1.0, 0.72, rain_streak * 0.45 * (1.0 - abs(wnrm.y)));
	float moss = smoothstep(0.55, 0.92, wnrm.y) * smoothstep(0.35, 0.78, n) * u_moss_amount;
	col = mix(col, vec3(0.14, 0.29, 0.10) * (0.8 + 0.35 * n), moss);
	col *= mix(1.0, 0.64, wet * (0.45 + 0.55 * (1.0 - moss)));

	// Spatially varying Roughness Map (glossy wet stone/puddles vs matte moss/dust)
	float wet_patch = smoothstep(0.52, 0.76, rain_streak) * wet;
	float r_dry = mix(u_roughness, 0.96, moss);
	float r_map = mix(r_dry, 0.16, max(wet * 0.70, wet_patch * 0.92));

	// Crevice AO inside mortar joints & under weathering streaks
	float ao = clamp(0.48 + 0.52 * h0 - rain_streak * 0.18, 0.30, 1.0);

	ALBEDO = col;
	ROUGHNESS = clamp(r_map, 0.12, 1.0);
	SPECULAR = mix(0.28, 0.85, max(wet * 0.65, wet_patch));
	METALLIC = u_metallic;
	AO = ao;
}
