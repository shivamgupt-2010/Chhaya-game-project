shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh terrain: baked megatexture (base colour + normal + ORM) + world-space hardpan/gravel detail
// sampled at two scales + procedural macro variation, sparse cracks and far-range strata banding.
// Mirrors the onBeforeCompile patch in preview/app.js so both targets read the same.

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
uniform float normal_scale = 0.65;
uniform vec3 tint : source_color = vec3(0.97, 0.97, 0.99);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 base = texture(albedo_tex, UV);
	vec3 orm = texture(orm_tex, UV).rgb;

	// ---- world-space grain detail: hardpan + fine gravel at 2.2 m and 0.73 m
	vec2 uv1 = wpos.xz * detail_scale;
	vec2 uv2 = wpos.xz * detail_scale2;
	vec3 d1 = texture(detail_albedo, uv1).rgb;
	vec3 d2 = texture(detail_albedo, uv2).rgb;
	vec3 dcol = mix(d1, d2, 0.35);
	float gl = dot(d1, vec3(0.299, 0.587, 0.114));
	float gv = dot(dcol, vec3(0.299, 0.587, 0.114));
	// far mesh: soft clamp the grain luminance so one bright pebble texel cannot blow out to "snow"
	float g = pow(mix(gv, clamp(gv, 0.72, 1.32), is_far), 0.92);
	vec3 dtint = dcol / max(gv, 0.05);
	dtint = mix(vec3(1.0), clamp(dtint, 0.6, 1.4), 0.38);

	vec3 col = base.rgb * tint;
	col *= mix(vec3(1.0), vec3(g) * dtint, detail_amt);

	// ---- sparse crack network (thin dark seams in patches)
	float cx = abs(fract(wpos.x * 0.21 + sin(wpos.z * 0.17) * 0.6) - 0.5);
	float cz = abs(fract(wpos.z * 0.19 + sin(wpos.x * 0.13) * 0.6) - 0.5);
	float seam = 1.0 - smoothstep(0.0, 0.028, min(cx, cz));
	float patch = smoothstep(0.05, 0.45, sin(wpos.x * 0.071 + 1.0) * sin(wpos.z * 0.061 + 0.4));
	float crack = seam * patch * (1.0 - is_far);
	col *= 1.0 - 0.24 * crack;

	// ---- large-scale macro variation (patchy dry / grey earth) so the baked map never reads as tiled
	float m1 = sin(wpos.x * 0.043 + sin(wpos.z * 0.029 + 0.7) * 1.8) * sin(wpos.z * 0.051 + 1.3);
	float m2 = sin(wpos.x * 0.19 + wpos.z * 0.157 + 0.4) * sin(wpos.z * 0.131 - wpos.x * 0.073);
	col *= 1.0 + (0.13 * m1 + 0.06 * m2) * mix(0.3, 1.0, 1.0 - is_far);
	col = mix(col, col * vec3(1.05, 1.01, 0.95), 0.55 * smoothstep(0.1, 0.9, m1) * (1.0 - 0.5 * is_far));

	// ---- distant ranges: sedimentary strata bands + wash streaks + aerial desaturation (rocks, not clay cones)
	float strata = 0.5 + 0.5 * sin(wpos.y * 0.42 + sin(wpos.x * 0.0105 + wpos.z * 0.008) * 3.0 + sin(wpos.z * 0.06) * 0.6);
	float wash = texture(detail_height, vec2((wpos.x + wpos.z) * 0.012, wpos.y * 0.030)).g;
	col *= mix(1.0, 0.80 + 0.26 * strata + 0.20 * wash, 0.85 * is_far);
	float flum = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(col, vec3(flum) * vec3(0.93, 0.95, 1.02), 0.26 * is_far);

	ALBEDO = col;

	// matte desert ground: kill specular sheen, roughness stays >= 0.88
	float r = max(orm.g, 0.90);
	ROUGHNESS = clamp(r + 0.06 * (gv - 0.5) + 0.04 * crack, 0.88, 1.0);
	METALLIC = 0.0;
	SPECULAR = 0.12;
	AO = mix(1.0, orm.r, 0.85);
	AO_LIGHT_AFFECT = 0.35;

	// base normal map blended with the detail normal (break up the megatexture's 1 m normal texels up close)
	vec3 bn = texture(normal_tex, UV).rgb * 2.0 - 1.0;
	vec3 dn = texture(detail_normal, uv1).rgb * 2.0 - 1.0;
	vec3 nrm = normalize(vec3(bn.xy + dn.xy * 0.60 * detail_amt * (1.0 - 0.5 * is_far), bn.z * mix(1.0, 0.55, is_far)));
	NORMAL_MAP = nrm * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = normal_scale * mix(1.15, 0.6, is_far);
}
