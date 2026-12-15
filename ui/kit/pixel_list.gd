class_name PixelList
extends ScrollContainer
var rows := VBoxContainer.new()
func _init() -> void:
	theme = PixelPanel.NEO_THEME
	horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	add_child(rows)
