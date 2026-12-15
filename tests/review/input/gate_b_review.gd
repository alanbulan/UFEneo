class_name UfeGateBReview
extends RefCounted
## 审片仅导航和代按玩家一；玩家二始终经过正式困难电脑控制器。
var app: Node
var original_settings: Dictionary={}
var trace: Array=[]
var ended_at: int=-1
var capture_frames: int=0
var output_dir := "res://reports/review"
func click_button(text: String) -> void:
	if not UfeReviewUIEvents.click_button(app, text): push_error("未找到按钮 " + text)
func drive(frame: int,root: Node) -> void:
	app=root
	match frame:
		0:original_settings=UfePlayerSettings.values().duplicate()
		45:click_button("设置")
		85:
			for choice in app.front.find_children("*","Button",true,false):
				if choice is PixelChoice and choice.item_count==3 and choice.get_item_text(2)=="困难":
					choice.select(2)
					choice.item_selected.emit(2)
		125:click_button("返回")
		160:click_button("对战电脑")
		230:UfeReviewUIEvents.tap(app, KEY_J)
		260:UfeReviewUIEvents.tap(app, KEY_KP_1)
		280:click_button("开始对战")
func sample(frame: int,sim: UfeMatchDirector) -> UfeInputFrame:
	return player_input(frame,sim)
static func player_input(frame: int,sim: UfeMatchDirector) -> UfeInputFrame:
	var f:=sim.fighters[0];var b:=sim.fighters[1]
	var gap:=absi(b.x-f.x)
	if f.state=="thrown" or b.move_id in ["throw_forward","throw_back","dash_throw"]:return UfeInputFrame.make(0,0,UfeInputFrame.THROW if sim.tick%2==0 else 0)
	# 前半局有攻防交换，后半局追击/必杀。只使用普通输入，不调整生命、计时或电脑行为。
	if frame<4000:
		var move: Dictionary=b.definition.moves.get(b.move_id,{})
		if not move.is_empty() or not sim.projectiles.is_empty():return UfeInputFrame.make(0,-1 if move.get("level","")=="low" else 0,UfeInputFrame.GUARD)
		if frame%600<110 and gap>190:return UfeInputFrame.make(0,0,UfeInputFrame.CHARGE)
		if frame%600>300 and frame%600<360 and gap<110 and sim.tick%28==0:return UfeInputFrame.make(0,0,UfeInputFrame.LIGHT)
		return UfeInputFrame.make(-f.facing if gap<110 and frame%600<300 else f.facing if gap>220 else 0,0,UfeInputFrame.GUARD)
	if not f.move_id.is_empty():
		if f.combat.confirmed and int(f.motion.chase_window)>0:return UfeInputFrame.make(f.facing,1,UfeInputFrame.JUMP)
		if f.combat.confirmed and sim.tick%2==0:
			return UfeInputFrame.make(0,0,UfeInputFrame.HEAVY if "chase_end" in f.frame().cancel else UfeInputFrame.LIGHT)
		return UfeInputFrame.make()
	if int(f.stats.energy)>=1000 and sim.tick%2==0:return UfeInputFrame.make(0,0,UfeInputFrame.SPECIAL)
	if f.height>0:return UfeInputFrame.make(f.facing,0,UfeInputFrame.LIGHT if sim.tick%6==0 else 0)
	if gap>90:return UfeInputFrame.make(f.facing,0,UfeInputFrame.RANGED if sim.tick%75==0 else 0)
	if sim.tick%20==0:return UfeInputFrame.make(0,-1,UfeInputFrame.HEAVY)
	if sim.tick%20==10:return UfeInputFrame.make(f.facing,0,UfeInputFrame.HEAVY)
	return UfeInputFrame.make()
func observe(frame: int,sim: UfeMatchDirector) -> void:
	if ended_at>=0:return
	if sim.finished:ended_at=frame
	if frame%30==0 or not sim.events.is_empty() or sim.finished:
		trace.append({"frame":frame,"page":app.front.page if app.front.visible else "battle","tick":sim.tick,"hp":[sim.fighters[0].stats.hp,sim.fighters[1].stats.hp],"energy":[sim.fighters[0].stats.energy,sim.fighters[1].stats.energy],"moves":[sim.fighters[0].move_id,sim.fighters[1].move_id],"states":[sim.fighters[0].state,sim.fighters[1].state],"events":sim.events.duplicate(true)})
	if not sim.finished and frame+1!=capture_frames and frame+1!=app.auto_quit:return
	var file:=FileAccess.open(output_dir.path_join("match-evidence.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify({"match_seed":app.match_seed,"difficulty":app.ai_difficulty,"p2_input_source":"UfeComputerController.sample","p1_input_source":"审片脚本代按，未改模拟","ended_at_frame":ended_at,"winner":sim.winner,"finished":sim.finished,"state_hash":sim.state_hash(),"ai_actions":app.computers[1].actions,"frames":trace},"\t"))
	if app.recorder.save_file(output_dir.path_join("match-replay.json"))!=OK:push_error("无法写入对局回放")
	UfePlayerSettings.apply(original_settings)
