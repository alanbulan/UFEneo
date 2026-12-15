class_name UfeCommandPages
extends PixelPanel
signal back_requested
const TITLES=["站立","下蹲","跳跃","空连","状态","投技","专属","必杀","体力"]
var entries: Array=[]
var rows:=PixelList.new()
var page: int=0
var fighter_data: UfeFighterDefinition
var title: Label
var fighter_choice: FighterName
var fighter_ids: Array=[]
var form_note: RichTextLabel
var clips: Dictionary={}
var tabs: PixelTabBar
var table_headers: HBoxContainer
var match_choices: HBoxContainer
var match_buttons: Array[Button]=[]
var match_fighters: Array=[]
var binding_help := Label.new()
var navigation := Label.new()
var _binding_player: int = 0
var _gamepads: Array[bool] = [false, false]
var _menu_gamepad: bool = false
func _init() -> void:
	theme=PixelPanel.NEO_THEME
	theme_type_variation="PixelPanel"
	custom_minimum_size=Vector2(596,292)
	var column:=VBoxContainer.new();add_child(column)
	var heading:=HBoxContainer.new();column.add_child(heading)
	title=Label.new();title.text="招式表 · F2关闭";title.size_flags_horizontal=Control.SIZE_EXPAND_FILL;heading.add_child(title)
	title.add_theme_color_override("font_color", Color("ffd477"))
	var roster:=UfeRosterModel.new()
	for entry in roster.entries:
		if UfeRosterModel.implemented(str(entry.id)):fighter_ids.append(str(entry.id))
	var previous:=PixelButton.new("上一位");heading.add_child(previous)
	previous.pressed.connect(func():cycle_fighter(-1))
	fighter_choice=FighterName.new(12,true);fighter_choice.custom_minimum_size.x=136;heading.add_child(fighter_choice)
	var next:=PixelButton.new("下一位");heading.add_child(next)
	next.pressed.connect(func():cycle_fighter(1))
	var back := PixelButton.new("返回")
	heading.add_child(back)
	back.pressed.connect(func(): back_requested.emit())
	match_choices=HBoxContainer.new();column.add_child(match_choices);match_choices.hide()
	for player in range(2):
		var button:=PixelButton.new("%dP当前"%[player+1]);match_choices.add_child(button);match_buttons.append(button)
		button.pressed.connect(select_match_player.bind(player))
	navigation.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	navigation.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	match_choices.add_child(navigation)
	form_note=RichTextLabel.new();form_note.bbcode_enabled=true;form_note.fit_content=false;form_note.scroll_active=true;form_note.custom_minimum_size.y=28;column.add_child(form_note)
	tabs=PixelTabBar.new();column.add_child(tabs);tabs.set_tabs(TITLES)
	tabs.tab_changed.connect(show_page)
	var headers:=HBoxContainer.new();table_headers=headers;column.add_child(headers)
	for cell in [["输入",132],["招式",220],["起手",40],["攻击",40],["收招",40],["伤害",40]]:
		var label:=Label.new();label.text=cell[0];label.custom_minimum_size.x=cell[1];headers.add_child(label)
		label.add_theme_color_override("font_color",Color("8ddaff"))
	rows.custom_minimum_size.y=72;rows.size_flags_vertical=Control.SIZE_EXPAND_FILL;column.add_child(rows)
	binding_help.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	binding_help.add_theme_color_override("font_color",Color("bfd8ff"))
	column.add_child(binding_help)

func handle_key(key: int) -> bool:
	match key:
		KEY_Q, KEY_E:
			show_page(posmod(page + (-1 if key == KEY_Q else 1), TITLES.size()))
			tabs.tabs[page].grab_focus()
		KEY_PAGEUP, KEY_PAGEDOWN:
			var distance := maxi(1, int(rows.size.y) - 20)
			rows.scroll_vertical += -distance if key == KEY_PAGEUP else distance
		_: return false
	return true

func update_bindings(gamepads: Array[bool], menu_gamepad: bool) -> void:
	_gamepads = gamepads
	_menu_gamepad = menu_gamepad
	if visible: _show_bindings()

func _show_bindings() -> void:
	var gamepad := _gamepads[_binding_player]
	navigation.text = "方向键选择　A 确认　B 返回　L1 / R1 翻页" if _menu_gamepad else "Q / E 切换分类　PgUp / PgDn 翻页"
	var lines := PackedStringArray()
	for group in [["light", "heavy", "throw", "guard", "crush"], ["ranged", "special", "charge", "dodge", "transform"]]:
		var keys := PackedStringArray()
		for action in group:
			keys.append("%s %s" % [UfeControlBindings.LABELS[action], UfeControlBindings.binding_text(_binding_player, action, gamepad)])
		lines.append("　".join(keys))
	var up := UfeControlBindings.binding_text(_binding_player, "up", gamepad)
	var jump := UfeControlBindings.binding_text(_binding_player, "jump", gamepad)
	lines.append("远程 + ↖/↑/↗/↘/↙　%s 只组合方向　%s 独立跳跃　按住超重击蓄力" % [up, jump])
	binding_help.text = "%dP　" % (_binding_player + 1) + "\n".join(lines)

static func category(entry: Dictionary) -> int:
	var id:=str(entry.move)
	if id.begins_with("special") or id in ["air_special","battle_transform","super_special3"]:return 7
	if bool(entry.get("direction_skill",false)):return 6
	if "throw" in id or id=="dash_grab":return 5
	if id.begins_with("chase_"):return 3
	for state in entry.states:
		if "air" in str(state):return 2
	if "crouch" in entry.states and not "idle" in entry.states:return 1
	if id.begins_with("crouch_") or id in ["sweep","slide","low_pulse"]:return 1
	if not "idle" in entry.states and not "light" in id and not id in ["heavy2","heavy3"]:return 4
	return 0
func set_match_fighters(fighters: Array) -> void:
	match_fighters.clear()
	for fighter in fighters:
		match_fighters.append({"definition":fighter.definition,"form_id":fighter.form_id,"base_id":fighter.base_definition.id})
	match_choices.visible=match_fighters.size()==2
	if match_choices.visible:select_match_player(0)

func select_match_player(player: int) -> void:
	if player<0 or player>=match_fighters.size():return
	var selected: Dictionary=match_fighters[player]
	set_fighter(selected.definition,str(selected.form_id),str(selected.get("base_id","")),player)
	title.text="招式表 · %dP当前 · F2关闭"%[player+1]

func set_fighter(data: UfeFighterDefinition, form_id: String="", base_id: String="", player: int = 0) -> void:
	title.text="招式表 · F2关闭"
	_binding_player = player
	_show_bindings()
	# 形态定义以本人基础ID读切换表；招式与动画仍取当前形态自己的数据。
	var registry_id: String=base_id if not base_id.is_empty() else data.id
	if UfeBattleFormCatalog.battle_playable(registry_id) and not data.moves.has("battle_transform"):
		data = UfeBattleFormCatalog.prepare(registry_id,true).definition
	fighter_data=data;entries=data.command_table.duplicate(true)
	# P按现有能量格数选择等级；表中的每个等级读取自己的数据，不用一级数值代表全部必杀。
	for entry in data.command_table:
		if entry.move!="special":continue
		for level in [2,3]:
			var id:="special%d"%level
			if data.moves.has(id):
				var variant: Dictionary=entry.duplicate(true);variant.move=id;entries.append(variant)
		if data.moves.has("super_special3"):
			var super_entry: Dictionary=entry.duplicate(true); super_entry.move="super_special3"; entries.append(super_entry)
	clips=UfeContentDatabase.read_json("res://assets/fighters/%s/animations/manifest.json"%data.id).clips
	var enabled_form: Dictionary=UfeBattleFormCatalog.registry().get(registry_id,{})
	if data.moves.has("battle_transform"):
		var form: Dictionary=enabled_form
		var transform_clips: Dictionary=clips
		if form.has("choices"):
			# 多形态共用一段切换动作；预览取基础形态清单里的 form_switch。
			transform_clips=clips
		elif str(form.get("mode",""))=="definition":
			transform_clips=UfeContentDatabase.read_json("res://assets/fighters/%s/animations/manifest.json"%str(form.target)).clips
		clips.battle_transform=transform_clips.get(str(form.get("transform_animation","super_transform")),{})
	fighter_choice.set_fighter(data.id,"","",form_id)
	var notes: PackedStringArray=[]
	for form in UfeFighterDisplay.battle_forms(registry_id):
		var identity:=UfeFighterDisplay.resolved_id(registry_id,str(form.id))
		var implemented: bool=bool(form.get("implemented",false))
		if enabled_form.has("choices"):
			implemented=false
			for raw in enabled_form.choices:
				if str(raw.get("id",""))==str(form.id):
					implemented=bool(raw.get("enabled",false)) and bool(raw.get("implemented",true))
					break
		elif not enabled_form.is_empty():
			var registered_identity:=UfeFighterDisplay.resolved_id(registry_id,str(enabled_form.get("id","")))
			implemented=bool(enabled_form.get("enabled",false)) and identity==registered_identity
		var color:=UfeFighterDisplay.name_color(identity).to_html(false)
		notes.append("[color=#"+color+"]"+str(form.name).replace("[","[lb]")+"[/color] · 战斗中切换"+("" if implemented else "（未实装）"))
	if data.moves.has("battle_transform"):
		if enabled_form.has("choices"):
			notes.append("单按形态键回到标准形态，配合方向切换其它已开放形态。切换不耗气、不限次数，过程中没有无敌时间。")
		else:
			var suffix: String="宇宙奇迹光线后恢复普通泰罗。" if data.id=="ultraman-taro" else "EX形态持续至本局结束。"
			notes.append("满 3 格且生命不超过一半时可按形态键变身，每局一次，演出时无敌。"+suffix)
	form_note.text="\n".join(notes);form_note.visible=not notes.is_empty()
	show_page(page)
func show_page(index: int) -> void:
	page=index
	rows.scroll_vertical = 0
	for i in range(tabs.tabs.size()):tabs.tabs[i].set_pressed_no_signal(i==index)
	for child in rows.rows.get_children():rows.rows.remove_child(child);child.queue_free()
	if table_headers!=null:table_headers.visible=index!=8
	if index==8:
		var input_help: String="远程+↖/↑/↗/↘/↙一方向一招（1P %s / 2P %s）；上方向只组合不跳跃。独立跳跃：1P %s / 2P %s；形态：1P %s / 2P %s，配合方向选已开放形态；手柄键位见设置。"%[UfeInputRouter.binding_label(0,"ranged"),UfeInputRouter.binding_label(1,"ranged"),UfeInputRouter.binding_label(0,"jump"),UfeInputRouter.binding_label(1,"jump"),UfeInputRouter.binding_label(0,"transform"),UfeInputRouter.binding_label(1,"transform")]
		var stamina_help: String="体力：上限%d。每招按表消耗；不足时不能启动需要体力的招式，不消耗体力的招式仍可使用。"%UfeStaminaRules.MAXIMUM
		var guard_help: String="防御会消耗体力，耗尽会破防约0.6秒，结束恢复至%d，避免连续空体破防。"%UfeStaminaRules.GUARD_BREAK_RECOVERY
		var recovery_help: String="出招、举防、蓄力超重、闪避与格挡硬直时暂停恢复（零耗轻击、投技与空举防不重置冷却）；停耗%.1f秒后自动恢复，站蹲每秒回%d、移动/跳跃/受身%d、蓄能/倒地受击%d。"%[float(UfeStaminaRules.RECOVERY_DELAY)/60.0,UfeStaminaRules.REST_REGEN*60,UfeStaminaRules.WALK_REGEN*60,UfeStaminaRules.ACTIVE_REGEN*60]
		var dodge_help: String="闪避消耗%d体力；足额保留12帧无敌，不足仍可闪避、无敌缩为%d帧。"%[UfeStaminaRules.DODGE_COST,UfeStaminaRules.TIRED_DODGE_INVULNERABLE]
		for value in ["能量：用于必杀与标注能量费用的招式；不足时不能释放。", stamina_help, guard_help, recovery_help, dodge_help, input_help]:
			var explanation:=Label.new();explanation.text=value;explanation.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;explanation.size_flags_horizontal=Control.SIZE_EXPAND_FILL;rows.rows.add_child(explanation)
		return
	for entry in entries:
		if category(entry)!=index:continue
		var row:=HBoxContainer.new();rows.rows.add_child(row)
		var input:=InputGlyphs.new();input.custom_minimum_size.x=132
		input.show_input(int(entry.directions[0]),int(entry.buttons),entry.directions,entry.directions.size()>1);row.add_child(input)
		var move: Dictionary=fighter_data.moves.get(entry.move,{}) if fighter_data!=null else {}
		var is_ready: bool=not move.is_empty() and clips.has(entry.move) and not clips[entry.move].is_empty()
		var details:=VBoxContainer.new();details.custom_minimum_size.x=220;row.add_child(details)
		var label:=Label.new();label.text=move_title(entry,move,is_ready);label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;details.add_child(label)
		var costs:=Label.new();costs.text=move_costs(move) if is_ready else "费用待实装核验";costs.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART;details.add_child(costs)
		costs.add_theme_color_override("font_color",Color("9cbbdd") if is_ready else Color("ffbe81"))
		for key in ["startup","active","recovery","damage"]:
			var number:=Label.new();number.text=str(int(move.get(key,0))) if is_ready else "—";number.custom_minimum_size.x=40;row.add_child(number)
			if key=="damage" and is_ready:number.add_theme_color_override("font_color",Color("ffd477"))

static func move_title(entry: Dictionary, move: Dictionary, is_ready: bool) -> String:
	var move_name:=str(move.get("display_name",entry.get("display_name",entry.get("move","未命名招式"))))
	return move_name if is_ready else "待制作："+move_name

static func move_costs(move: Dictionary) -> String:
	var energy:=int(move.get("energy_cost",0))
	var energy_text:="0"
	if energy>0:
		@warning_ignore("integer_division")
		energy_text=("%d格"%(energy/1000) if energy%1000==0 else "%d点"%energy)
	return "能量 %s · 体力 %d"%[energy_text,int(move.get("stamina_cost",0))]

func cycle_fighter(direction: int) -> void:
	if fighter_ids.is_empty():return
	var index:=fighter_ids.find(fighter_data.id) if fighter_data!=null else 0
	set_fighter(UfeContentDatabase.fighter(str(fighter_ids[posmod(index+direction,fighter_ids.size())]),true))
