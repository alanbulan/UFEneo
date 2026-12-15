class_name PixelChoice
extends Button
## 保留选项接口；像素组件弹层允许每行按本人/形态使用主题颜色。
signal item_selected(index: int)
const ARROW_INSET := 40.0
static var active_choice: PixelChoice
var caption: Label
var arrow:=PixelArt.new("d2")
var selected: int=-1
var item_count: int:
	get:return items.size()
var items: Array[Dictionary]=[]
var popup:=Control.new()
var panel:=PixelPanel.new("dialog")
var options:=VBoxContainer.new()
var scroll:=ScrollContainer.new()
var popup_index: int=-1
var align_popup_right:=false

func _init() -> void:
	theme=PixelPanel.NEO_THEME
	theme_type_variation="PixelChoice"
	custom_minimum_size=Vector2(92,28)
	texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
	clip_text=true
	text_overrun_behavior=TextServer.OVERRUN_NO_TRIMMING
	pressed.connect(show_popup)

func _ready() -> void:
	add_to_group(&"pixel_choices")
	caption=Label.new()
	caption.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	PixelTextBounds.layout(self,caption)
	caption.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	caption.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	caption.mouse_filter=Control.MOUSE_FILTER_IGNORE
	caption.add_theme_constant_override("outline_size",2)
	caption.add_theme_color_override("font_outline_color",Color("101827"))
	add_child(caption)
	var socket:=NinePatchRect.new()
	socket.mouse_filter=Control.MOUSE_FILTER_IGNORE
	socket.texture=theme.get_icon("list_selected","NeoKit")
	for side in [SIDE_LEFT,SIDE_TOP,SIDE_RIGHT,SIDE_BOTTOM]:socket.set_patch_margin(side,6)
	socket.size=Vector2(32,20)
	socket.use_parent_material=true
	add_child(socket)
	socket.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT,Control.PRESET_MODE_KEEP_SIZE)
	socket.offset_left-=5;socket.offset_right-=5
	socket.add_child(arrow)
	arrow.use_parent_material=true
	arrow.size=Vector2(16,16)
	arrow.set_anchors_and_offsets_preset(Control.PRESET_CENTER,Control.PRESET_MODE_KEEP_SIZE)
	for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color","font_disabled_color","font_hover_pressed_color"]:add_theme_color_override(state,Color.TRANSPARENT)
	popup.hide()
	popup.top_level=true
	popup.z_index=100
	popup.mouse_filter=Control.MOUSE_FILTER_STOP
	popup.gui_input.connect(_outside_input)
	popup.visibility_changed.connect(_popup_visibility_changed)
	add_child(popup)
	popup.add_child(panel)
	scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus=true
	panel.add_child(scroll)
	options.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	options.add_theme_constant_override("separation",0)
	scroll.add_child(options)
	resized.connect(_refresh_caption)
	_refresh_caption()

func add_item(label: String, id: int=-1) -> void:
	items.append({"text":label,"id":id if id>=0 else items.size(),"metadata":null,"disabled":false,"tooltip":"","identity":""})
	if selected<0:select(0)

func clear() -> void:
	popup.hide()
	items.clear()
	selected=-1
	_refresh_caption()

func select(index: int) -> void:
	selected=index if index>=0 and index<items.size() else -1
	_refresh_caption()

func get_item_text(index: int) -> String:return str(items[index].text)
func get_item_metadata(index: int) -> Variant:return items[index].metadata
func get_item_id(index: int) -> int:return int(items[index].id)
func get_selected_id() -> int:return get_item_id(selected) if selected>=0 else -1
func get_item_index(id: int) -> int:
	for index in range(items.size()):
		if get_item_id(index)==id:return index
	return -1
func set_item_text(index: int, value: String) -> void:
	items[index].text=value
	if index==selected:_refresh_caption()
func is_item_disabled(index: int) -> bool:return bool(items[index].disabled)
func set_item_metadata(index: int, value: Variant) -> void:items[index].metadata=value
func set_item_tooltip(index: int, value: String) -> void:items[index].tooltip=value
func set_item_disabled(index: int, value: bool) -> void:items[index].disabled=value
func set_item_identity(index: int, id: String) -> void:
	items[index].identity=id
	if index==selected:_refresh_caption()

func get_popup() -> Control:return popup

func _outside_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_LEFT,MOUSE_BUTTON_RIGHT]:
		popup.accept_event()
		if event.button_index==MOUSE_BUTTON_LEFT:
			for choice: PixelChoice in get_tree().get_nodes_in_group(&"pixel_choices"):
				if choice==self or choice.get_viewport()!=get_viewport() or not choice.is_visible_in_tree() or choice.disabled:continue
				if choice.get_global_rect().has_point(event.position):
					choice.show_popup()
					return
		popup.hide()

func _popup_visibility_changed() -> void:
	if popup.visible:return
	arrow.texture=theme.get_icon("d2","NeoKit")
	if active_choice!=self:return
	active_choice=null
	if is_visible_in_tree():grab_focus()

func _exit_tree() -> void:
	if active_choice==self:active_choice=null

static func handle_active_input(event: InputEvent) -> bool:
	if not is_instance_valid(active_choice) or not active_choice.popup.visible:return false
	if not event is InputEventKey and not event is InputEventJoypadButton and not event is InputEventJoypadMotion:return false
	if event.is_action_pressed("ui_cancel") or (event is InputEventKey and event.pressed and event.keycode==KEY_ESCAPE) or (event is InputEventJoypadButton and event.pressed and event.button_index==JOY_BUTTON_B):
		active_choice.popup.hide()
	elif event.is_action_pressed("ui_up") or (event is InputEventKey and event.pressed and event.keycode==KEY_W) or (event is InputEventJoypadButton and event.pressed and event.button_index==JOY_BUTTON_DPAD_UP):
		active_choice._move_popup(-1)
	elif event.is_action_pressed("ui_down") or (event is InputEventKey and event.pressed and event.keycode==KEY_S) or (event is InputEventJoypadButton and event.pressed and event.button_index==JOY_BUTTON_DPAD_DOWN):
		active_choice._move_popup(1)
	elif event.is_action_pressed("ui_accept") or (event is InputEventKey and event.pressed and event.keycode in [KEY_J,KEY_KP_1]) or (event is InputEventJoypadButton and event.pressed and event.button_index==JOY_BUTTON_A):
		active_choice._activate_popup(active_choice.popup_index)
	return true

func _move_popup(step: int) -> void:
	for attempt in range(items.size()):
		popup_index=posmod(popup_index+step,items.size())
		if not is_item_disabled(popup_index):
			var button:=options.get_child(popup_index) as Button
			button.grab_focus()
			scroll.ensure_control_visible(button)
			return

func _activate_popup(index: int) -> void:
	if index<0 or index>=items.size() or is_item_disabled(index):return
	select(index)
	popup.hide()
	item_selected.emit(index)

func show_popup() -> void:
	if disabled or items.is_empty() or popup.visible:return
	var previous:=active_choice
	active_choice=self
	if is_instance_valid(previous) and previous!=self:previous.popup.hide()
	popup_index=selected
	for child in options.get_children():options.remove_child(child);child.queue_free()
	var focus_item: Button
	for index in range(items.size()):
		var button:=PixelButton.new(get_item_text(index))
		button.theme_type_variation="PixelOption"
		button.material=material
		button.alignment=HORIZONTAL_ALIGNMENT_LEFT
		button.disabled=is_item_disabled(index)
		if index==selected:button.add_theme_stylebox_override("normal",theme.get_stylebox("pressed","PixelListItem"))
		button.tooltip_text=str(items[index].tooltip)
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		options.add_child(button)
		button.caption.add_theme_color_override("font_color",Color.WHITE if button.disabled else UfeFighterDisplay.name_color(str(items[index].identity)))
		button.pressed.connect(func():_activate_popup(index))
		button.focus_entered.connect(func():popup_index=index)
		if index==selected and not button.disabled:focus_item=button
	popup.size=get_viewport_rect().size
	popup.show()
	var minimum:=options.get_combined_minimum_size()
	var margin:=panel.get_theme_stylebox("panel").get_minimum_size()
	var bounds:=get_global_rect()
	var below:=popup.size.y-bounds.end.y
	var above:=below<minf(minimum.y+margin.y,220.0) and bounds.position.y>below
	var limit:=minf(220.0,(bounds.position.y if above else below)-margin.y-4)
	var gutter:=scroll.get_v_scroll_bar().get_combined_minimum_size().x if minimum.y>limit else 0.0
	scroll.custom_minimum_size=Vector2(maxf(size.x-margin.x,minimum.x+gutter),minf(limit,minimum.y))
	panel.size=scroll.custom_minimum_size+margin
	var left:=bounds.end.x-panel.size.x if align_popup_right else bounds.position.x
	panel.position=Vector2(clampf(left,0,popup.size.x-panel.size.x),bounds.position.y-panel.size.y if above else bounds.end.y)
	arrow.texture=theme.get_icon("d8","NeoKit")
	if focus_item!=null:
		focus_item.grab_focus()
		scroll.ensure_control_visible.call_deferred(focus_item)

func _refresh_caption() -> void:
	if caption==null:return
	caption.text=get_item_text(selected) if selected>=0 else ""
	caption.add_theme_color_override("font_color",UfeFighterDisplay.name_color(str(items[selected].identity)) if selected>=0 else UfeFighterDisplay.name_color(""))
	var margin:=PixelTextBounds.insets(self)
	custom_minimum_size.y=maxf(28,caption.get_minimum_size().y+margin.y+margin.w+4)
