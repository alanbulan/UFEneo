class_name UfeWindowFitter
extends RefCounted
## 窗口整数倍初始化与 640x360 原生视口等比缩放适应。

const NATIVE_SIZE := Vector2i(640, 360)


static func size_window(app: Control) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var window := app.get_window()
	if window == null or window.mode != Window.MODE_WINDOWED:
		return
	# 审片显式指定的窗口尺寸优先于按屏幕自动放大，便于逐项核 720/1080。
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-size="):
			var parts := arg.trim_prefix("--capture-size=").split("x")
			if parts.size() == 2 and parts[0].is_valid_int() and parts[1].is_valid_int():
				window.size = Vector2i(int(parts[0]), int(parts[1]))
				window.move_to_center()
			return
	var usable := DisplayServer.screen_get_usable_rect(window.current_screen).size
	var factor := 1
	for candidate in [6, 5, 4, 3, 2]:
		if NATIVE_SIZE.x * candidate <= usable.x and NATIVE_SIZE.y * candidate <= usable.y:
			factor = candidate
			break
	var target := NATIVE_SIZE * factor
	if target == window.size:
		return
	window.size = target
	window.move_to_center()


static func fit(viewport_size: Vector2, image: Control) -> void:
	var factor := minf(viewport_size.x / NATIVE_SIZE.x, viewport_size.y / NATIVE_SIZE.y)
	if factor <= 0.0:
		return
	image.size = Vector2(NATIVE_SIZE)
	image.scale = Vector2.ONE * factor
	image.position = ((viewport_size - image.size * factor) * 0.5).round()
