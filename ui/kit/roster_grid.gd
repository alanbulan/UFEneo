class_name RosterGrid
extends ScrollContainer
signal picked(index: int)
signal view_changed
const COLS=10
const ROW_HEIGHT=36
const PORTRAIT_ROW_HEIGHT=54
var row_height := ROW_HEIGHT
var mode := "cpu"
var model: UfeRosterModel
var selected_ids: Array=["ultraman","zetton"]
var column:=VBoxContainer.new()
var before:=Control.new()
var grid:=GridContainer.new()
var after:=Control.new()
var first_row: int=-1
var loaded_cells: int=0
var cells: Array=[]
var pictures: Array=[]
var markers: Array=[]
func _init() -> void:
	theme=PixelPanel.NEO_THEME
	horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	custom_minimum_size=Vector2(0,80)
	clip_contents=true
	size_flags_vertical=Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation",0)
	column.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	add_child(column)
	column.add_child(before)
	grid.columns=COLS
	grid.add_theme_constant_override("h_separation",2)
	grid.add_theme_constant_override("v_separation",2)
	column.add_child(grid)
	column.add_child(after)
	resized.connect(refresh)
	get_v_scroll_bar().value_changed.connect(_scroll_changed)
func bind(value: UfeRosterModel, portraits: bool = false, game_mode: String = "cpu") -> void:
	model=value
	mode=game_mode
	row_height=PORTRAIT_ROW_HEIGHT if portraits else ROW_HEIGHT
	first_row=-1
	scroll_vertical=0
	refresh()
func _scroll_changed(_value: float) -> void:
	@warning_ignore("integer_division")
	if model!=null and first_row!=scroll_vertical/row_height:refresh()
	else:view_changed.emit()
func make_cell() -> void:
	var cell:=PixelButton.new()
	cell.theme_type_variation="PixelListItem"
	cell.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	cell.focus_mode=Control.FOCUS_NONE
	cell.clip_contents=true
	grid.add_child(cell)
	cell.set_process(false)
	var picture:=PixelArt.new("",Vector2(32,26))
	cell.add_child(picture)
	picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	picture.offset_top=3
	picture.offset_bottom=-3
	var cursors_for_cell: Array=[]
	for player in range(2):
		var cursor:=SelectCursor.new(player)
		cell.add_child(cursor)
		cursor.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		var tag:=Label.new()
		tag.text=str(player+1)+"P"
		tag.theme_type_variation="PlayerOneLabel" if player==0 else "PlayerTwoLabel"
		tag.add_theme_color_override("font_outline_color",Color("090f25"))
		tag.add_theme_constant_override("outline_size",2)
		tag.mouse_filter=Control.MOUSE_FILTER_IGNORE
		cursor.add_child(tag)
		tag.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		tag.horizontal_alignment=HORIZONTAL_ALIGNMENT_LEFT if player==0 else HORIZONTAL_ALIGNMENT_RIGHT
		tag.vertical_alignment=VERTICAL_ALIGNMENT_BOTTOM
		tag.offset_left=4;tag.offset_right=-4;tag.offset_bottom=-3
		cursors_for_cell.append(cursor)
	cell.pressed.connect(func():picked.emit(int(cell.get_meta("index"))))
	cells.append(cell)
	pictures.append(picture)
	markers.append(cursors_for_cell)
func refresh() -> void:
	if model==null:return
	var total:=ceili(model.filtered.size()/float(COLS))
	@warning_ignore("integer_division")
	first_row=clampi(scroll_vertical/row_height,0,maxi(0,total-1))
	var count:=mini(maxi(0,total-first_row),ceili(maxf(size.y,80)/row_height)+1)
	before.custom_minimum_size.y=first_row*row_height
	after.custom_minimum_size.y=maxi(0,total-first_row-count)*row_height
	var start:=first_row*COLS
	var end:=mini(model.filtered.size(),(first_row+count)*COLS)
	loaded_cells=end-start
	while cells.size()<loaded_cells:make_cell()
	for slot in range(cells.size()):
		var cell: PixelButton=cells[slot]
		cell.visible=slot<loaded_cells
		if slot>=loaded_cells:continue
		var index:=start+slot
		var entry: Dictionary=model.filtered[index]
		var issue:=model.selection_issue(str(entry.id),mode)
		cell.custom_minimum_size=Vector2(56,row_height-2)
		cell.self_modulate=Color.WHITE if issue.is_empty() else Color("596889")
		cell.set_meta("index",index)
		cell.set_meta("fighter_id",str(entry.id))
		cell.tooltip_text=UfeFighterDisplay.full_name(str(entry.id))+("" if issue.is_empty() else " · "+issue)
		pictures[slot].texture=UfeFighterDisplay.portrait(str(entry.id))
		pictures[slot].modulate=Color.WHITE if issue.is_empty() else Color("8994ad")
	update_selection()
	view_changed.emit()
func update_selection() -> void:
	for slot in range(loaded_cells):
		var id:=str(cells[slot].get_meta("fighter_id"))
		for player in range(2):markers[slot][player].visible=id==selected_ids[player]
func in_view(index: int) -> bool:
	@warning_ignore("integer_division")
	var top:=index/COLS*row_height
	return top+row_height-2>scroll_vertical and top<scroll_vertical+size.y
func reveal(index: int) -> void:
	if index<0 or index>=model.filtered.size():return
	@warning_ignore("integer_division")
	var top:=index/COLS*row_height
	if top<scroll_vertical:scroll_vertical=top
	elif top+row_height-2>scroll_vertical+size.y:scroll_vertical=top+row_height-2-int(size.y)
	update_selection()
