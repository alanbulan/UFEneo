class_name UfeStageMusicSelect
extends VBoxContainer
signal confirmed(options: Dictionary)
signal back_requested
signal preview_requested(id: String)
const COLUMNS := 3
var options: Dictionary={}
var fighter_ids: Array=[]
var form_ids: Array=[]
var volume_slider: PixelSlider
var back_button: PixelButton
var begin_button: PixelButton
var category_choice: PixelChoice
var stage_scroll: ScrollContainer
var stage_cards: Array=[]
var stage_names: Array=[]
var track_choice: PixelChoice
var selected_name: Label
var detail: Label
var dynamic_button: PixelButton
var save_status: Label
var stage_preview: PixelArt
var pending_stage:=false

func _ready() -> void:
	options=UfePlayerSettings.values()
	options["battle_stage"]=UfeBattleStageCatalog.valid_id(str(options.get("battle_stage",UfeBattleStageCatalog.default_id())))
	options["battle_music"]=UfeBattleMusicCatalog.valid_choice(str(options.get("battle_music","auto")))
	options["dynamic_music"]=bool(options.get("dynamic_music",true))
	theme=PixelPanel.NEO_THEME
	add_theme_constant_override("separation",6)
	var body:=HBoxContainer.new();body.size_flags_vertical=Control.SIZE_EXPAND_FILL;body.add_theme_constant_override("separation",8);add_child(body)
	var stages:=VBoxContainer.new();stages.size_flags_horizontal=Control.SIZE_EXPAND_FILL;body.add_child(stages)
	category_choice=PixelChoice.new();stages.add_child(category_choice)
	for category in [["all","全部场景"],["classic","经典地点"],["solar","八大行星＋冥王星"],["original","原创场景"]]:
		if category[0]!="all" and not UfeBattleStageCatalog.entries().any(func(stage: Dictionary):return str(stage.get("category","original"))==category[0]):continue
		category_choice.add_item(category[1]);category_choice.set_item_metadata(category_choice.item_count-1,category[0])
	category_choice.select(0);category_choice.item_selected.connect(_apply_category)
	stage_scroll=ScrollContainer.new();stage_scroll.custom_minimum_size.y=160;stage_scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL;stage_scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED;stage_scroll.follow_focus=true;stages.add_child(stage_scroll)
	var grid:=GridContainer.new();grid.columns=COLUMNS;grid.add_theme_constant_override("h_separation",4);grid.add_theme_constant_override("v_separation",4);stage_scroll.add_child(grid)
	for stage in UfeBattleStageCatalog.entries():
		var tile:=PixelButton.new("");tile.custom_minimum_size=Vector2(128,67);tile.size_flags_horizontal=Control.SIZE_EXPAND_FILL;tile.tooltip_text=str(stage.name);grid.add_child(tile)
		var inside:=VBoxContainer.new();inside.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);inside.offset_left=3;inside.offset_top=3;inside.offset_right=-3;inside.offset_bottom=-3;inside.mouse_filter=Control.MOUSE_FILTER_IGNORE;inside.add_theme_constant_override("separation",1);tile.add_child(inside)
		var picture:=PixelArt.new();picture.texture=load(str(stage.thumbnail));picture.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED;picture.size_flags_vertical=Control.SIZE_EXPAND_FILL;inside.add_child(picture)
		var name_label:=_label(inside,str(stage.name),10);name_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
		stage_cards.append(tile);stage_names.append(name_label)
		tile.pressed.connect(_choose_stage.bind(str(stage.id)))
	detail=_label(stages,"",10);detail.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;detail.custom_minimum_size.y=25
	var panel:=PixelPanel.new();panel.custom_minimum_size.x=200;body.add_child(panel)
	var music:=VBoxContainer.new();music.add_theme_constant_override("separation",3);panel.add_child(music)
	var image:=Control.new();image.custom_minimum_size.y=76;music.add_child(image)
	stage_preview=PixelArt.stage_banner(image,options.battle_stage)
	selected_name=_label(image,"",14)
	selected_name.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	selected_name.vertical_alignment=VERTICAL_ALIGNMENT_BOTTOM
	selected_name.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	selected_name.add_theme_constant_override("outline_size",3)
	selected_name.add_theme_color_override("font_outline_color",Color("050d23"))
	_label(music,"战斗配乐",12).modulate=Color("ffda88")
	track_choice=PixelChoice.new();music.add_child(track_choice)
	for track in UfeBattleMusicCatalog.options():
		track_choice.add_item(str(track.name));var index: int=track_choice.item_count-1;track_choice.set_item_metadata(index,str(track.id))
		if str(track.id)==str(options.battle_music):track_choice.select(index)
	track_choice.item_selected.connect(_choose_music)
	var note:=_label(music,_auto_hint(),10);note.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;note.size_flags_vertical=Control.SIZE_EXPAND_FILL
	dynamic_button=PixelButton.new("");music.add_child(dynamic_button);dynamic_button.pressed.connect(_toggle_dynamic)
	var volume:=_label(music,"音乐音量   %d%%" % (float(options.music)*100),12)
	var slider:=PixelSlider.new();volume_slider=slider;slider.min_value=0;slider.max_value=100;slider.step=1;slider.value=float(options.get("music",0.65))*100;music.add_child(slider)
	slider.value_changed.connect(func(value: float):
		options.music=value/100.0;volume.text="音乐音量   %d%%"%value
		UfePlayerSettings.preview_volume("music",options.music))
	slider.committed.connect(_persist)
	var row:=HBoxContainer.new();row.add_theme_constant_override("separation",6);add_child(row)
	var back:=PixelButton.new("返回选人");back_button=back;back.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(back);back.pressed.connect(func():back_requested.emit())
	save_status=_label(row,"",10);save_status.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER;save_status.custom_minimum_size.x=202
	var begin:=PixelButton.new("开始对战");begin_button=begin;begin.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(begin);begin.pressed.connect(func():_persist();confirmed.emit(options.duplicate(true)))
	begin.theme_type_variation="PixelConfirm"
	begin.add_direction(6)
	_refresh()

func _exit_tree() -> void:
	if pending_stage:_persist()

func _label(parent: Node,value: String,font_size: int) -> Label:
	var label:=Label.new();label.text=value;label.add_theme_font_size_override("font_size",font_size);label.mouse_filter=Control.MOUSE_FILTER_IGNORE;parent.add_child(label);return label

func _choose_stage(id: String, preview_only: bool=false) -> void:
	if id!=options.battle_stage:
		options.battle_stage=id
		pending_stage=true
		_refresh()
	if pending_stage and not preview_only:_persist()

func _choose_music(index: int) -> void:
	options.battle_music=str(track_choice.get_item_metadata(index));_persist()
	var selected: String=str(options.battle_music)
	preview_requested.emit(UfeBattleMusicCatalog.for_fighter(str(fighter_ids[0]),str(form_ids[0]) if not form_ids.is_empty() else "") if selected=="auto" and not fighter_ids.is_empty() else selected)

func _toggle_dynamic() -> void:
	options.dynamic_music=not bool(options.dynamic_music);_persist();_refresh()

func _persist() -> void:
	var error: Error=UfePlayerSettings.apply({"battle_stage":options.battle_stage,"battle_music":options.battle_music,"dynamic_music":options.dynamic_music,"music":options.get("music",0.65)})
	pending_stage=error!=OK
	if save_status!=null:save_status.text="偏好已保存" if error==OK else "偏好保存失败，当前局仍可使用"

func _refresh() -> void:
	var current:=UfeBattleStageCatalog.get_stage(str(options.battle_stage))
	selected_name.text=str(current.name)
	if pending_stage:save_status.text=selected_name.text
	stage_preview.texture=load(str(current.thumbnail))
	detail.text=str(current.get("summary",""))
	dynamic_button.text="高光变化："+("开启" if bool(options.dynamic_music) else "关闭")
	var stages:=UfeBattleStageCatalog.entries()
	for i in range(stage_names.size()):
		var selected:=str(stages[i].id)==str(options.battle_stage)
		stage_names[i].text=str(stages[i].name)+(" ✓" if selected else "")
		stage_names[i].modulate=Color("ffda88") if selected else Color.WHITE

func focus_current() -> void:
	var stages:=UfeBattleStageCatalog.entries()
	for i in range(stages.size()):
		if str(stages[i].id)==str(options.battle_stage):stage_cards[i].grab_focus();stage_scroll.ensure_control_visible(stage_cards[i]);return

func _apply_category(index: int) -> void:
	var selected: String=str(category_choice.get_item_metadata(index))
	var stages:=UfeBattleStageCatalog.entries()
	for i in range(stage_cards.size()):stage_cards[i].visible=selected=="all" or str(stages[i].get("category","original"))==selected
	stage_scroll.scroll_vertical=0
	var current:=UfeBattleStageCatalog.get_stage(options.battle_stage)
	if selected!="all" and str(current.get("category","original"))!=selected:
		for index_in_grid in range(stage_cards.size()):
			if stage_cards[index_in_grid].visible:
				_choose_stage(stages[index_in_grid].id)
				break

func _auto_hint() -> String:
	var lines: PackedStringArray=[]
	for i in range(fighter_ids.size()):
		var id:=str(fighter_ids[i])
		var form:=str(form_ids[i]) if i<form_ids.size() else ""
		var track:=UfeBattleMusicCatalog.track(UfeBattleMusicCatalog.for_fighter(id,form))
		lines.append("%dP：%s"%[i+1,str(track.get("name","通用配乐"))])
		lines.append(UfeBattleMusicCatalog.association(id,form))
	return "\n".join(lines)

func handle_key(key: int) -> bool:
	var focused:=get_viewport().gui_get_focus_owner()
	key={KEY_LEFT:KEY_A,KEY_RIGHT:KEY_D,KEY_UP:KEY_W,KEY_DOWN:KEY_S}.get(key,key)
	var cards:=stage_cards.filter(func(card: Control):return card.visible)
	var stage_index:=cards.find(focused)
	if stage_index>=0 and key in [KEY_A,KEY_D,KEY_W,KEY_S]:
		var next:=stage_index+int({KEY_A:-1,KEY_D:1,KEY_W:-COLUMNS,KEY_S:COLUMNS}[key])
		if key==KEY_W and next<0:category_choice.grab_focus();return true
		if key==KEY_S and next>=cards.size():
			if next-stage_index%COLUMNS>=cards.size():track_choice.grab_focus();return true
			next=cards.size()-1
		var card: Control=cards[posmod(next,cards.size())]
		card.grab_focus()
		stage_scroll.ensure_control_visible(card)
		_choose_stage(str(UfeBattleStageCatalog.entries()[stage_cards.find(card)].id),true)
		return true
	if key in [KEY_W,KEY_S]:
		var controls: Array=[category_choice]
		controls.append_array(cards)
		controls.append_array([track_choice,dynamic_button,volume_slider,back_button,begin_button])
		var index: int=controls.find(focused)
		controls[posmod(index+(-1 if key==KEY_W else 1),controls.size())].grab_focus()
		return true
	if key in [KEY_A,KEY_D] and focused==volume_slider:
		volume_slider.value+=-5 if key==KEY_A else 5
		return true
	if key in [KEY_J,KEY_KP_1] and focused is Button:
		focused.pressed.emit()
		return true
	return false
