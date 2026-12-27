shader_type canvas_item;
render_mode unshaded;

// Forward+ cinematic final grade paired with AgX tonemapping:
// warm golden sunlit highlights vs cool mountain-blue shadows, restrained vignette & film grain.

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform float exposure = 1.0;
uniform float saturation = 1.04;
uniform float contrast = 1.04;
uniform vec3 tint : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 shadow_tint : source_color = vec3(0.88, 0.94, 1.06);
uniform vec3 highlight_tint : source_color = vec3(1.04, 1.00, 0.93);
uniform float vignette = 0.24;
uniform float grain = 0.018;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb * exposure;
	float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
	// Cool mountain shadows vs warm golden temple highlights
	vec3 split = mix(shadow_tint, highlight_tint, smoothstep(0.18, 0.82, lum));
	c = mix(c, c * split + vec3(0.008, 0.012, 0.020) * (1.0 - lum), 0.42);
	float lum2 = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = mix(vec3(lum2), c, saturation);
	c = (c - 0.5) * contrast + 0.5;
	c *= tint;
	vec2 q = UV - 0.5;
	float v = 1.0 - smoothstep(0.36, 0.88, length(q) * 1.25);
	c *= mix(1.0, v, vignette);
	c += (hash(UV * vec2(1920.0, 1080.0) + floor(TIME * 24.0)) - 0.5) * grain;
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
