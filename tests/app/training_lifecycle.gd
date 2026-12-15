extends SceneTree
## 经真实主游戏动作与physics入口验证；必须使用隔离XDG运行，F4会写user://last_replay.json。
class TestApp extends "res://app/game_app.gd":
	var reject_match: bool=false
	func _ready() -> void:pass
	func _battle_match(ids: Array, forms: Array, allow_pilot: bool) -> UfeMatchDirector:
		if reject_match:return null
		return super._battle_match(ids, forms, allow_pilot)

var errors: Array=[]
var checks: int=0
var app: TestApp
func _initialize() -> void:call_deferred("run")
func check(ok: bool,label: String) -> void:
	checks+=1
	if not ok:errors.append(label);printerr(label)
func seed_tape() -> void:
	app.dummy_tape=[[1,0,0],[0,-1,UfeInputFrame.LIGHT],[-1,0,0]]
	app.dummy_facings=[1,1,-1]
	app.dummy_relative=true
	app.dummy=4
	app.dummy_cursor=2

func test_pause_navigation() -> void:
	app.intro=0
	app._physics_process(1.0/60.0)
	check(app.training_overlay.history==[[],[]] and app.training_overlay.info[0].text.is_empty(),"普通对局不构建训练输入图标和帧数据")
	check(app.hud.debug_label.text.is_empty() and not app.hud.input_history[0].is_empty(),"关闭 F1 时只保留历史，不拼调试文字")
	var frozen_hash:=app.simulation.state_hash()
	UfeReviewUIEvents.tap(app,KEY_ENTER)
	var commands_button: Button=app.hud.menu.get_child(0).get_child(3)
	commands_button.grab_focus()
	UfeReviewUIEvents.tap(app,KEY_ENTER)
	check(app.paused and app.hud.commands.visible,"从暂停菜单打开招式表")
	UfeReviewUIEvents.tap(app,KEY_F2)
	check(app.paused and app.hud.menu.visible and commands_button.has_focus(),"关闭招式表返回原暂停按钮")
	app._physics_process(1.0/60.0)
	check(app.simulation.state_hash()==frozen_hash,"关闭子页不偷跑一帧")
	app._action("back_pause")
	var settings_button: Button=app.hud.menu.get_child(0).get_child(4)
	settings_button.grab_focus()
	UfeReviewUIEvents.tap(app,KEY_ENTER)
	var focused:=app.viewport.gui_get_focus_owner()
	check(app.hud.settings.visible and focused!=null and app.hud.settings.is_ancestor_of(focused),"训练设置有初始焦点")
	UfeReviewUIEvents.tap(app,KEY_F2)
	UfeReviewUIEvents.tap(app,KEY_ESCAPE)
	check(app.paused and app.hud.settings.visible and focused!=null and focused.has_focus(),"Esc 从招式表回训练设置原焦点")
	UfeReviewUIEvents.tap(app,KEY_ESCAPE)
	check(app.paused and app.hud.menu.visible and settings_button.has_focus(),"Esc 从训练设置回暂停原焦点")
	UfeReviewUIEvents.tap(app,KEY_ESCAPE)
	check(not app.paused and not app.hud.menu.visible,"暂停顶层 Esc 恢复对局")

func test_training_display() -> void:
	app.training=true
	app.reset_round()
	app.intro=0
	app._physics_process(1.0/60.0)
	check(app.computers[1].last_tick==-1,"训练陪练不推进电脑反应队列")
	check(app.training_overlay.lists[0].get_child_count()==1,"训练显示实际输入")
	var first_glyph: Node=app.training_overlay.lists[0].get_child(0)
	Input.action_press("p1_right")
	app._physics_process(1.0/60.0)
	Input.action_release("p1_right")
	check(app.training_overlay.lists[0].get_child(0)==first_glyph,"新输入复用仍在历史中的图标")
	app.training_overlay.feedback_ticks[0]=30
	app._action("pause")
	var word_age:=app.hud.word_age
	for tick in range(5):app._physics_process(1.0/60.0)
	check(app.training_overlay.feedback_ticks[0]==30 and app.hud.word_age==word_age,"暂停冻结训练提示和 HUD 时间")
	app._action("restart")
	check(app.training_overlay.history==[[],[]] and app.training_overlay.feedback_ticks==[0,0],"再战清空双方输入和旧反馈")
	check(app.training_overlay.lists[0].get_child_count()==0 and app.training_overlay.info[0].text.is_empty(),"再战移除上一局图标与帧数据")
	app._action("pause")
	app._action("settings")
	app._action("dummy_playback")
	check(app.paused and app.hud.settings.visible and "暂无" in app.hud.toast.label.text,"空陪练带在设置内给出提示并保留暂停")
	for step in range(4):app._action("dummy")
	check(app.dummy==0, "无录制时切换陪练跳过空磁带")
	app._action("dummy_record")
	app.intro=0
	app._physics_process(1.0/60.0)
	check("录制" in app.hud.mode_label.text and app.dummy_tape.size()==1,"录制期间 HUD 有常驻标记")
	UfeReviewUIEvents.tap(app,KEY_ESCAPE)
	check(app.paused and not app.dummy_recording and app.dummy_tape.size()==1,"Esc 暂停停止录制并保留磁带")

func pad_button(device: int, button: JoyButton) -> void:
	for pressed in [true, false]:
		var event := InputEventJoypadButton.new()
		event.device = device
		event.button_index = button
		event.pressed = pressed
		app.get_viewport().push_input(event)

func test_controller_navigation() -> void:
	var original := UfeInputRouter.slots.devices.duplicate()
	UfeInputRouter.slots.devices = PackedInt32Array([6, -1])
	var start := InputEventJoypadButton.new()
	start.device = 6
	start.button_index = JOY_BUTTON_START
	InputMap.action_add_event("pause", start)
	app.reset_round()
	pad_button(6, JOY_BUTTON_START)
	app._physics_process(1.0 / 60.0)
	check(app.paused and app.hud.menu.visible and app.intro == 75, "手柄 Start 只暂停一次")
	check("A 确认" in app.hud.hint_label.text and "R1" in app.training_overlay.titles[0].text, "手柄事件同步菜单和训练提示")
	check("小键盘7" in app.training_overlay.titles[1].text, "1P 手柄不改变 2P 键盘提示")
	for frame in range(3): await process_frame
	pad_button(6, JOY_BUTTON_DPAD_DOWN)
	pad_button(6, JOY_BUTTON_DPAD_DOWN)
	pad_button(6, JOY_BUTTON_A)
	check(app.hud.commands.visible and "L1 / R1" in app.hud.commands.navigation.text, "十字键和手柄 A 打开招式表")
	pad_button(6, JOY_BUTTON_B)
	check(app.paused and app.hud.menu.visible, "手柄 B 从招式表返回暂停")
	app._action("settings")
	pad_button(6, JOY_BUTTON_B)
	check(app.paused and app.hud.menu.visible, "手柄 B 从设置返回暂停")
	pad_button(6, JOY_BUTTON_B)
	check(not app.paused and not app.hud.menu.visible, "手柄 B 从暂停恢复对局")
	app._action("select")
	pad_button(6, JOY_BUTTON_X)
	check(app.front.active_player == 1, "单手柄可切换玩家")
	pad_button(6, JOY_BUTTON_X)
	pad_button(6, JOY_BUTTON_DPAD_RIGHT)
	check(app.front.selections[0] == "zetton", "手柄方向键移动 1P 选人光标")
	pad_button(6, JOY_BUTTON_DPAD_LEFT)
	pad_button(6, JOY_BUTTON_A)
	check(app.front.confirmed == [true, false], "单手柄先确认 1P")
	pad_button(6, JOY_BUTTON_A)
	check(app.front.page == "stage", "单手柄接着确认 2P")
	for frame in range(3): await process_frame
	for step in range(32):
		if app.viewport.gui_get_focus_owner() == app.front.stage_selector.begin_button: break
		pad_button(6, JOY_BUTTON_DPAD_DOWN)
	check(app.viewport.gui_get_focus_owner()==app.front.stage_selector.begin_button,"手柄可到达开始对战按钮")
	pad_button(6, JOY_BUTTON_B)
	check(app.front.page == "select", "手柄 B 从场景回选人")
	UfeInputRouter.slots.devices = PackedInt32Array([6, 9])
	pad_button(9, JOY_BUTTON_DPAD_LEFT)
	check(app.front.selections == ["ultraman", "ultraman"], "双手柄 2P 方向只动自己的光标")
	pad_button(9, JOY_BUTTON_DPAD_RIGHT)
	app._front_action("begin_match")
	InputMap.action_erase_event("pause", start)
	UfeInputRouter.slots.devices = original
	app.screen.refresh_bindings()
	check("远程 I" in app.training_overlay.titles[0].text, "断开手柄回退键盘提示")

func enter_replay(complete: bool) -> void:
	app.selected_fighters=["zetton","ultraman"]
	app.training=true
	app.reset_round()
	app.intro=0
	for tick in range(4):
		var pair: Array=[UfeInputFrame.make(),UfeInputFrame.make()]
		app.simulation.step(pair);app.recorder.append(pair,app.simulation)
	app.dummy_recording=true
	app._action("replay")
	check(not app.dummy_recording,"F4进入完整回放停止陪练录制")
	check(app.replay!=null,"真实F4入口载入回放")
	if complete:
		for tick in range(5):app._physics_process(1.0/60.0)
		check(app.paused and app.replay_cursor==4,"F4输入耗尽实际自动暂停")
	# 旧选人菜单和正在播放的回放可以来自不同组合，不能使用旧selected_fighters重建。
	app.selected_fighters=["ultraman","zetton"]
	seed_tape()
func test_transition(complete: bool,recording: bool) -> void:
	enter_replay(complete)
	var saved: Array=app.dummy_tape.duplicate(true)
	var facings: Array=app.dummy_facings.duplicate()
	if complete:app._action("pause")
	app._action("settings")
	app._action("dummy_record" if recording else "dummy_playback")
	var label:="%s/%s"%[complete,recording]
	check(app.replay==null and app.training and not app.paused,"回放切真实训练/"+label)
	check(app.selected_fighters==["zetton","ultraman"],"采用回放人物而非旧选人/"+label)
	check(app.simulation.fighters[0].base_definition.id=="zetton" and app.simulation.fighters[1].base_definition.id=="ultraman","新训练局人物匹配/"+label)
	check(app.simulation.tick==0 and app.recorder.frames.is_empty(),"重建初始状态与完整局录制/"+label)
	check(app.dummy_relative and app.dummy==4 and app.dummy_cursor==0,"保留方向和循环模式但归零游标/"+label)
	check(app.dummy_recording==recording,"录制状态正确/"+label)
	check(app.dummy_tape.is_empty() if recording else app.dummy_tape==saved,"仅显式新录制清磁带/"+label)
	if not recording:check(app.dummy_facings==facings,"播放保留逐帧朝向/"+label)
	check(app.intro==75,"保留正式75tick开场/"+label)
	for tick in range(75):app._physics_process(1.0/60.0)
	check(app.simulation.tick==0 and app.recorder.frames.is_empty() and app.intro==0,"开场不采样不录入/"+label)
	Input.action_press("p2_right")
	app._physics_process(1.0/60.0)
	Input.action_release("p2_right")
	check(app.simulation.tick==1 and app.recorder.frames.size()==1,"新训练实际推进并录完整局/"+label)
	if recording:check(app.dummy_tape==[[1,0,0]],"真实2P设备输入进入新磁带/"+label)
	else:check(app.dummy_cursor==1 and app.recorder.frames[0][1]==[-1,0,0],"首帧从磁带起点按朝向播放/"+label)
func run() -> void:
	UfeInputRouter.configure()
	app=TestApp.new();root.add_child(app);app.set_physics_process(false);app.start_match()
	test_pause_navigation()
	test_training_display()
	await test_controller_navigation()
	for complete in [false,true]:
		for recording in [false,true]:test_transition(complete,recording)
	# 转换失败必须保留正在播放的局、选人、磁带和模式。
	enter_replay(true)
	var old_sim:=app.simulation;var old_replay:=app.replay
	var saved: Array=app.dummy_tape.duplicate(true)
	var facings: Array=app.dummy_facings.duplicate()
	app.reject_match=true
	app._action("dummy_record")
	check(app.simulation==old_sim and app.replay==old_replay and app.paused,"构建失败不提交新局")
	check(app.dummy_tape==saved and app.dummy_facings==facings and app.dummy_cursor==2,"构建失败不损磁带与游标")
	check(app.selected_fighters==["ultraman","zetton"] and not app.dummy_recording,"构建失败不改选人与录制模式")
	app.reject_match=false
	# 防御性检查：完整回放中的录制调用不得污染磁带。
	app.dummy_recording=true
	app._record_dummy_input(UfeInputFrame.make(0,0,UfeInputFrame.HEAVY))
	check(app.dummy_tape==saved,"完整回放禁止边播边录")
	app._action("dummy_playback")
	app.dummy_cursor=2;app.dummy_recording=true
	app._action("restart")
	check(app.dummy_cursor==0 and not app.dummy_recording and app.dummy_tape==saved,"再战停止跨局录制并从头播放，保留磁带")
	check(app.dummy_relative and app.dummy==4,"再战保留方向及陪练模式")
	# 正常局结束后同样不能在finished模拟上继续采样。
	app.simulation.finished=true
	app._action("dummy_record")
	check(not app.simulation.finished and app.simulation.tick==0 and app.dummy_recording,"终局录制创建新训练局")
	app._action("select")
	check(app.front.visible and app.front.page=="select" and app.front.mode=="training", "训练重选保留对局模式")
	check(app.front.selections==app.selected_fighters and app.front.confirmed==[false,false], "重选沿用当前双方并重新确认")
	check(not app.dummy_recording,"离开对局结束录制边界")
	app._front_action("begin_match")
	check(app.training and not app.local and not app.paused and app.simulation.tick==0, "重选后回到新训练局")
	app._action("home")
	check(app.front.visible and app.front.page=="title", "返回正式主菜单")
	print("TRAINING_LIFECYCLE ",JSON.stringify({"checks":checks,"errors":errors}))
	await app.shutdown(0 if errors.is_empty() else 1)
	app.free()
	# AudioServer 在独立线程按真实时间回收 playback；headless 帧循环极快，
	# 只等帧不够，退出前必须让出真实时间，否则报 AudioStream 泄漏。
	OS.delay_msec(120)
