class_name UfeBattleScreen
extends Control

var viewport := SubViewport.new()
var image := SubViewportContainer.new()
var _hud: UfeBattleHUD
var _overlay: UfeTrainingOverlay
var _gamepads: Array[bool] = [false, false]
var _menu_gamepad: bool = false


func _init(view: UfeSideView, hud: UfeBattleHUD, overlay: UfeTrainingOverlay, front: UfeFrontEnd) -> void:
	_hud = hud
	_overlay = overlay
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	image.stretch = true
	image.stretch_shrink = 1
	image.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	image.size = Vector2(UfeWindowFitter.NATIVE_SIZE)
	add_child(image)
	viewport.size = UfeWindowFitter.NATIVE_SIZE
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	image.add_child(viewport)
	viewport.add_child(view)
	var ui_layer := CanvasLayer.new()
	viewport.add_child(ui_layer)
	ui_layer.add_child(hud)
	ui_layer.add_child(overlay)
	overlay.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	overlay.offset_top = 56
	overlay.offset_bottom = 56
	hud.framing_top_overlays.append(overlay)
	view.framing_safe_provider = hud.battle_safe_rect
	view.framing_zoom_safe_provider = hud.battle_zoom_rect
	ui_layer.add_child(front)
	front.hide()


func _ready() -> void:
	resized.connect(_fit)
	_fit()


func track_device(event: InputEvent) -> void:
	var gamepad := event is InputEventJoypadButton or event is InputEventJoypadMotion
	if event is InputEventJoypadMotion:
		if absf(event.axis_value) < 0.6: return
	elif not (gamepad or event is InputEventKey) or not event.is_pressed() or event.is_echo():
		return
	var changed := _menu_gamepad != gamepad
	if gamepad:
		var player := UfeInputRouter.slots.devices.find(event.device)
		if player < 0: return
		changed = changed or not _gamepads[player]
		_gamepads[player] = true
	else:
		for player in range(2):
			if _gamepads[player] and UfeInputRouter.matches_player(event, player):
				_gamepads[player] = false
				changed = true
	if not changed: return
	_menu_gamepad = gamepad
	refresh_bindings()


func refresh_bindings() -> void:
	for player in range(2):
		if UfeInputRouter.slots.devices[player] < 0: _gamepads[player] = false
	if not _gamepads.has(true): _menu_gamepad = false
	_hud.update_bindings(_gamepads, _menu_gamepad)
	_overlay.update_bindings(_gamepads)


func _fit() -> void:
	UfeWindowFitter.fit(size, image)
