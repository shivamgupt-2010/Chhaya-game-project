shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, diffuse_burley, specular_schlick_ggx;

// Forward+ alpha-scissor foliage cards with dual-wave wind sway & warm sun translucency (backlight).

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0, 1.0, 1.0);
uniform float alpha_cut = 0.32;
uniform float wind_amp = 0.30;
uniform float wind_freq = 2.2;
uniform float u_time = 0.0;
uniform float u_wind = 0.30;
uniform float u_gust = 0.18;
uniform vec3 backlight_col : source_color = vec3(0.38, 0.34, 0.12);

varying vec3 v_tint;
varying float v_height;

void vertex() {
	vec3 origin = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = origin.x * 0.21 + origin.z * 0.17;
	float sway = sin(u_time * wind_freq + ph) * 0.6 + sin(u_time * wind_freq * 2.3 + ph * 1.7) * 0.32;
	float gust = sin(u_time * 0.55 + origin.x * 0.05 + origin.z * 0.04) * 0.5 + 0.5;
	float bend = (u_wind * 0.55 + gust * u_gust) * wind_amp;
	float k = UV.y * UV.y;
	VERTEX.x += (sway * 0.55 + 0.8) * bend * k;
	VERTEX.z += (cos(u_time * wind_freq * 0.8 + ph) * 0.4 + 0.3) * bend * k * 0.6;
	v_tint = COLOR.rgb;
	v_height = clamp(UV.y, 0.0, 1.0);
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	// Subtle crown/base AO shading so leaves feel volumetric, never flat cards
	float ao_grad = mix(0.68, 1.12, v_height);
	ALBEDO = c.rgb * tint * v_tint * ao_grad;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_cut;
	ROUGHNESS = 0.82;
	SPECULAR = 0.18;
	BACKLIGHT = backlight_col * (0.65 + 0.70 * v_height);
}
