shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh Forward+ terrain shader:
//   - Baked megatexture (albedo, normal, ORM) + dual-scale world-space gravel/hardpan detail
//   - Triplanar sedimentary sandstone strata on steep cliff faces (zero stretched UVs)
//   - World-space upward-facing lush moss (crevice/AO + lake-proximity wetness bias)
//   - Wet darkened glossy shoreline band above u_water_y
//   - Height-based cool blue-teal aerial perspective contrasting warm sunlit stone

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;

uniform sampler2D detail_albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_height : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;

uniform float is_far = 0.0;
uniform float detail_amt = 1.0;
uniform float detail_scale = 0.45;
uniform float detail_scale2 = 1.37;
uniform float normal_scale = 0.85;
uniform float u_water_y = 0.6;
uniform vec2 u_lake_center = vec2(-150.0, -290.0);
uniform float u_lake_radius = 78.0;
uniform float u_moss_strength = 0.62;
uniform vec3 u_moss_col : source_color = vec3(0.16, 0.24, 0.09);
uniform vec3 u_aerial_col : source_color = vec3(0.36, 0.51, 0.72);
uniform vec3 tint : source_color = vec3(0.98, 0.97, 0.96);

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 base = texture(albedo_tex, UV);
	vec3 orm = texture(orm_tex, UV).rgb;

	// Dual-scale world-space grain + gravel detail
	vec2 uv1 = wpos.xz * detail_scale;
	vec2 uv2 = wpos.xz * detail_scale2;
	vec3 d1 = texture(detail_albedo, uv1).rgb;
	vec3 d2 = texture(detail_albedo, uv2).rgb;
	vec3 dcol = mix(d1, d2, 0.38);
	float gv = dot(dcol, vec3(0.299, 0.587, 0.114));
	float g = pow(mix(gv, clamp(gv, 0.74, 1.30), is_far), 0.92);
	vec3 dtint = mix(vec3(1.0), clamp(dcol / max(gv, 0.05), 0.62, 1.38), 0.42);

	vec3 col = base.rgb * tint;
	col *= mix(vec3(1.0), vec3(g) * dtint, detail_amt);

	// Triplanar sedimentary rock strata on steep cliffs (prevents vertical stretching!)
	float cliff = smoothstep(0.68, 0.32, wnrm.y);
	float strata_w = sin(wpos.y * 0.58 + sin(wpos.x * 0.015 + wpos.z * 0.012) * 3.4 + sin(wpos.z * 0.09) * 0.7);
	float strata_b = 0.5 + 0.5 * strata_w;
	vec2 tri_uv = vec2((wpos.x + wpos.z) * 0.045, wpos.y * 0.11);
	vec3 rock_d = texture(detail_albedo, tri_uv * 2.5).rgb;
	vec3 cliff_col = col * (0.76 + 0.34 * strata_b) * mix(vec3(1.0), rock_d * 1.15, 0.42);
	col = mix(col, cliff_col, cliff * 0.85);

	// Mineral macro zoning + sparse erosion cracks
	float m1 = sin(wpos.x * 0.043 + sin(wpos.z * 0.029 + 0.7) * 1.8) * sin(wpos.z * 0.051 + 1.3);
	float m2 = sin(wpos.x * 0.18 + wpos.z * 0.15 + 0.4) * sin(wpos.z * 0.13 - wpos.x * 0.07);
	col *= 1.0 + (0.12 * m1 + 0.06 * m2) * mix(0.35, 1.0, 1.0 - is_far);
	float cx = abs(fract(wpos.x * 0.21 + sin(wpos.z * 0.17) * 0.6) - 0.5);
	float cz = abs(fract(wpos.z * 0.19 + sin(wpos.x * 0.13) * 0.6) - 0.5);
	float seam = 1.0 - smoothstep(0.0, 0.026, min(cx, cz));
	float patch = smoothstep(0.08, 0.46, sin(wpos.x * 0.071 + 1.0) * sin(wpos.z * 0.061 + 0.4));
	float crack = seam * patch * (1.0 - is_far) * (1.0 - cliff * 0.7);
	col *= 1.0 - 0.26 * crack;

	// World-space lush moss on upward-facing crevices & around Lake Dharagarh gorge
	float lake_d = length(wpos.xz - u_lake_center);
	float gorge_wet = 1.0 - smoothstep(u_lake_radius * 0.9, u_lake_radius * 2.5, lake_d);
	float moss_noise = 0.5 + 0.5 * sin(wpos.x * 0.14 + wpos.z * 0.11 + m1 * 2.1);
	float cavity = 1.0 - clamp(orm.r, 0.0, 1.0);
	float moss_mask = smoothstep(0.56, 0.88, wnrm.y)
		* smoothstep(0.28, 0.78, moss_noise + gorge_wet * 0.42 + cavity * 0.48)
		* (0.28 + 0.72 * max(gorge_wet, cavity * 0.9))
		* u_moss_strength * (1.0 - 0.45 * is_far);
	vec3 moss_var = u_moss_col * (0.78 + 0.44 * gv);
	col = mix(col, moss_var, clamp(moss_mask, 0.0, 0.85));

	// Wet glossy shoreline band just above Lake Dharagarh water level
	float wet_band = (1.0 - smoothstep(u_water_y - 0.4, u_water_y + 2.6, wpos.y))
		* (1.0 - smoothstep(u_lake_radius * 0.9, u_lake_radius * 1.48, lake_d));
	col *= mix(1.0, 0.52, wet_band);

	// Far cool blue-teal aerial perspective (Uncharted Lost Legacy depth split!)
	float dist = length(wpos - CAMERA_POSITION_WS);
	float aerial = smoothstep(140.0, 820.0, dist) * (0.45 + 0.55 * is_far) * (1.0 - smoothstep(65.0, 180.0, wpos.y) * 0.35);
	col = mix(col, u_aerial_col * (0.82 + 0.18 * strata_b), clamp(aerial * 0.52, 0.0, 0.58));

	ALBEDO = col;

	float base_r = max(orm.g, 0.84);
	float moss_r = mix(base_r, 0.95, moss_mask);
	ROUGHNESS = clamp(mix(moss_r + 0.05 * (gv - 0.5) + 0.04 * crack, 0.16, wet_band), 0.14, 1.0);
	METALLIC = 0.0;
	SPECULAR = mix(0.22, 0.62, wet_band);
	AO = mix(1.0, orm.r, 0.92);
	AO_LIGHT_AFFECT = 0.45;

	vec3 bn = texture(normal_tex, UV).rgb * 2.0 - 1.0;
	vec3 dn = texture(detail_normal, uv1).rgb * 2.0 - 1.0;
	vec3 nrm = normalize(vec3(bn.xy + dn.xy * 0.72 * detail_amt * (1.0 - 0.45 * is_far), bn.z * mix(1.0, 0.52, is_far)));
	NORMAL_MAP = nrm * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = normal_scale * mix(1.30, 0.72, is_far);
}
