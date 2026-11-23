shader_type canvas_item;
uniform bool red_timer = false;
uniform bool hit_flash = false;
uniform float chill_amount : hint_range(0.0, 1.0) = 0.0;
uniform float effect_time = 0.0;
varying vec4 vertex_tint;
void vertex() { vertex_tint=COLOR; }
void fragment() {
	vec4 pixel = texture(TEXTURE, UV);
	if (red_timer && pixel.b > pixel.r + 0.16 && pixel.g > 0.38) {
		pixel.rgb = vec3(1.0, 0.12 + pixel.g * 0.12, 0.12);
	}
	if (chill_amount > 0.0 && pixel.a >= 0.5) {
		float step_t = floor(effect_time * 8.0);
		float edge = 0.0;
		edge += step(texture(TEXTURE, UV + vec2(TEXTURE_PIXEL_SIZE.x, 0.0)).a, 0.49);
		edge += step(texture(TEXTURE, UV - vec2(TEXTURE_PIXEL_SIZE.x, 0.0)).a, 0.49);
		edge += step(texture(TEXTURE, UV + vec2(0.0, TEXTURE_PIXEL_SIZE.y)).a, 0.49);
		edge += step(texture(TEXTURE, UV - vec2(0.0, TEXTURE_PIXEL_SIZE.y)).a, 0.49);
		float rim = clamp(edge, 0.0, 1.0);
		vec2 cell = floor(UV / TEXTURE_PIXEL_SIZE);
		float glint = step(0.84, fract(sin(dot(cell + vec2(step_t * 3.0, step_t * 7.0), vec2(12.9898, 78.233))) * 43758.5453));
		float frost_mix = (0.34 + 0.14 * rim + 0.12 * glint) * chill_amount;
		vec3 ice_tint = mix(vec3(0.55, 0.90, 1.0), vec3(0.88, 0.98, 1.0), max(rim, glint));
		pixel.rgb = mix(pixel.rgb, ice_tint, frost_mix);
	}
	if (hit_flash) pixel.rgb=vec3(1.0);
	COLOR = pixel * vertex_tint;
}
