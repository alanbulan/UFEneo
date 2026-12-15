class_name UfeBattleHUD
extends Control
signal action_requested(action: String)
const DENIALS := {"energy":"能量不足", "stamina":"体力不足", "capture_receiver":"对手无法被捕获"}
const LEVELS := {"easy":"简单", "normal":"普通", "hard":"困难"}
const PAD_DIRECTIONS := {JOY_BUTTON_DPAD_UP:SIDE_TOP, JOY_BUTTON_DPAD_DOWN:SIDE_BOTTOM, JOY_BUTTON_DPAD_LEFT:SIDE_LEFT, JOY_BUTTON_DPAD_RIGHT:SIDE_RIGHT}
var menu: PixelPanel
var commands: UfeCommandPages
var settings: PixelPanel
var input_history: Array=[[],[]]
var review_long_text: bool=false
var debug_visible: bool=false
var debug_label: Label
var names: Array[FighterName]=[]
var result_name: FighterName
var result_panel: PixelPanel
var portraits: Array[PortraitFrame]=[]
var primary_display_id: String=""
var primary_display_form: String=""
var transform_hints: Array[Label]=[]
var status_badges: Array[Label]=[]
var health: Array[PixelGauge]=[]
var stamina: Array[PixelGauge]=[]
var energy: Array=[[],[]]
var combos: Array[PixelCombo]=[]
var combo_age: Array[int]=[0,0]
var previous_combo: Array[int]=[0,0]
var timer: Label
var timer_frame: NinePatchRect
var word: TextureRect
var top_bar: HBoxContainer
var bottom_bar: HBoxContainer
var framing_top_overlays: Array[Control] = []
var arena_space: Control
var word_center: CenterContainer
var word_key: String=""
var word_age: int=0
var toast: Toast
var mode_label: Label
var hint_label: Label
var health_labels: Array[Label] = []
var _buttons: Dictionary[String, PixelButton] = {}
var _commands_parent: Control
var _commands_focus: Control
var _mode: String = ""
var _hint: String = ""
var _replay_percent: int = -1
var _menu_gamepad: bool = false
var _recording: bool = false
var _denial_text: Array[String] = ["", ""]
var _denial_end: Array[int] = [0, 0]
var dimmer := ColorRect.new()
var pause_stage: PixelArt
var pause_faces: Array[PixelArt] = []
var pause_stage_name: Label

func text(parent: Node, value: String, font_size: int=12) -> Label:
	var label:=Label.new()
	label.text=value
	label.add_theme_font_size_override("font_size",font_size)
	label.mouse_filter=Control.MOUSE_FILTER_IGNORE
	parent.add_child(label)
	return label

func ignore(node: Control) -> void: node.mouse_filter=Control.MOUSE_FILTER_IGNORE

func margin(parent: Node, value: int=8) -> MarginContainer:
	var node:=MarginContainer.new()
	for side in ["left","right","top","bottom"]: node.add_theme_constant_override("margin_"+side,value)
	ignore(node)
	parent.add_child(node)
	return node

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme=PixelPanel.NEO_THEME
	texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	ignore(self)
	var outer:=margin(self)
	outer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var column:=VBoxContainer.new()
	ignore(column)
	outer.add_child(column)
	var top:=HBoxContainer.new()
	top_bar=top
	top.add_theme_constant_override("separation",8)
	ignore(top)
	column.add_child(top)
	_player_top(top,0)
	var clock:=CenterContainer.new()
	clock.custom_minimum_size=Vector2(64,48)
	ignore(clock)
	top.add_child(clock)
	timer_frame=NinePatchRect.new()
	timer_frame.texture=theme.get_icon("timer","NeoKit")
	timer_frame.custom_minimum_size=Vector2(64,40)
	for side in [SIDE_LEFT,SIDE_TOP,SIDE_RIGHT,SIDE_BOTTOM]: timer_frame.set_patch_margin(side,6)
	ignore(timer_frame)
	clock.add_child(timer_frame)
	var number_center:=CenterContainer.new()
	ignore(number_center)
	clock.add_child(number_center)
	number_center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	timer=text(number_center,"180",24)
	_player_top(top,1)
	_shade_bar(top,true)
	arena_space=Control.new()
	arena_space.size_flags_vertical=Control.SIZE_EXPAND_FILL
	ignore(arena_space)
	column.add_child(arena_space)
	for i in range(2):
		var anchor:=CenterContainer.new()
		anchor.anchor_left=0.18 if i==0 else 0.82
		anchor.anchor_right=anchor.anchor_left
		anchor.anchor_top=0.27
		anchor.anchor_bottom=0.27
		ignore(anchor)
		arena_space.add_child(anchor)
		var combo:=PixelCombo.new()
		anchor.add_child(combo)
		combos.append(combo)
	word_center=CenterContainer.new()
	word_center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ignore(word_center)
	arena_space.add_child(word_center)
	var ceremony:=HBoxContainer.new()
	ceremony.add_theme_constant_override("separation",8)
	ignore(ceremony)
	word_center.add_child(ceremony)
	word=TextureRect.new()
	word.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	ignore(word)
	ceremony.add_child(word)
	word.hide()
	result_panel=PixelPanel.new("dialog")
	ceremony.add_child(result_panel)
	result_name=FighterName.new(14,true)
	result_panel.add_child(result_name)
	result_panel.hide()
	var bottom:=HBoxContainer.new()
	bottom_bar=bottom
	ignore(bottom)
	column.add_child(bottom)
	_player_bottom(bottom,0)
	var context := VBoxContainer.new()
	context.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	context.alignment = BoxContainer.ALIGNMENT_CENTER
	context.add_theme_constant_override("separation", 1)
	ignore(context)
	bottom.add_child(context)
	mode_label = text(context, "")
	hint_label = text(context, "")
	for label in [mode_label, hint_label]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.add_theme_constant_override("outline_size", 2)
		label.add_theme_color_override("font_outline_color", Color("101827"))
	mode_label.add_theme_color_override("font_color", Color("ffd166"))
	_player_bottom(bottom,1)
	_shade_bar(bottom,false)
	var debug_margin:=margin(self)
	debug_margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	debug_margin.add_theme_constant_override("margin_top",60)
	var debug_column:=VBoxContainer.new()
	ignore(debug_column)
	debug_margin.add_child(debug_column)
	debug_label=text(debug_column,"",12)
	debug_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	debug_label.hide()
	_build_overlays()
	set_mode(false, false, "normal", "站立", false, false)

func _shade_bar(bar: Control, at_top: bool) -> void:
	var shade:=ColorRect.new()
	shade.color=Color("030c21a8")
	ignore(shade)
	add_child(shade)
	move_child(shade,0)
	bar.item_rect_changed.connect(func():
		var bounds:=bar.get_global_rect()
		shade.position=Vector2(0,0.0 if at_top else bounds.position.y-4)
		shade.size=Vector2(size.x,bounds.end.y+4 if at_top else size.y-bounds.position.y+4))
	bar.visibility_changed.connect(func():shade.visible=bar.visible)

func _player_top(parent: Node, player: int) -> void:
	var row:=HBoxContainer.new()
	row.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	ignore(row)
	parent.add_child(row)
	var portrait:=PortraitFrame.new()
	portrait.picture.flip_h=player==1
	var data:=VBoxContainer.new()
	data.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	ignore(data)
	if player==0:
		row.add_child(portrait)
		row.add_child(data)
	else:
		row.add_child(data)
		row.add_child(portrait)
	portraits.append(portrait)
	var label:=FighterName.new(12)
	data.add_child(label)
	label.align_right(player==1)
	names.append(label)
	var gauge:=PixelGauge.new("health",player==1)
	data.add_child(gauge)
	health.append(gauge)
	var sub_row:=HBoxContainer.new()
	sub_row.add_theme_constant_override("separation",6)
	ignore(sub_row)
	data.add_child(sub_row)
	var sub:=text(sub_row,"1P" if player==0 else "2P",12)
	sub.theme_type_variation="PlayerOneLabel" if player==0 else "PlayerTwoLabel"
	health_labels.append(sub)
	var badge:=text(sub_row,"",11)
	badge.add_theme_color_override("font_color",Color(0.55,0.92,1.0))
	badge.visible=false
	status_badges.append(badge)
	var sub_spacer:=Control.new()
	sub_spacer.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	ignore(sub_spacer)
	if player==0:
		sub_row.add_child(sub_spacer)
	else:
		badge.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
		sub.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
		sub_row.move_child(badge,0)
		sub_row.add_child(sub_spacer)
		sub_row.move_child(sub_spacer,0)

func _player_bottom(parent: Node, player: int) -> void:
	var column:=VBoxContainer.new()
	column.custom_minimum_size.x=226
	ignore(column)
	parent.add_child(column)
	var row:=HBoxContainer.new()
	ignore(row)
	column.add_child(row)
	text(row,"能量").add_theme_color_override("font_color",Color("ffe09c"))
	for i in range(3):
		var energy_gauge:=PixelGauge.new("energy",player==1)
		energy_gauge.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(energy_gauge)
		if player==1:row.move_child(energy_gauge,0)
		energy[player].append(energy_gauge)
	var lower:=HBoxContainer.new()
	ignore(lower)
	column.add_child(lower)
	text(lower,"体力").add_theme_color_override("font_color",Color("a5f8d5"))
	var gauge:=PixelGauge.new("stamina",player==1)
	gauge.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	lower.add_child(gauge)
	if player==1:lower.move_child(gauge,0)
	stamina.append(gauge)
	var transform_hint:=text(column,"形态键 %s 可变身"%UfeInputRouter.binding_label(player,"transform"),11)
	if player == 1: transform_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	transform_hint.visible=false
	transform_hints.append(transform_hint)

func _dialog(title: String, show_match: bool=false) -> PixelPanel:
	var center:=CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ignore(center)
	add_child(center)
	var panel:=PixelPanel.new("dialog")
	panel.custom_minimum_size.x=256
	center.add_child(panel)
	var column:=VBoxContainer.new()
	panel.add_child(column)
	var heading:=_pause_header(column,title) if show_match else text(column,title,16)
	heading.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	heading.add_theme_color_override("font_color",Color("ffd477"))
	panel.hide()
	return panel

func _pause_header(column: VBoxContainer, title: String) -> Label:
	var banner:=Control.new()
	banner.custom_minimum_size.y=60
	column.add_child(banner)
	pause_stage=PixelArt.stage_banner(banner,UfeBattleStageCatalog.default_id(),Color("909bba"))
	for player in range(2):
		var face:=PixelArt.new()
		banner.add_child(face)
		face.size=Vector2(62,60)
		face.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT if player==0 else Control.PRESET_TOP_RIGHT,Control.PRESET_MODE_KEEP_SIZE)
		pause_faces.append(face)
	pause_stage_name=text(banner,"")
	pause_stage_name.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	pause_stage_name.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
	pause_stage_name.vertical_alignment=VERTICAL_ALIGNMENT_BOTTOM
	pause_stage_name.offset_bottom=-5
	var heading_row:=HBoxContainer.new();banner.add_child(heading_row)
	heading_row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	heading_row.alignment=BoxContainer.ALIGNMENT_CENTER
	heading_row.offset_bottom=-15
	heading_row.add_child(PixelArt.new("pause_icon",Vector2(16,16)))
	var heading:=text(heading_row,title,16)
	for caption in [heading,pause_stage_name]:
		caption.add_theme_constant_override("outline_size",3)
		caption.add_theme_color_override("font_outline_color",Color("050d23"))
	return heading

func set_stage(stage_id: String) -> void:
	var stage:=UfeBattleStageCatalog.get_stage(stage_id)
	pause_stage.texture=load(stage.thumbnail)
	pause_stage_name.text=stage.name

func _button(panel: PixelPanel, value: String, action: String) -> PixelButton:
	var button:=PixelButton.new(value)
	button.pressed.connect(func(): action_requested.emit(action))
	panel.get_child(0).add_child(button)
	_buttons[action] = button
	return button

func _build_overlays() -> void:
	dimmer.color=Color("030b209c")
	dimmer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dimmer.hide()
	add_child(dimmer)
	menu=_dialog("暂停",true)
	for item in [["继续","pause"],["再战","restart"],["招式表 / 操作提示","commands"],["训练设置","settings"],["返回主菜单","home"],["判定框开关 F1","boxes"]]: _button(menu,item[0],item[1])
	settings=_dialog("训练设置")
	for item in [["训练 / 对战电脑 F3","training"],["本地双人","local"],["对手行为 F5","dummy"],["训练角色 F6","select"],["播放回放 F4","replay"],["返回暂停菜单","back_pause"]]: _button(settings,item[0],item[1])
	_button(settings,"录制陪练（2P）","dummy_record")
	_button(settings,"循环播放陪练录制","dummy_playback")
	_button(settings,"陪练方向：原始左右","dummy_facing")
	var command_center:=CenterContainer.new()
	command_center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ignore(command_center)
	add_child(command_center)
	commands=UfeCommandPages.new()
	command_center.add_child(commands)
	commands.back_requested.connect(func(): action_requested.emit("commands"))
	commands.hide()
	for overlay in [menu,commands,settings]:
		overlay.visibility_changed.connect(func():dimmer.visible=has_overlay())
	var toast_anchor:=CenterContainer.new()
	toast_anchor.anchor_right=1.0
	toast_anchor.anchor_top=0.82
	toast_anchor.anchor_bottom=0.82
	ignore(toast_anchor)
	add_child(toast_anchor)
	toast=Toast.new()
	toast_anchor.add_child(toast)

func close_overlays() -> void:
	for panel in [menu,commands,settings]: panel.hide()
	_commands_parent = null
	_commands_focus = null

func has_overlay() -> bool:
	return menu.visible or settings.visible or commands.visible

func show_pause(value: bool, from_settings: bool = false) -> void:
	close_overlays()
	menu.visible=value
	if value: _buttons["settings" if from_settings else "pause"].grab_focus()

func show_settings() -> void:
	close_overlays()
	settings.show()
	_buttons["training"].grab_focus()

func handle_pad(button: JoyButton) -> bool:
	if button == JOY_BUTTON_B:
		action_requested.emit("pause")
		return true
	if button == JOY_BUTTON_A:
		if not has_overlay(): action_requested.emit("pause")
		else: handle_key(KEY_ENTER)
		return true
	if commands.visible and button in [JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER]:
		return commands.handle_key(KEY_PAGEUP if button == JOY_BUTTON_LEFT_SHOULDER else KEY_PAGEDOWN)
	if PAD_DIRECTIONS.has(button):
		_move_focus(PAD_DIRECTIONS[button])
		return true
	return false

func _move_focus(side: Side) -> void:
	var focused := get_viewport().gui_get_focus_owner()
	if focused == null: return
	var next := focused.find_valid_focus_neighbor(side)
	if next != null: next.grab_focus()

func handle_key(key: Key) -> bool:
	if not has_overlay(): return false
	if commands.visible and commands.handle_key(key): return true
	var focused := get_viewport().gui_get_focus_owner()
	if key in [KEY_ENTER, KEY_KP_ENTER, KEY_J, KEY_KP_1]:
		if focused is Button and focused.is_visible_in_tree() and not focused.disabled and is_ancestor_of(focused):
			focused.pressed.emit()
		return true
	if key in [KEY_W, KEY_S]:
		_move_focus(SIDE_TOP if key == KEY_W else SIDE_BOTTOM)
		return true
	return false

func reset_display() -> void:
	close_overlays()
	toast.hide()
	input_history = [[], []]
	debug_label.text = ""
	combo_age = [0, 0]
	previous_combo = [0, 0]
	word_age = 0
	word_key = ""
	word.hide()
	result_panel.hide()
	for player in range(2):
		health[player].reset(1.0)
		stamina[player].reset(1.0)
		for gauge in energy[player]:gauge.reset(0.0)
		status_badges[player].hide()
		combos[player].text=""
	_denial_end.fill(0)

func update_bindings(gamepads: Array[bool], menu_gamepad: bool) -> void:
	_menu_gamepad = menu_gamepad
	for player in range(2):
		var binding := UfeControlBindings.binding_text(player, "transform", gamepads[player])
		transform_hints[player].text = "形态键 %s 可变身" % binding if binding != "未绑定" else "可变身 · 形态键未绑定"
	commands.update_bindings(gamepads, menu_gamepad)

func set_mode(training: bool, local: bool, difficulty: String, dummy: String, relative: bool, recording: bool) -> void:
	_replay_percent = -1
	_recording = recording
	_buttons["pause"].text = "继续"
	_buttons["dummy_facing"].text = "陪练方向：随当前朝向" if relative else "陪练方向：原始左右"
	_buttons["training"].text = ("切回本地双人 F3" if local else "切回对战电脑 F3") if training else "切换训练 F3"
	_buttons["dummy"].text = "对手行为：" + dummy
	_mode = "本地双人" if local else "电脑 · " + str(LEVELS.get(difficulty, "普通"))
	_hint = "Enter 暂停  F2 招式"
	if training:
		_mode = "陪练录制中" if recording else "训练 · " + dummy
		_hint = "Enter 停止录制" if recording else "F5 陪练  F2 招式"

func show_replay(cursor: int, total: int, result: String = "") -> void:
	var percent := floori(100.0 * cursor / maxi(1, total))
	if _replay_percent == percent and result.is_empty(): return
	_replay_percent = percent
	_mode = "回放 · %d%%" % percent if result.is_empty() else result
	_hint = "Enter 暂停  F2 招式" if result.is_empty() else "Enter 菜单  F4 重播"
	if not result.is_empty(): _buttons["pause"].text = "查看回放结果"

func record_denials(sim: UfeMatchDirector, local: bool) -> void:
	for event in sim.events:
		if event.kind != "move_denied" or not DENIALS.has(event.reason): continue
		var player := int(event.player)
		if player == 1 and not local: continue
		_denial_end[player] = sim.tick + 60
		_denial_text[player] = DENIALS[event.reason]

func _update_status(sim: UfeMatchDirector, player: int) -> void:
	var badge := status_badges[player]
	var stats := sim.fighters[player].stats
	if sim.finished:
		badge.hide()
	elif stats.chill_ticks > 0:
		badge.text = "冰霜 减速%d%% %.1fs" % [100 - stats.chill_percent, float(stats.chill_ticks) / 60.0]
		badge.show()
	elif sim.tick < _denial_end[player]:
		badge.text = _denial_text[player]
		badge.show()
	else:
		badge.hide()

func update_match(sim: UfeMatchDirector, message: String, intro: int, training: bool, frozen: bool = false) -> void:
	var delta := 0.0 if frozen else 1.0 / 60.0
	mode_label.text = _mode
	if menu.visible or settings.visible: hint_label.text = "A 确认  B 返回" if _menu_gamepad else "Enter 确认  Esc 返回"
	elif _menu_gamepad:
		if _recording: hint_label.text = "Start 停止录制"
		elif sim.finished or frozen: hint_label.text = "Start 菜单"
		else: hint_label.text = "Start 暂停 / 招式表"
	elif sim.finished and _replay_percent < 0: hint_label.text = "R 再战  F6 重选"
	else: hint_label.text = _hint
	for i in range(2):
		var f:=sim.fighters[i]
		names[i].set_fighter(f.definition.id,""," · 长名称布局审查" if review_long_text else "",f.form_id)
		if i==0:
			primary_display_id=f.definition.id
			primary_display_form=f.form_id
		portraits[i].set_fighter(f.definition.id,f.form_id)
		if menu.visible and pause_faces[i].get_meta("fighter_id","")!=portraits[i].fighter_id:
			pause_faces[i].set_meta("fighter_id",portraits[i].fighter_id)
			pause_faces[i].set_feature(portraits[i].fighter_id,i)
			pause_faces[i].material=portraits[i].picture.material
		transform_hints[i].visible=UfeBattleTransform.can_transform(f, "") and not sim.finished
		_update_status(sim, i)
		var fraction := clampf(float(f.stats.hp) / f.definition.max_health, 0.0, 1.0)
		var percent := clampi(ceili(float(f.stats.hp * 100) / f.definition.max_health), 0, 100)
		health_labels[i].text = ("1P  %d%%" if i == 0 else "%d%%  2P") % percent
		health[i].update_value(fraction,delta,sim.tick)
		stamina[i].update_value(float(f.stats.stamina)/UfeStaminaRules.MAXIMUM,delta,sim.tick)
		for j in range(3): energy[i][j].update_value((float(f.stats.energy)-j*1000)/1000,delta,sim.tick)
		var combo: int=int(f.combat.combo)
		if combo!=previous_combo[i]: combo_age[i]=0
		if not frozen: combo_age[i]+=1
		previous_combo[i]=combo
		combos[i].text="%d 连击"%combo if combo>=2 else ""
		combos[i].pivot_offset=combos[i].size/2
		combos[i].scale=Vector2(2,2) if combo_age[i]<5 else Vector2.ONE
	# 结算占用顶部HUD区域；保持原生像素大小，给高个和举拳演出留出完整空间。
	top_bar.visible=not sim.finished
	var ceremony_parent: Node=self if sim.finished else arena_space
	if word_center.get_parent()!=ceremony_parent:
		word_center.reparent(ceremony_parent,false)
		word_center.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE if sim.finished else Control.PRESET_FULL_RECT)
		if sim.finished:
			move_child(word_center,dimmer.get_index())
			word_center.offset_top=8
			word_center.offset_bottom=8
	result_panel.visible=sim.finished and sim.winner>=0
	if result_panel.visible:result_name.set_fighter(sim.fighters[sim.winner].definition.id,""," 获胜",sim.fighters[sim.winner].form_id)
	timer.text="%02d"%ceili(sim.remaining/60.0)
	var low := (health[0].bar.value > 0 and health[0].bar.value <= 0.3) or (health[1].bar.value > 0 and health[1].bar.value <= 0.3)
	timer_frame.texture=theme.get_icon("timer_red" if low and sim.tick%30<15 else "timer","NeoKit")
	debug_label.visible=debug_visible
	if debug_visible:
		var details := "F1 判定框  F2 招式表  F3 %s  %s\n" % ["退出训练" if training else "训练", message]
		for player in range(2):
			var fighter := sim.fighters[player]
			details += "P%d %s %s 帧%d 连段%d\n输入 %s\n" % [player+1,fighter.state,fighter.move_id,fighter.move_tick,fighter.combat.combo," ".join(input_history[player])]
		debug_label.text = details
	var next: String="ready" if intro>24 else "fight" if intro>0 else "time_up" if sim.finished and sim.remaining<=0 else "draw" if sim.finished and sim.winner<0 else "victory" if sim.finished else ""
	if next!=word_key:
		word_key=next
		word_age=0
	if not frozen: word_age+=1
	word.visible=not next.is_empty() and (not sim.finished or word_age<240)
	if not next.is_empty():
		word.texture=theme.get_icon("word_"+next,"NeoKit")
		word.pivot_offset=word.size/2
		word.scale=Vector2(2,2) if not sim.finished and word_age<4 else Vector2.ONE
		word.modulate.a=minf(1,word_age/5.0)

func record_inputs(inputs: Array) -> void:
	for i in range(2):
		var frame: UfeInputFrame=inputs[i]
		var value:="%d:%d"%[UfeShotoMotionParser.to_numpad(frame.x,frame.y),frame.buttons]
		if input_history[i].is_empty() or input_history[i].back()!=value:
			input_history[i].append(value)
			if input_history[i].size()>12: input_history[i].pop_front()

func show_commands(data: UfeFighterDefinition, fighters: Array=[]) -> void:
	if commands.visible:
		commands.hide()
		if _commands_parent != null:
			_commands_parent.show()
			if is_instance_valid(_commands_focus): _commands_focus.grab_focus()
		_commands_parent = null
		_commands_focus = null
		return
	_commands_parent = menu if menu.visible else settings if settings.visible else null
	if _commands_parent != null:
		_commands_focus = get_viewport().gui_get_focus_owner()
		_commands_parent.hide()
	commands.set_match_fighters(fighters)
	if not commands.match_choices.visible:
		commands.set_fighter(data,primary_display_form if data.id==primary_display_id else "")
	commands.show()
	if commands.match_choices.visible: commands.match_buttons[0].grab_focus()
	else: commands.tabs.tabs[commands.page].grab_focus()

## 缩放预算只看常驻HUD，不随训练信息或诊断/暂停覆盖层显隐改变。
func battle_zoom_rect() -> Rect2:
	return battle_safe_rect(false)

## 与世界共用同一Viewport坐标。容器延迟排版期间同时保守采用新最小高度，
## 绘制前由镜头再次读取最终布局；不把暂停/Ready等有意叠层当作障碍。
func battle_safe_rect(include_overlays: bool = true) -> Rect2:
	var viewport_rect := get_viewport_rect()
	var safe := arena_space.get_global_rect().intersection(viewport_rect)
	var layout_ready := safe.has_area()
	var outer: MarginContainer = top_bar.get_parent().get_parent()
	var inner := outer.get_global_rect() if layout_ready else viewport_rect
	inner.position.y += outer.get_theme_constant("margin_top")
	inner.size.y -= outer.get_theme_constant("margin_top")+outer.get_theme_constant("margin_bottom")
	if not layout_ready:safe=inner
	var top := safe.position.y
	var bottom := safe.end.y
	if top_bar.visible:
		top = maxf(top,inner.position.y+top_bar.get_combined_minimum_size().y)
		if layout_ready:top=maxf(top,top_bar.get_global_rect().end.y)
	if bottom_bar.visible:
		bottom = minf(bottom,inner.end.y-bottom_bar.get_combined_minimum_size().y)
		if layout_ready:bottom=minf(bottom,bottom_bar.get_global_rect().position.y)
	if include_overlays:
		for overlay in framing_top_overlays:
			if is_instance_valid(overlay) and overlay.is_visible_in_tree():
				var rect := overlay.get_global_rect()
				top = maxf(top,rect.position.y+maxf(rect.size.y,overlay.get_combined_minimum_size().y))
	if word_center.get_parent()==self and word_center.is_visible_in_tree():
		# 结算刚reparent时size还可能残留原arena高度；TOP_WIDE的目标高度是内容最小值。
		top = maxf(top,word_center.get_global_rect().position.y+word_center.get_combined_minimum_size().y)
	# 两个原生像素缓冲覆盖整数吸附及最近邻边缘；水平保留舞台边距。
	var left := maxf(viewport_rect.position.x+16,safe.position.x+2)
	var right := minf(viewport_rect.end.x-16,safe.end.x-2)
	return Rect2(left,top+2,maxf(1,right-left),maxf(1,bottom-top-4))
