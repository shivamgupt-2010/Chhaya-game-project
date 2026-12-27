shader_type canvas_item;
render_mode unshaded;

// Final grade pass (lightweight, Mobile-friendly): exposure trim, saturation/contrast, split-tone tint,
// soft vignette and a faint film grain. Tonemapping (Filmic) and bloom are done by WorldEnvironment,
// so this shader only refines the already tonemapped LDR image — mirrors the preview post pass.

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform float exposure = 1.0;
uniform float saturation = 1.0;
uniform float contrast = 1.0;
uniform vec3 tint : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 shadow_tint : source_color = vec3(0.94, 0.96, 1.02);
uniform float vignette = 0.22;
uniform float grain = 0.022;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	c *= exposure;
	// gentle shadow lift toward a cool, slightly desaturated shadow (avoids near-black crushed shadows)
	float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
	c = mix(c, c * shadow_tint + vec3(0.012, 0.013, 0.016) * (1.0 - lum), 0.55);
	c = mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, saturation);
	c = (c - 0.5) * contrast + 0.5;
	c *= tint;
	vec2 q = UV - 0.5;
	float v = 1.0 - smoothstep(0.34, 0.86, length(q) * 1.28);
	c *= mix(1.0, v, vignette);
	c += (hash(UV * vec2(1920.0, 1080.0) + floor(TIME * 24.0)) - 0.5) * grain;
	COLOR = vec4(clamp(c, 0.0, 1.0), 1.0);
}
