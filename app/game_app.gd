extends Control
const TrainingInputAudit = preload("res://app/training_input_audit.gd")
const DUMMY_NAMES := ["站立", "下蹲", "跳跃", "自动防御", "对手录制回放"]
var training_input_audit: TrainingInputAudit
var simulation: UfeMatchDirector
var recorder: UfeReplayRecorder
var replay: UfeReplayRecorder
var replay_cursor: int = 0
var replay_complete: bool = false
var screen: UfeBattleScreen
var viewport: SubViewport
var view: UfeSideView
var image: SubViewportContainer
var hud: UfeBattleHUD
var audio: UfeSideAudio
var paused: bool = false
var training: bool = false
var local: bool = false
var demo: bool = false
var dummy: int = 0
var intro: int = 75
var message: String = ""
var capture_path: String = ""
var capture_tick: int = 0
var auto_quit: int = 0
var _shutting_down: bool = false
var capture_frame: int = 6
var harness: UfeAppHarness = null
var ending_tick: int = 0
var ko_finish := UfeKoFinishPresentation.new()
var selected_fighters: Array=["ultraman","zetton"]
# 选人界面选定的出场形态；"default"为基础形态。回放按录像内形态复原。
var selected_forms: Array=["default","default"]
var battle_preferences: Dictionary={}
var front: UfeFrontEnd
var training_overlay: UfeTrainingOverlay
var direct_battle: bool=false
var dummy_tape: Array=[]
var dummy_facings: Array=[]
var dummy_relative: bool=false
var dummy_recording: bool=false
var dummy_cursor: int=0
var match_seed: int=20261022
var computers: Array=[]
var ai_difficulty: String="normal"

func _on_joy_connection_changed(_device: int, _connected: bool) -> void:
	UfeInputRouter.configure()
	if is_instance_valid(screen): screen.refresh_bindings()

func _ready() -> void:
	UfeWindowFitter.size_window(self)
	get_tree().auto_accept_quit = false
	var args := OS.get_cmdline_user_args()
	training_input_audit=TrainingInputAudit.from_arguments(args)
	UfeInputRouter.configure()
	# 随主节点自动断开，避免Input单例在语言卸载后才释放匿名脚本引用。
	Input.joy_connection_changed.connect(_on_joy_connection_changed)
	for arg in args:
		if arg.begins_with("--harness="):
			var harness_path := arg.trim_prefix("--harness=")
			if not harness_path.is_empty():
				var loaded_harness := load(harness_path)
				if loaded_harness is Script:
					harness = loaded_harness.new() as UfeAppHarness
		if arg.begins_with("--match-seed="):match_seed=int(arg.trim_prefix("--match-seed="))
		if arg in ["--battle","--local","--training"]:direct_battle=true
		if arg.begins_with("--demo"): demo = true
		if arg == "--local": local = true
		if arg == "--training": training = true
		if arg.begins_with("--capture="): capture_path = arg.trim_prefix("--capture=")
		if arg.begins_with("--auto-quit="): auto_quit = int(arg.trim_prefix("--auto-quit="))
		if arg.begins_with("--capture-frame="): capture_frame = int(arg.trim_prefix("--capture-frame="))
	if harness != null:
		harness.parse_args(self, args)
	start_match()
	if not demo and not direct_battle:
		_show_page("title")
	if harness != null:
		harness.after_ready(self)
		_refresh_hud()
	print("UFEneo 2D | 60 tick | replay v6")

func content_commands() -> UfeCommandPages:
	return front.content.get_child(0) as UfeCommandPages

func _selected_match() -> UfeMatchDirector:
	var ids := harness.override_matchup() if harness != null else []
	var next_match := _battle_match(ids, selected_forms, false) if ids.size() == 2 else _battle_match(selected_fighters, selected_forms, training)
	if harness != null:
		harness.prepare_match(next_match)
	return next_match

func start_match() -> void:
	dummy_recording=false
	dummy_cursor=0
	ko_finish.reset()
	for child in get_children():
		remove_child(child)
		child.queue_free()
	simulation = _selected_match()
	recorder = UfeReplayRecorder.new()
	_reset_computers()
	replay = null
	replay_cursor = 0
	replay_complete = false
	message = ""
	paused = false
	intro = 0 if demo else 75
	if harness != null:
		intro = harness.intro_ticks(intro, true)
	ending_tick=0
	view = UfeSideView.new()
	battle_preferences=UfePlayerSettings.values()
	view.selected_stage=UfeBattleStageCatalog.valid_id(str(battle_preferences.get("battle_stage",UfeBattleStageCatalog.default_id())))
	view.bind_match(simulation)
	if harness != null:
		harness.configure_view(view)
	hud = UfeBattleHUD.new()
	training_overlay = UfeTrainingOverlay.new()
	front = UfeFrontEnd.new()
	screen = UfeBattleScreen.new(view, hud, training_overlay, front)
	viewport = screen.viewport
	image = screen.image
	add_child(screen)
	hud.set_stage(view.selected_stage)
	hud.action_requested.connect(_action)
	front.action_requested.connect(_front_action)
	front.sound_requested.connect(func(id:String,owner_index:int):audio.cue(id,false,owner_index))
	audio = UfeSideAudio.new()
	add_child(audio)
	audio.configure_battle_music(simulation.fighters.map(func(f):return f.definition.id),view.selected_stage,battle_preferences)
	UfePlayerSettings.apply(battle_preferences,false)
	screen.refresh_bindings()
	_refresh_hud()
	if harness != null:
		harness.after_start_match(self)

func _action(action: String) -> void:
	match action:
		"pause":
			if hud.commands.visible:
				_toggle_commands()
			elif hud.settings.visible:
				hud.show_pause(true, true)
			else:
				dummy_recording = false
				if dummy == 4 and dummy_tape.is_empty(): dummy = 0
				hud.show_pause(not hud.menu.visible)
				paused = hud.menu.visible or replay_complete
		"boxes": view.show_boxes = not view.show_boxes
		"back_pause":
			paused = true
			hud.show_pause(true, true)
		"settings":
			paused = true
			hud.show_settings()
		"restart": reset_round()
		"training":
			training = not training
			reset_round()
		"local":
			local = true
			training = false
			reset_round()
		"dummy":
			if dummy_recording:
				hud.toast.show_message("请先暂停，结束陪练录制")
				return
			dummy = (dummy + 1) % DUMMY_NAMES.size()
			if dummy == 4 and dummy_tape.is_empty(): dummy = 0
			dummy_cursor = 0
			hud.toast.show_message(("对手行为：" if training and replay==null else "进入训练后生效：") + DUMMY_NAMES[dummy])
		"dummy_facing":
			dummy_relative=not dummy_relative
			dummy_cursor=0
			hud.toast.show_message("陪练按当前朝向复现，从头播放" if dummy_relative else "陪练按原始左右复现，从头播放")
		"dummy_record","dummy_playback":
			if action == "dummy_playback" and dummy_tape.is_empty():
				hud.toast.show_message("暂无陪练录制，请先用 2P 录制")
				return
			if not _prepare_dummy_session():return
			training=true
			dummy=4
			dummy_recording=action=="dummy_record"
			dummy_cursor=0
			if dummy_recording:
				dummy_tape.clear()
				dummy_facings.clear()
			paused=false
			hud.close_overlays()
			hud.toast.show_message("录制陪练：使用2P键位，Enter停止" if dummy_recording else "循环播放陪练录制")
		"commands": _toggle_commands()
		"home":
			hud.close_overlays()
			_show_page("title")
		"replay": play_replay()
		"select":
			hud.close_overlays()
			front.mode = "training" if training else "local" if local else "cpu"
			front.selections=selected_fighters.duplicate()
			front.selected_forms=selected_forms.duplicate()
			front.confirmed=[false,false]
			_show_page("select")
	_refresh_hud()
	audio.set_context("select" if front.visible and front.page in ["select","stage","vs"] else "menu" if front.visible else "paused" if paused else "battle")

func _toggle_commands() -> void:
	hud.show_commands(simulation.fighters[0].definition, simulation.fighters)
	paused = replay_complete or hud.has_overlay()

func _refresh_hud() -> void:
	hud.set_mode(training, local, ai_difficulty, DUMMY_NAMES[dummy], dummy_relative, dummy_recording)
	if replay != null:
		hud.show_replay(replay_cursor, replay.frames.size(), message if replay_complete else "")

func _show_page(page: String) -> void:
	dummy_recording=false
	audio.suspend_battle()
	ko_finish.reset()
	view.bind_match(simulation)
	paused=true
	front.open(page)
	view.hide()
	hud.hide()
	training_overlay.hide()
	audio.set_context("select" if page=="select" else "menu")

func _front_action(action: String) -> void:
	if action.begins_with("music_preview:"):
		audio.preview_music(action.trim_prefix("music_preview:"))
		return
	if action.begins_with("sound:"):
		audio.cue(action.trim_prefix("sound:"))
		return
	match action:
		"quit":shutdown()
		"back":_show_page({"vs":"stage", "stage":"select"}.get(front.page,"title"))
		"begin_match":
			selected_fighters=front.selections.duplicate()
			selected_forms=front.selected_forms.duplicate()
			battle_preferences=front.stage_options.duplicate(true) if not front.stage_options.is_empty() else UfePlayerSettings.values()
			view.set_stage(str(battle_preferences.get("battle_stage",UfeBattleStageCatalog.default_id())))
			hud.set_stage(view.selected_stage)
			training=front.mode=="training"
			local=front.mode=="local"
			reset_round()
			if harness != null:
				harness.on_begin_match_from_front(self)
			view.show();hud.show();front.hide()

# 完整回放/终局不能直接接实时输入；先成功装配新局，再提交模式变更。
func _prepare_dummy_session() -> bool:
	if replay==null and not simulation.finished:return true
	var ids: Array=replay.fighter_ids.duplicate() if replay!=null else [simulation.fighters[0].base_definition.id,simulation.fighters[1].base_definition.id]
	if ids.size()!=2:return false
	var next_match := _battle_match(ids, selected_forms, true)
	if next_match==null:
		hud.toast.show_message("无法建立训练对局，陪练录制已保留")
		return false
	selected_fighters=ids
	training=true
	_install_round(next_match)
	return true

func reset_round() -> void:
	_install_round(_selected_match())

func _install_round(next_match: UfeMatchDirector, playback: UfeReplayRecorder = null) -> void:
	audio.suspend_battle()
	ko_finish.reset()
	dummy_recording=false
	dummy_cursor=0
	simulation=next_match
	view.bind_match(simulation)
	replay = playback
	replay_cursor = 0
	replay_complete = false
	message = ""
	paused = false
	training_overlay.reset_display()
	hud.reset_display()
	screen.refresh_bindings()
	if replay == null:
		recorder = UfeReplayRecorder.new()
		_reset_computers()
		intro = harness.intro_ticks(75, false) if harness != null else 75
	else:
		selected_fighters = replay.fighter_ids.duplicate()
		selected_forms = replay.forms.duplicate()
		intro = 0
	ending_tick=0
	audio.configure_battle_music(simulation.fighters.map(func(f):return f.definition.id),view.selected_stage,battle_preferences)
	audio.next_battle()
	if view.layered_stage!=null:view.layered_stage.restart()
	_refresh_hud()

func _reset_computers() -> void:
	ai_difficulty=str(UfePlayerSettings.values().get("ai_difficulty","normal"))
	computers=[UfeComputerController.new(match_seed,ai_difficulty,0),UfeComputerController.new(match_seed,ai_difficulty,1)]
	recorder.match_seed=match_seed
	recorder.ai_difficulty=ai_difficulty

func play_replay() -> void:
	var candidate := UfeReplayMatch.load_last(recorder if replay == null else null, _battle_match)
	if candidate == null:
		if replay == null: message = UfeReplayRecorder.last_error
		hud.toast.show_message(UfeReplayRecorder.last_error, 4.0)
		return
	_install_round(candidate.simulation, candidate.recording)

func _input(event: InputEvent) -> void:
	if _shutting_down or not is_instance_valid(front): return
	if training_input_audit!=null:training_input_audit.record_event(event)
	UfeInputRouter.track_menu_input(event, paused or front.visible)
	if front.capture_binding_input(event) or PixelChoice.handle_active_input(event):
		get_viewport().set_input_as_handled()
		return
	screen.track_device(event)
	if front.visible:
		if front.handle_input(event): get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("pause") or (paused and event.is_action_pressed("ui_cancel")):
		_action("pause")
		get_viewport().set_input_as_handled()
		return
	if paused and event is InputEventJoypadButton and event.pressed and hud.handle_pad(event.button_index):
		get_viewport().set_input_as_handled()
		return
	if not event is InputEventKey or not event.pressed or event.echo: return
	if paused and hud.handle_key(event.keycode):
		get_viewport().set_input_as_handled()
		return
	match event.keycode:
		KEY_ENTER,KEY_KP_ENTER,KEY_ESCAPE: _action("pause")
		KEY_F1: _action("boxes")
		KEY_F2: _action("commands")
		KEY_F3: _action("training")
		KEY_F4: _action("replay")
		KEY_F5: _action("dummy")
		KEY_F6: _action("select")
		KEY_R: _action("restart")
		_: return
	# 根窗口先消费全局快捷键，避免SubViewport转发后Enter再次激活“继续”。
	get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST: shutdown()

## 同步停播并断开音频流引用；任何退出路径（菜单、窗口关闭、--quit-after）都会
## 经过 _exit_tree。AudioServer 在独立线程按真实时间回收 playback，headless 帧
## 循环极快，必须让出真实时间，否则退出时报 AudioStream/Playback 泄漏。
func _release_audio_sync() -> void:
	if is_instance_valid(audio): audio.release_audio()

func _exit_tree() -> void:
	_release_audio_sync()
	OS.delay_msec(120)

## quit_tree=false 时只拆解自身资源、不结束进程，供同一进程内的多实例测试收尾。
func shutdown(exit_code: int = 0, quit_tree: bool = true) -> void:
	if _shutting_down: return
	_shutting_down = true
	if training_input_audit!=null:training_input_audit.close()
	set_physics_process(false)
	viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED
	# 停播并断开流引用：播放中的 AudioStreamPlayer 若在音频线程回收前被
	# free，会留下 AudioStream/Playback 残留。
	_release_audio_sync()
	await get_tree().process_frame
	ko_finish.reset()
	view.simulation = null
	simulation = null
	recorder = null
	replay = null
	for child in get_children(): child.free()
	view = null
	viewport = null
	image = null
	hud = null
	if quit_tree:get_tree().quit(exit_code)

func _physics_process(_delta: float) -> void:
	if training_input_audit!=null:training_input_audit.begin_frame(self)
	if is_instance_valid(view) and view.layered_stage!=null:view.layered_stage.frozen=paused
	if harness != null:
		harness.before_physics(self, capture_tick)
	if is_instance_valid(front) and front.visible:
		if harness != null:
			harness.on_front_visible(self, capture_tick)
		_finish_tick()
		return
	if harness != null:
		harness.before_simulation_step(self, capture_tick)
	if not paused: _advance_match()
	_present_match()
	if harness != null:
		harness.after_step(self, capture_tick)
	_finish_tick()

func _live_inputs() -> Array:
	var first: UfeInputFrame = computers[0].sample(simulation) if demo else UfeInputRouter.poll(0)
	var second: UfeInputFrame
	if training: second = _dummy_input()
	elif local: second = UfeInputRouter.poll(1)
	else: second = computers[1].sample(simulation)
	if harness != null:
		var overridden := harness.override_inputs(self, capture_tick, first, second)
		if overridden.size() == 2: return overridden
	return [first, second]

func _advance_match() -> void:
	if intro > 0:
		intro -= 1
		return
	var inputs: Array
	if replay != null:
		if replay_cursor >= replay.frames.size():
			if ko_finish.can_pause_replay(simulation, ending_tick) and not audio.has_pending_ending_voice():
				message = "回放验证一致" if replay.final_hash == simulation.state_hash() else "回放状态不一致"
				replay_complete = true
				paused = true
				_refresh_hud()
				audio.set_context("paused")
			return
		var pair: Array = replay.frames[replay_cursor]
		inputs = [UfeInputFrame.unpack(pair[0]), UfeInputFrame.unpack(pair[1])]
	else:
		if simulation.finished: return
		inputs = _live_inputs()
		if dummy_recording: _record_dummy_input(inputs[1])
	if training_input_audit != null: training_input_audit.sampled(inputs[1], "replay" if replay != null else "live")
	simulation.step(inputs)
	hud.record_inputs(inputs)
	if training: training_overlay.record(inputs)
	elif replay == null and not demo: hud.record_denials(simulation, local)
	if replay != null:
		replay_cursor += 1
		hud.show_replay(replay_cursor, replay.frames.size())
	else:
		recorder.append(inputs, simulation)
		if simulation.finished and recorder.save_file(UfeReplayMatch.LAST_PATH) != OK:
			hud.toast.show_message("无法保存本局回放")

func _present_match() -> void:
	var display_sim:=ko_finish.sample(simulation,paused)
	if not is_same(view.simulation,display_sim):
		audio.begin_finish(simulation,display_sim)
		view.bind_match(display_sim,true)
	view.intro_tick=75-intro if intro>0 else -1
	view.ending_tick=ending_tick
	if not paused and display_sim.finished: ending_tick+=1
	view.feedback.advance_effects(ko_finish.effect_steps, simulation.hitstop>0)
	hud.debug_visible = view.show_boxes
	hud.update_match(display_sim, message, intro, training, paused)
	training_overlay.visible=training and not paused and not view.show_boxes
	if training and not paused: training_overlay.update_match(simulation)
	view.update_view()
	audio.sync(display_sim,paused,intro>0,simulation)
	if not paused:audio.ceremony(display_sim,intro,ending_tick)

func _finish_tick() -> void:
	capture_tick += 1
	if not capture_path.is_empty() and capture_tick == capture_frame: _capture.call_deferred()
	if training_input_audit!=null:training_input_audit.end_frame(self)
	if auto_quit > 0 and capture_tick >= auto_quit: shutdown()

func _record_dummy_input(frame: UfeInputFrame) -> void:
	UfeDummySession.record_input(self, frame)

func _dummy_input() -> UfeInputFrame:
	return UfeDummySession.sample_input(self)

func _capture() -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(capture_path)

func _battle_match(ids: Array, forms: Array, allow_pilot: bool) -> UfeMatchDirector:
	return UfeBattleFormCatalog.match_for(str(ids[0]), str(ids[1]), allow_pilot, {}, forms)
