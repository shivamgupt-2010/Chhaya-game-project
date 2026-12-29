shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform float exposure = 1.18;
uniform float saturation = 1.06;
uniform float contrast = 1.04;
uniform vec3 tint : source_color = vec3(0.96, 1.0, 1.04);
uniform float vignette = 0.24;
uniform float grain = 0.014;
uniform float flash = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb * exposure * tint;
	c += vec3(0.32, 0.38, 0.55) * flash * 0.28;
	float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = mix(vec3(lum), c, saturation);
	c = (c - 0.5) * contrast + 0.5;
	vec2 q = UV - 0.5;
	float v = 1.0 - smoothstep(0.36, 0.88, length(q) * 1.25);
	c *= mix(1.0, v, vignette);
	c += (hash(UV * vec2(1280.0, 720.0) + floor(TIME * 24.0)) - 0.5) * grain;
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
