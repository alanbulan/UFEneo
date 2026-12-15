shader_type canvas_item;

void fragment() {
	if (COLOR.r > max(COLOR.g, COLOR.b) * 1.6) {
		COLOR.rgb = vec3(COLOR.b, mix(COLOR.g, COLOR.r, 0.49), COLOR.r * 1.28);
	}
}
