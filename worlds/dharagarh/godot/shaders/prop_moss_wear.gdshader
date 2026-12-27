shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Phase 3 architecture weathering shader for Dharagarh sandstone & temple structures:
//   - Preserves GLB albedo/normal/roughness maps
//   - World-space upward-facing velvety moss on horizontal ledges & roof edges
//   - Vertical base grime/dirt AO darkening near the ground
//   - Subtle cool shadow lift + weathered sandstone warmth

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec4 tint : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float roughness_val = 0.86;
uniform float normal_scale = 1.0;
uniform float u_moss_strength = 0.55;
uniform vec3 u_moss_col : source_color = vec3(0.16, 0.25, 0.09);
uniform float u_base_y = 0.0;
uniform float u_has_normal = 0.0;

varying vec3 wpos;
varying vec3 wnrm;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 base = texture(albedo_tex, UV) * tint;
	vec3 col = base.rgb;

	// Base dirt & damp contact gradient (grounds buildings into terrain without seams)
	float rel_y = max(wpos.y - u_base_y, 0.0);
	float grime = (1.0 - smoothstep(0.0, 1.35, rel_y));
	col *= mix(1.0, 0.60, grime * 0.72);

	// Procedural edge/surface weathering noise
	float n = 0.5 + 0.5 * sin(wpos.x * 0.85 + sin(wpos.z * 0.71) * 1.6) * sin(wpos.y * 1.15 + 0.4);
	float moss = smoothstep(0.55, 0.86, wnrm.y)
		* smoothstep(0.32, 0.80, n + grime * 0.35)
		* u_moss_strength;
	col = mix(col, u_moss_col * (0.75 + 0.45 * n), clamp(moss, 0.0, 0.78));

	ALBEDO = col;
	ROUGHNESS = clamp(mix(roughness_val - grime * 0.12, 0.94, moss), 0.35, 1.0);
	SPECULAR = mix(0.28, 0.14, moss);
	METALLIC = 0.0;
	if (u_has_normal > 0.5) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_scale;
	}
}
