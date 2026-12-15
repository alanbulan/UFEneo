class_name PixelButton
extends Button
var caption: Label
var _highlighted: bool = false
var _disabled: bool = false
func _init(value: String = "") -> void:
	theme = PixelPanel.NEO_THEME
	theme_type_variation = "PixelButton"
	text = value
	custom_minimum_size.y = 28
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

func _ready() -> void:
	# Button的focus纹理最后绘制；子Label在所有纹理之上，原文字保持布局/可访问名称。
	caption=Label.new()
	caption.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	PixelTextBounds.layout(self,caption)
	caption.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	caption.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	caption.mouse_filter=Control.MOUSE_FILTER_IGNORE
	caption.add_theme_color_override("font_color",Color.WHITE)
	caption.add_theme_color_override("font_outline_color",Color("101827"))
	caption.add_theme_constant_override("outline_size",2)
	add_child(caption)
	for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color","font_disabled_color","font_hover_pressed_color"]:
		add_theme_color_override(state,Color.TRANSPARENT)
	_refresh_caption(true)

func _process(_delta: float) -> void:
	if is_visible_in_tree(): _refresh_caption()

func add_direction(direction: int) -> void:
	var symbol:=PixelArt.new("d"+str(direction))
	symbol.size=Vector2(16,16)
	add_child(symbol)
	symbol.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT if direction==4 else Control.PRESET_CENTER_RIGHT,Control.PRESET_MODE_KEEP_SIZE)
	var shift:=13 if direction==4 else -13
	symbol.offset_left+=shift;symbol.offset_right+=shift
	symbol.use_parent_material=true
	if direction==4:caption.offset_left+=12
	else:caption.offset_right-=12
	custom_minimum_size.x+=12

func _refresh_caption(force: bool = false) -> void:
	var highlighted := (has_focus() or is_hovered()) and not disabled
	if not force and caption.text == text and _highlighted == highlighted and _disabled == disabled and caption.horizontal_alignment == alignment: return
	_highlighted = highlighted
	_disabled = disabled
	caption.text=text
	caption.horizontal_alignment=alignment
	caption.modulate=Color("acb8cd") if disabled else Color("ffd166") if highlighted and theme_type_variation!="PixelOption" else Color.WHITE
	if theme_type_variation=="PixelConfirm":self_modulate=Color(1.32,1.32,1.32) if highlighted else Color.WHITE
	caption.text_overrun_behavior=TextServer.OVERRUN_NO_TRIMMING
	if not text.is_empty():
		var margin:=PixelTextBounds.insets(self)
		custom_minimum_size.x=maxf(custom_minimum_size.x,caption.get_minimum_size().x+margin.x+margin.z+4)
		custom_minimum_size.y=maxf(custom_minimum_size.y,caption.get_minimum_size().y+margin.y+margin.w+4)
