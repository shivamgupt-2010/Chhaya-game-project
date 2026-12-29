shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform float alpha_cutoff = 0.30;
uniform float wind_amp = 0.12;
uniform float wind_freq = 1.6;
uniform float wind_strength = 0.30;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h_mask = clamp(VERTEX.y, 0.0, 1.8) / 1.8;
	float phase = wp.x * 0.37 + wp.z * 0.29;
	float sway = sin(TIME * wind_freq + phase) + 0.45 * sin(TIME * wind_freq * 2.3 + phase * 1.7);
	VERTEX.x += sway * wind_amp * wind_strength * h_mask;
	VERTEX.z += sway * wind_amp * 0.6 * wind_strength * h_mask;
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	if (tex.a < alpha_cutoff) {
		discard;
	}
	ALBEDO = tex.rgb * COLOR.rgb;
	ROUGHNESS = 0.82;
	METALLIC = 0.0;
}
