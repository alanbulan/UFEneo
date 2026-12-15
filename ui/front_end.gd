class_name UfeFrontEnd
extends Control
signal action_requested(action: String)
signal sound_requested(id: String, owner: int)
const SELECT_BUTTONS := {
	JOY_BUTTON_DPAD_LEFT:[KEY_A, KEY_LEFT], JOY_BUTTON_DPAD_RIGHT:[KEY_D, KEY_RIGHT],
	JOY_BUTTON_DPAD_UP:[KEY_W, KEY_UP], JOY_BUTTON_DPAD_DOWN:[KEY_S, KEY_DOWN],
	JOY_BUTTON_LEFT_SHOULDER:[KEY_Q, KEY_KP_7], JOY_BUTTON_RIGHT_SHOULDER:[KEY_E, KEY_KP_9],
	JOY_BUTTON_A:[KEY_J, KEY_KP_1],
}
const MENU_BUTTONS := {JOY_BUTTON_DPAD_LEFT:KEY_A, JOY_BUTTON_DPAD_RIGHT:KEY_D, JOY_BUTTON_DPAD_UP:KEY_W, JOY_BUTTON_DPAD_DOWN:KEY_S, JOY_BUTTON_A:KEY_J}
const ModeCard := preload("res://ui/kit/mode_card.gd")
const CATEGORIES := ["playable","all","ultra","kaiju","alien"]
var page: String=""
var body: MarginContainer
var content: VBoxContainer
var backdrop := PixelStarfield.new()
var model:=UfeRosterModel.new()
var grid: RosterGrid
var selections: Array=["ultraman","zetton"]
var confirmed: Array=[false,false]
var active_player: int=0
var previews: Array=[]
var names: Array=[]
var selection_hint: Label
var selection_status: Label
var selection_tabs: PixelTabBar
var player_states: Array[Label] = []
var confirm_buttons: Array[PixelButton] = []
var player_two_material:=ShaderMaterial.new()
var title_index := 0
var initial_focus: Control
var category: String="all"
var era: String="all"
var series: String="all"
var mode: String="cpu"
var vs_age: float=0
var toast: Toast
const PAGE_FADE_DURATION: float=0.18
const PAGE_FADE_STAGGER: float=0.02
const PAGE_FADE_MAX_DELAY: float=0.04
var transition_age: float=0.5
var transition_layers: Array[Dictionary]=[]
var settings_values: Dictionary
var long_names: bool=false
var archive_index: int=0
var archive_view: UfeArchivePanel
var focus_buttons: Array=[]
var form_choices: Array=[]
var selected_forms: Array=["ultraman__type_c","default"]
var stage_selector: UfeStageMusicSelect
var stage_options: Dictionary={}
var control_bindings: UfeControlBindings
func _ready() -> void:
	theme=PixelPanel.NEO_THEME
	player_two_material.shader=preload("res://ui/theme/player_two.gdshader")
	texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(backdrop)
	body=MarginContainer.new();body.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left","right","top","bottom"]:body.add_theme_constant_override("margin_"+side,10)
	add_child(body)
	content=VBoxContainer.new();body.add_child(content)
	var toast_center:=CenterContainer.new();toast_center.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE);toast_center.mouse_filter=Control.MOUSE_FILTER_IGNORE;add_child(toast_center)
	toast_center.offset_top=-56;toast_center.offset_bottom=-20
	toast=Toast.new();toast_center.add_child(toast)
	settings_values=UfePlayerSettings.values()
func label(parent: Node, value: String, font_size: int=12) -> Label:
	var result:=Label.new();result.text=value;result.add_theme_font_size_override("font_size",font_size);parent.add_child(result);return result
func button(parent: Node, value: String, action: Callable) -> PixelButton:
	var result:=PixelButton.new(value);parent.add_child(result);result.pressed.connect(action);return result
func stretch(parent: Node) -> Control:
	var result:=Control.new();result.size_flags_vertical=Control.SIZE_EXPAND_FILL;result.size_flags_horizontal=Control.SIZE_EXPAND_FILL;parent.add_child(result);return result
func open(next: String) -> void:
	_finish_page_transition()
	var previous := page
	if previous == "title":
		title_index = maxi(0,focus_buttons.find(get_viewport().gui_get_focus_owner()))
	if is_instance_valid(control_bindings):control_bindings.cancel_capture()
	control_bindings=null
	initial_focus=null
	toast.hide()
	backdrop.modulate=Color.WHITE if next=="title" else Color("a4b2cd") if next in ["archive","vs"] else Color("627292")
	page=next;visible=true
	for child in content.get_children():content.remove_child(child);child.queue_free()
	grid=null;previews=[];names=[];form_choices=[];archive_view=null;stage_selector=null
	focus_buttons=[];confirm_buttons.clear();player_states.clear();selection_tabs=null
	match page:
		"title":_title()
		"select":_select()
		"stage":_stage()
		"vs":_vs()
		"archive":_archive()
		"settings":_settings(previous == "controls")
		"controls":_controls()
		"commands":
			var commands:=UfeCommandPages.new();content.add_child(commands);commands.set_fighter(UfeBattleFormCatalog.prepare(selections[0],mode=="training").definition)
			commands.back_requested.connect(func():action_requested.emit("back"))
	for node in content.find_children("*","Button",true,false):
		if node is PixelButton:focus_buttons.append(node)
	if page not in ["select","vs"]:_focus_first.call_deferred()
	_begin_page_transition()

func _begin_page_transition() -> void:
	transition_age=0.0
	# 仅淡入新页内容；星空和Toast不参与，避免整屏增亮。
	for child in content.get_children():
		var layer:=child as CanvasItem
		if layer==null or not layer.visible:continue
		transition_layers.append({"node":layer,"alpha":layer.modulate.a})
		layer.modulate.a=0.0

func _finish_page_transition() -> void:
	for state in transition_layers:
		var layer: CanvasItem=state.node
		if is_instance_valid(layer):layer.modulate.a=float(state.alpha)
	transition_layers.clear()

func is_transitioning() -> bool:
	return not transition_layers.is_empty()

func _notification(what: int) -> void:
	if what==NOTIFICATION_VISIBILITY_CHANGED and not is_visible_in_tree():
		_finish_page_transition()

func _focus_first() -> void:
	if not is_visible_in_tree() or page in ["select","vs"]:return
	if is_instance_valid(initial_focus):initial_focus.grab_focus();return
	if page=="title":focus_buttons[title_index].grab_focus();return
	if page=="stage" and is_instance_valid(stage_selector):stage_selector.focus_current();return
	if page=="commands":
		var commands:=content.get_child(0) as UfeCommandPages
		commands.tabs.tabs[commands.page].grab_focus()
		return
	if not focus_buttons.is_empty() and is_instance_valid(focus_buttons[0]) and focus_buttons[0].is_inside_tree():focus_buttons[0].grab_focus()
func _title() -> void:
	var stage:=Control.new()
	stage.size_flags_vertical=Control.SIZE_EXPAND_FILL
	stage.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	content.add_child(stage)
	var cover:=preload("res://ui/kit/title_cover.gd").new()
	stage.add_child(cover)
	cover.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var menu:=HBoxContainer.new()
	content.add_child(menu)
	for item in [["对战电脑","cpu"],["本地双人","local"],["训练","training"],["档案","archive"]]:
		var card:=ModeCard.new(item[0],item[1]);menu.add_child(card)
		card.pressed.connect(func():
			if card.mode=="archive":open("archive")
			else:mode=card.mode;open("select"))
	var utilities:=VBoxContainer.new();utilities.custom_minimum_size.x=88;menu.add_child(utilities)
	var settings:=button(utilities,"设置",func():open("settings"))
	var leave:=button(utilities,"退出",func():action_requested.emit("quit"))
	for option in [settings,leave]:
		option.size_flags_vertical=Control.SIZE_EXPAND_FILL
		option.caption.offset_left+=16
		var symbol:=PixelArt.new("square" if option==settings else "d6")
		symbol.size=Vector2(16,16)
		option.add_child(symbol);symbol.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT,Control.PRESET_MODE_KEEP_SIZE)
		symbol.position.x=15
func _header(title: String, back_text: String="返回") -> HBoxContainer:
	var row:=HBoxContainer.new();content.add_child(row)
	row.add_child(PixelArt.new("logo",Vector2(67,28)))
	var heading_label:=label(row,title,16);heading_label.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	heading_label.add_theme_color_override("font_color",Color("ffd477"))
	button(row,back_text,_back)
	return row
func _select() -> void:
	confirmed=[false,false];active_player=0
	category="playable";era="all";series="all"
	var header:=_header({"cpu":"对战电脑","local":"本地双人","training":"训练模式"}[mode])
	selection_tabs=PixelTabBar.new();header.add_child(selection_tabs);header.move_child(selection_tabs,-2)
	selection_tabs.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	selection_tabs.size_flags_stretch_ratio=3.5
	selection_tabs.set_tabs(["可选","全部","奥特曼","怪兽","宇宙人"])
	selection_tabs.tab_changed.connect(_select_category)
	var preview_row:=HBoxContainer.new();content.add_child(preview_row)
	_player_card(preview_row,0)
	preview_row.add_child(PixelArt.new("vs",Vector2(50,28)))
	_player_card(preview_row,1)
	var filters:=HBoxContainer.new();content.add_child(filters)
	selection_status=label(filters,"");selection_status.custom_minimum_size.x=112
	label(filters,"年代")
	var eras:=PixelChoice.new();eras.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	for value in ["全部年代","昭和","平成","新生代","令和"]:eras.add_item(value)
	filters.add_child(eras);eras.item_selected.connect(func(index):era=["all","showa","heisei","newgen","reiwa"][index];_filter())
	label(filters,"作品")
	var works:=PixelChoice.new();works.size_flags_horizontal=Control.SIZE_EXPAND_FILL;works.custom_minimum_size.x=150;works.add_item("全部作品")
	for work in model.catalog.series:works.add_item(work.name);works.set_item_tooltip(works.item_count-1,work.name)
	filters.add_child(works);works.item_selected.connect(func(index):series="all" if index==0 else str(model.catalog.series[index-1].id);_filter())
	var swap:=button(filters,"切换玩家",_switch_player)
	swap.theme_type_variation="PixelSwitch"
	swap.add_direction(4);swap.add_direction(6)
	grid=RosterGrid.new();content.add_child(grid);grid.selected_ids=selections
	grid.picked.connect(func(index):choose(active_player,index))
	selection_hint=label(content,"暂无匹配角色",16)
	selection_hint.size_flags_vertical=Control.SIZE_EXPAND_FILL
	selection_hint.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	selection_hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	grid.view_changed.connect(_selection_status)
	_filter()

func _player_card(parent: Control, player: int) -> void:
	var panel:=PixelPanel.new();panel.size_flags_horizontal=Control.SIZE_EXPAND_FILL;parent.add_child(panel)
	var slot:=HBoxContainer.new();panel.add_child(slot)
	var frame:=Control.new();frame.custom_minimum_size=Vector2(104,96);slot.add_child(frame)
	var background:=PixelArt.stage_banner(frame,"volcanic-rift" if player==0 else "neptune-stormdock")
	background.modulate=Color("bd8e8e") if player==0 else Color("91baff")
	var art:=SlidePortrait.new();frame.add_child(art);previews.append(art)
	art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT);art.face_player(player)
	var state:=label(frame,"");player_states.append(state)
	state.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	state.vertical_alignment=VERTICAL_ALIGNMENT_BOTTOM
	state.horizontal_alignment=HORIZONTAL_ALIGNMENT_LEFT if player==0 else HORIZONTAL_ALIGNMENT_RIGHT
	state.add_theme_constant_override("outline_size",3)
	state.add_theme_color_override("font_outline_color",Color("050d23"))
	var col:=VBoxContainer.new();col.size_flags_horizontal=Control.SIZE_EXPAND_FILL;slot.add_child(col)
	if player==1:slot.move_child(frame,1)
	var name_view:=FighterName.new(12,true);name_view.size_flags_vertical=Control.SIZE_EXPAND_FILL
	col.add_child(name_view);names.append(name_view);name_view.align_right(player==1)
	name_view.line.alignment=BoxContainer.ALIGNMENT_CENTER
	var forms:=PixelChoice.new();col.add_child(forms);form_choices.append(forms)
	forms.item_selected.connect(func(index):
		active_player=player
		var form_id:=str(forms.get_item_metadata(index))
		if selected_forms[player]!=form_id:
			selected_forms[player]=form_id
			confirmed[player]=false
		_preview())
	var accept:=button(col,"确认 %dP" % (player+1),confirm.bind(player))
	accept.theme_type_variation="PixelConfirm"
	accept.add_direction(6 if player==0 else 4)
	if player==1:
		accept.material=player_two_material
		forms.material=player_two_material
		forms.align_popup_right=true
	confirm_buttons.append(accept)

func _select_category(index: int) -> void:
	category=CATEGORIES[index]
	selection_tabs.tabs[index].button_pressed=true
	_filter()

func _filter() -> void:
	model.filter(category,era,series,mode)
	grid.visible=not model.filtered.is_empty()
	selection_hint.visible=model.filtered.is_empty()
	grid.bind(model,category=="playable",mode)
	_preview()

func _switch_player() -> void:
	active_player = 1 - active_player
	grid.reveal(model.index_of(selections[active_player]))
	_preview()

func choose(player: int,index: int) -> void:
	if index<0 or index>=model.filtered.size():return
	active_player=player
	if selections[player]==model.filtered[index].id:
		grid.reveal(index);_selection_status();return
	selections[player]=model.filtered[index].id;confirmed[player]=false
	var options: Array=UfeFighterDisplay.select_forms(str(selections[player]))
	selected_forms[player]=options[0].id if not options.is_empty() else "default"
	for form in options:
		if form.implemented:selected_forms[player]=form.id;break
	grid.selected_ids=selections;grid.reveal(index);_preview()
func confirm(player: int) -> void:
	if model.index_of(selections[player])<0:toast.show_message("请先在当前列表选择角色");return
	var issue:=model.selection_issue(selections[player],mode,selected_forms[player])
	if not issue.is_empty():toast.show_message(issue);return
	confirmed[player]=true
	if not confirmed[1-player]:
		active_player=1-player
	_preview()
	if confirmed[0] and confirmed[1]:open("stage")
func _preview() -> void:
	for player in range(previews.size()):
		var id:=str(selections[player])
		var options: Array=UfeFighterDisplay.select_forms(id)
		if not options.any(func(form):return form.id==selected_forms[player] and bool(form.implemented)):
			for form in options:
				if bool(form.implemented):
					selected_forms[player]=str(form.id)
					confirmed[player]=false
					break
		previews[player].show_fighter(id,selected_forms[player])
		names[player].set_fighter(id,""," · 终极战斗形态 · 超长角色名称布局审查" if long_names else "",str(selected_forms[player]))
		var choice: PixelChoice=form_choices[player]
		if str(choice.get_meta("fighter_id",""))!=id:
			choice.clear()
			for form in options:
				choice.add_item(str(form.name)+("" if form.implemented else "（未实装）"))
				var index:=choice.item_count-1
				choice.set_item_metadata(index,str(form.id))
				choice.set_item_identity(index,UfeFighterDisplay.resolved_id(id,str(form.id)))
				choice.set_item_disabled(index,not bool(form.implemented))
			choice.set_meta("fighter_id",id)
		for index in range(choice.item_count):
			if choice.get_item_metadata(index)==selected_forms[player]:choice.select(index);break
	_selection_status()

func _selection_status() -> void:
	if page!="select" or not is_instance_valid(grid):return
	selection_status.theme_type_variation="PlayerOneLabel" if active_player==0 else "PlayerTwoLabel"
	selection_status.text="%d 名角色　当前 %dP" % [model.filtered.size(),active_player+1]
	for player in range(2):
		var index:=model.index_of(selections[player])
		var state:="已确认" if confirmed[player] else "选择中" if player==active_player else "待确认"
		if not confirmed[player]:
			if index<0:state="筛选外"
			elif not model.selection_issue(selections[player],mode).is_empty():state="未开放"
			elif not grid.in_view(index):state="视区外"
		player_states[player].theme_type_variation="PlayerOneLabel" if player==0 else "PlayerTwoLabel"
		player_states[player].text=" %dP  %s "%[player+1,state]
		confirm_buttons[player].text="%dP 已确认"%(player+1) if confirmed[player] else "确认 %dP"%(player+1)
		confirm_buttons[player].disabled=index<0 or confirmed[player] or not model.selection_issue(selections[player],mode).is_empty()

func _stage() -> void:
	_header("选择场景与配乐")
	stage_selector=UfeStageMusicSelect.new()
	stage_selector.fighter_ids=selections.duplicate()
	stage_selector.form_ids=selected_forms.duplicate()
	stage_selector.size_flags_vertical=Control.SIZE_EXPAND_FILL
	content.add_child(stage_selector)
	stage_selector.confirmed.connect(func(options: Dictionary):stage_options=options;vs_age=0;open("vs"))
	stage_selector.back_requested.connect(_back)
	stage_selector.preview_requested.connect(func(id: String):action_requested.emit("music_preview:"+id))

func _vs() -> void:
	var stage:=UfeBattleStageCatalog.get_stage(str(stage_options.get("battle_stage",UfeBattleStageCatalog.default_id())))
	_header("即将开战  /  "+str(stage.name))
	var versus:=PixelVS.new(selections,selected_forms)
	versus.sound_requested.connect(func(id,owner_index):sound_requested.emit(str(id),int(owner_index)))
	content.add_child(versus)
	var row:=HBoxContainer.new();content.add_child(row)
	for player in range(2):
		var panel:=PixelPanel.new();panel.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(panel)
		var slot:=HBoxContainer.new();slot.alignment=BoxContainer.ALIGNMENT_CENTER;panel.add_child(slot)
		var side:=label(slot,"%dP" % (player+1));side.theme_type_variation="PlayerOneLabel" if player==0 else "PlayerTwoLabel"
		var portrait:=PortraitFrame.new();portrait.picture.flip_h=player==1;slot.add_child(portrait);portrait.set_fighter(str(selections[player]),str(selected_forms[player]))
		var name_view:=FighterName.new(12,true);slot.add_child(name_view);name_view.set_fighter(str(selections[player]),"","",str(selected_forms[player]))
		name_view.size_flags_vertical=Control.SIZE_SHRINK_CENTER
		if player==1:slot.move_child(name_view,0);slot.move_child(side,2);name_view.align_right(true)

func _archive() -> void:
	# 图鉴不套整页底色：用户要求人物背后透明，直接露出星空背景；
	# 边界由左侧列表底板和图鉴自带顶栏界定，底部不再有掉出画面的边框。
	archive_view=UfeArchivePanel.new()
	archive_view.selected_id="zetton" if archive_index==1 else "ultraman"
	archive_view.back_requested.connect(func():action_requested.emit("back"))
	archive_view.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	archive_view.size_flags_vertical=Control.SIZE_EXPAND_FILL
	content.add_child(archive_view)

func _settings(from_controls: bool) -> void:
	settings_values=UfePlayerSettings.values()
	_header("游戏设置")
	var center:=CenterContainer.new();center.size_flags_vertical=Control.SIZE_EXPAND_FILL;content.add_child(center)
	var panel:=PixelPanel.new();panel.custom_minimum_size.x=566;center.add_child(panel)
	var body_row:=HBoxContainer.new();body_row.add_theme_constant_override("separation",14);panel.add_child(body_row)
	var preview:=VBoxContainer.new();preview.custom_minimum_size.x=170;body_row.add_child(preview)
	var arena:=Control.new();arena.size_flags_vertical=Control.SIZE_EXPAND_FILL;preview.add_child(arena)
	var banner:=PixelArt.stage_banner(arena,str(settings_values.get("battle_stage",UfeBattleStageCatalog.default_id())),Color("a8b4d1"))
	var opponent:=PixelArt.new();arena.add_child(opponent)
	opponent.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var summary:=label(preview,"");summary.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	summary.modulate=Color("ffda88")
	var col:=VBoxContainer.new();col.add_theme_constant_override("separation",8);body_row.add_child(col)
	col.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	label(col,"声音").theme_type_variation="FighterTitle"
	for key in UfePlayerSettings.VOLUMES:
		var row:=HBoxContainer.new();col.add_child(row)
		var channel:=label(row,{"sfx":"音效","voice":"语音","music":"音乐"}[key]);channel.custom_minimum_size.x=64
		var slider:=PixelSlider.new();slider.value=float(settings_values[key])*100;slider.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(slider)
		if initial_focus==null:initial_focus=slider
		var number:=label(row,"%d%%"%slider.value);number.custom_minimum_size.x=44;number.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
		slider.focus_entered.connect(func():channel.modulate=Color("ffd477");number.modulate=Color("ffd477"))
		slider.focus_exited.connect(func():channel.modulate=Color.WHITE;number.modulate=Color.WHITE)
		slider.value_changed.connect(func(value):
			settings_values[key]=value/100.0;number.text="%d%%"%value
			UfePlayerSettings.preview_volume(key,settings_values[key]))
		slider.committed.connect(func():_save_setting(key,settings_values[key]))
	label(col,"显示与对战").theme_type_variation="FighterTitle"
	var display_row:=HBoxContainer.new();col.add_child(display_row);label(display_row,"显示模式").custom_minimum_size.x=64
	var display:=PixelChoice.new();display.size_flags_horizontal=Control.SIZE_EXPAND_FILL;display_row.add_child(display)
	display.add_item("窗口");display.add_item("全屏");display.select(int(settings_values.fullscreen))
	display.item_selected.connect(func(index):_save_setting("fullscreen",index==1);display.select(int(settings_values.fullscreen)))
	var ai_row:=HBoxContainer.new();col.add_child(ai_row);label(ai_row,"电脑难度").custom_minimum_size.x=64
	var difficulty:=PixelChoice.new();difficulty.size_flags_horizontal=Control.SIZE_EXPAND_FILL;ai_row.add_child(difficulty)
	for value in ["简单","普通","困难"]:difficulty.add_item(value)
	difficulty.select(UfePlayerSettings.DIFFICULTIES.find(settings_values.ai_difficulty))
	difficulty.item_selected.connect(func(index):
		_save_setting("ai_difficulty",UfePlayerSettings.DIFFICULTIES[index])
		difficulty.select(UfePlayerSettings.DIFFICULTIES.find(settings_values.ai_difficulty)))
	var bindings:=button(col,"键位设置 · 键盘 / 手柄",func():open("controls"))
	if from_controls:initial_focus=bindings
	var refresh:=func(_index: int):
		opponent.set_feature(["red_king","zetton","ex_gomora"][difficulty.selected],1)
		banner.modulate=[Color("c3d9f0"),Color("a8b4d1"),Color("ff927e")][difficulty.selected]
		summary.text="%s  /  电脑 · %s"%[display.get_item_text(display.selected),difficulty.get_item_text(difficulty.selected)]
	display.item_selected.connect(refresh)
	difficulty.item_selected.connect(refresh)
	refresh.call(difficulty.selected)

func _save_setting(key: String, value: Variant) -> void:
	if UfePlayerSettings.apply({key:value})==OK:settings_values[key]=value
	else:toast.show_message("设置保存失败，请检查存储空间与写入权限")

func _controls() -> void:
	_header("键位设置","返回设置")
	control_bindings=UfeControlBindings.new()
	control_bindings.size_flags_vertical=Control.SIZE_EXPAND_FILL
	content.add_child(control_bindings)
	initial_focus=control_bindings.player_choice

func capture_binding_input(event: InputEvent) -> bool:
	return is_visible_in_tree() and page=="controls" and is_instance_valid(control_bindings) and control_bindings.capture_event(event)

func handle_input(event: InputEvent) -> bool:
	if not event.is_pressed() or event.is_echo(): return false
	if event is InputEventKey:
		if event.keycode == KEY_ESCAPE or (page == "commands" and event.keycode == KEY_F2):
			_back()
			return true
		return handle_key(event.keycode)
	if not event is InputEventJoypadButton: return false
	if event.button_index == JOY_BUTTON_B:
		_back()
		return true
	if page == "select":
		var player := UfeInputRouter.slots.devices.find(event.device)
		if player < 0: return false
		if event.button_index==JOY_BUTTON_Y:return handle_key(KEY_TAB,true)
		if UfeInputRouter.slots.devices.has(-1):
			if event.button_index == JOY_BUTTON_X:
				_switch_player()
				return true
			player = active_player
		if SELECT_BUTTONS.has(event.button_index): return handle_key(SELECT_BUTTONS[event.button_index][player])
	elif MENU_BUTTONS.has(event.button_index):
		return handle_key(MENU_BUTTONS[event.button_index], true)
	return false

func _back() -> void:
	if page == "controls": open("settings")
	elif page != "title": action_requested.emit("back")

func handle_key(key: int, from_pad: bool = false) -> bool:
	var focused := get_viewport().gui_get_focus_owner()
	if not from_pad and (focused is LineEdit or focused is TextEdit): return false
	if page == "commands" and (content.get_child(0) as UfeCommandPages).handle_key(key): return true
	if page=="stage" and is_instance_valid(stage_selector) and stage_selector.handle_key(key):return true
	if page!="select":
		if page == "title" and key in [KEY_A, KEY_D, KEY_W, KEY_S, KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN]:
			var step := -1 if key in [KEY_A, KEY_W, KEY_LEFT, KEY_UP] else 1
			focus_buttons[posmod(focus_buttons.find(focused) + step, focus_buttons.size())].grab_focus()
			return true
		if focused is HSlider and key in [KEY_A, KEY_D, KEY_LEFT, KEY_RIGHT]:
			focused.value += -5 if key in [KEY_A,KEY_LEFT] else 5
			return true
		if key in [KEY_W, KEY_S, KEY_A, KEY_D] and focused != null:
			var sides := {KEY_W:SIDE_TOP, KEY_S:SIDE_BOTTOM, KEY_A:SIDE_LEFT, KEY_D:SIDE_RIGHT}
			var neighbor := focused.find_valid_focus_neighbor(sides[key])
			if neighbor != null: neighbor.grab_focus()
			return true
		if key in [KEY_J,KEY_KP_1]:
			if focused is Button and focused.is_visible_in_tree() and not focused.disabled:focused.pressed.emit()
			return true
		return false
	if key==KEY_X:
		_switch_player()
		return true
	if key==KEY_TAB:
		_select_category(posmod(CATEGORIES.find(category)+1,CATEGORIES.size()))
		return true
	if key in [KEY_Q,KEY_E,KEY_KP_7,KEY_KP_9]:
		var p:=0 if key in [KEY_Q,KEY_E] else 1
		var choice: PixelChoice=form_choices[p]
		if choice.item_count<=1:return true
		var step: int=-1 if key in [KEY_Q,KEY_KP_7] else 1
		var next:=choice.selected
		for attempt in range(choice.item_count):
			next=posmod(next+step,choice.item_count)
			if not choice.is_item_disabled(next):break
		if next!=choice.selected and not choice.is_item_disabled(next):choice.select(next);choice.item_selected.emit(next)
		return true
	var player:=1 if key in [KEY_LEFT,KEY_RIGHT,KEY_UP,KEY_DOWN,KEY_KP_1] else 0
	var index:=model.index_of(selections[player])
	var movement:=0
	match key:
		KEY_A,KEY_LEFT:movement=-1
		KEY_D,KEY_RIGHT:movement=1
		KEY_W,KEY_UP:movement=-RosterGrid.COLS
		KEY_S,KEY_DOWN:movement=RosterGrid.COLS
		KEY_J,KEY_KP_1:confirm(player);return true
		KEY_ENTER:confirm(0 if not confirmed[0] else 1);return true
		_:return false
	if model.filtered.is_empty():return true
	choose(player,0 if index<0 else clampi(index+movement,0,model.filtered.size()-1));return true
func _process(delta: float) -> void:
	if not visible:
		_finish_page_transition()
		return
	if is_transitioning():
		transition_age+=delta
		for index in range(transition_layers.size()):
			var state: Dictionary=transition_layers[index]
			var layer: CanvasItem=state.node
			if not is_instance_valid(layer):continue
			var delay:=minf(float(index)*PAGE_FADE_STAGGER,PAGE_FADE_MAX_DELAY)
			var progress:=clampf((transition_age-delay)/PAGE_FADE_DURATION,0.0,1.0)
			layer.modulate.a=float(state.alpha)*(1.0-pow(1.0-progress,3.0))
		if transition_age>=PAGE_FADE_DURATION+PAGE_FADE_MAX_DELAY:
			_finish_page_transition()
	if page=="vs":
		vs_age+=delta
		if vs_age>=1.2:action_requested.emit("begin_match");hide();page="battle"
