class_name UfeReviewUIEvents
extends RefCounted


static func tap(app: Node, code: Key) -> void:
	for pressed in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = pressed
		app.get_viewport().push_input(event)


static func hover(app: Node, native_point: Vector2) -> Vector2:
	var point: Vector2 = app.image.get_global_transform_with_canvas() * native_point
	var motion := InputEventMouseMotion.new()
	motion.position = point
	motion.global_position = point
	app.get_viewport().push_input(motion)
	return point


static func click(app: Node, native_point: Vector2) -> void:
	var point := hover(app, native_point)
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.position = point
		event.global_position = point
		event.button_index = MOUSE_BUTTON_LEFT
		event.pressed = pressed
		app.get_viewport().push_input(event)


static func click_button(app: Node, text: String) -> bool:
	for button in app.viewport.find_children("*", "Button", true, false):
		if button.is_visible_in_tree() and button.text == text and not button.disabled:
			click(app, button.get_global_rect().get_center())
			return true
	return false
