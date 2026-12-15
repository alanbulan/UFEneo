class_name UfeBattleScreen
extends Control

var viewport := SubViewport.new()
var image := SubViewportContainer.new()


func _init(view: UfeSideView, hud: UfeBattleHUD, overlay: UfeTrainingOverlay, front: UfeFrontEnd) -> void:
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


func _fit() -> void:
	UfeWindowFitter.fit(size, image)
