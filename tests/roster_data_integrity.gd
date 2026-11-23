extends SceneTree
## 逐角色核对已装机招式与状态帧能实际加载：每个本地招式通过规则校验，
## 帧 sprite 不越出 clip 帧数，状态 clip 都有 state_frames 条目。
## 只做数据自洽检查，不代表美术/听感通过。
var failures: Array[String] = []
var fighters := ["zoffy", "mother-of-ultra", "ultraman-gaia", "father-of-ultra", "ultraman-king", "ultraman-zero", "ultraman-justice"]
# 运行时可能读取的状态键（fighter.gd / side_view.gd 的 animation_key 与分派）。
const RUNTIME_STATE_KEYS := [
	"idle", "walk_forward", "walk_back", "crouch", "crouch_start", "crouch_rise", "crouch_turn",
	"crouch_guard", "guard", "dash_start", "dash_stop", "takeoff", "chase_takeoff",
	"vertical_jump", "flip_forward", "flip_back", "air_apex", "air_tech",
	"hit_high", "hit_mid", "hit_crouch", "hit_air", "launch_rise", "launch_fall",
	"blockstun", "crouch_blockstun", "guardbreak", "stun", "down", "wake", "wake_low", "wake_mid",
	"dodge", "backstep", "bounce", "roll_forward", "roll_back", "getup", "land",
	"charge", "charge_start", "charge_stop", "burst",
	"throw_tech", "grabbed", "thrown_forward", "thrown_back", "thrown_air", "thrown_dash",
	"intro", "victory", "defeat", "timeout", "turn", "ko", "win",
]

func check(ok: bool, label: String) -> void:
	if not ok:
		failures.append(label)
		printerr("FAIL " + label)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	if "--i-ranged-contract" in OS.get_cmdline_user_args():
		check_i_ranged_contract()
		quit(0 if failures.is_empty() else 1)
		return
	# 已实装形态各自有独立定义与动作清单，必须与本体的七角色同口径核对。
	for row in UfeContentDatabase.read_json("res://content/roster/selection.json").entries:
		for form in row.get("forms",[]):
			if not bool(form.get("implemented",false)) or str(form.get("id","")) in fighters:continue
			if not FileAccess.file_exists("res://content/fighters/%s/definition.json"%str(form.id)):continue
			fighters.append(str(form.id))
	var required_moves: Array = UfeContentDatabase.read_json("res://content/templates/humanoid/move_manifest.json")
	# 变身/形态切换动画是招式片段，不是状态帧。
	var transform_clips: Dictionary = {}
	for source in UfeBattleFormCatalog.registry().values():
		for row in [source] + source.get("choices", []):
			var key := str(row.get("transform_animation", ""))
			if not key.is_empty(): transform_clips[key] = true
	for id in fighters:
		var definition := UfeContentDatabase.fighter(id, true)
		var manifest: Dictionary = UfeContentDatabase.read_json(
			"res://assets/fighters/%s/animations/manifest.json" % id)
		var clips: Dictionary = manifest.get("clips", {})
		check(not clips.is_empty(), id + " 有动画清单")
		if id == "zoffy": check_zoffy_data(definition, clips)
		else: check_air_runtime(id, definition, manifest)
		var local: Dictionary = {}
		var local_manifest := "res://content/fighters/%s/move_manifest.json" % id
		if FileAccess.file_exists(local_manifest):
			for move_id in UfeContentDatabase.read_json(local_manifest):
				local[move_id] = true
		for move_id in definition.moves:
			var data: Dictionary = definition.moves[move_id]
			check(UfeMoveData.validate(data), "%s/%s 规则校验" % [id, move_id])
			check(data.frames.size() > 0, "%s/%s 帧数非空" % [id, move_id])
			if clips.has(move_id):
				var frames: int = clips[move_id].rects.size()
				var overflow := 0
				for frame in data.frames:
					if int(frame.sprite) < 0 or int(frame.sprite) >= frames:
						overflow += 1
				check(overflow == 0, "%s/%s 帧 sprite 在 %d 帧内" % [id, move_id, frames])
		for move_id in local:
			check(definition.moves.has(move_id), "%s/%s 本地招式已加载" % [id, move_id])
			var local_json := "res://content/fighters/%s/moves/%s.json" % [id, move_id]
			check(required_moves.has(move_id) or FileAccess.file_exists(local_json),
				"%s/%s 属通用招式清单或有本地招式文件" % [id, move_id])
		for clip_id in clips:
			if required_moves.has(clip_id):
				continue
			if local.has(clip_id) or transform_clips.has(clip_id):
				continue
			check(definition.state_frames.has(clip_id), "%s/%s 状态帧已登记" % [id, clip_id])
		for move_id in definition.moves:
			var path := "res://content/fighters/%s/moves/%s.json" % [id, move_id]
			if FileAccess.file_exists(path):
				continue
			check(not clips.has(move_id) or not required_moves.has(move_id),
				"%s/%s 无本地招式文件" % [id, move_id])
		# 运行时状态键缺 clip 时 _animation 返回空字典，人物会停在上一帧；
		# 这里只登记缺口供排期，不当作美术通过。
		var missing_states: Array = []
		for key in RUNTIME_STATE_KEYS:
			if not clips.has(key):
				missing_states.append(key)
		if not missing_states.is_empty():
			print("  %s 缺运行时状态 clip(%d): %s" % [id, missing_states.size(), ", ".join(missing_states)])
	check_zoffy_i_ranged_hit()
	print("ROSTER_DATA_INTEGRITY " + ("PASS" if failures.is_empty() else str(failures)))
	print("  checked " + str(fighters.size()) + " fighters / " + str(required_moves.size()) + " required moves")
	quit(0 if failures.is_empty() else 1)

func check_i_ranged_contract() -> void:
	var requested_fighters: Array[String] = []
	var want_templates := false
	for argument in OS.get_cmdline_user_args():
		if argument == "--templates":
			want_templates = true
		elif argument.begins_with("--fighter="):
			for part in argument.trim_prefix("--fighter=").split(",", false):
				var entry_id := part.strip_edges()
				if not entry_id.is_empty() and entry_id not in requested_fighters:
					requested_fighters.append(entry_id)
	var filtered := not requested_fighters.is_empty() or want_templates
	var effects: Dictionary = UfeContentDatabase.read_json("res://content/presentation/phase3_projectiles.json")
	var target_fighters: Array[String] = []
	if not filtered:
		for candidate_id: String in DirAccess.get_directories_at("res://content/fighters"):
			var candidate_path := "res://content/fighters/%s/definition.json" % candidate_id
			if not FileAccess.file_exists(candidate_path):continue
			var data: Dictionary = UfeContentDatabase.read_json(candidate_path)
			if not bool(data.get("playable", true)) and not bool(data.get("pilot_playable", false)):continue
			target_fighters.append(candidate_id)
	else:
		for requested_id in requested_fighters:
			var requested_path := "res://content/fighters/%s/definition.json" % requested_id
			check(FileAccess.file_exists(requested_path), "fighter/" + requested_id + " 角色定义不存在")
			if FileAccess.file_exists(requested_path):target_fighters.append(requested_id)
	var checked_fighters: Array[String] = []
	var fighter_moves := 0
	for fighter_id in target_fighters:
		var definition := UfeContentDatabase.fighter(fighter_id, true)
		checked_fighters.append(fighter_id)
		fighter_moves += check_i_ranged_table("fighter/" + fighter_id, definition.command_table, definition.moves, effects, fighter_id)
	var checked_templates: Array[String] = []
	var template_moves := 0
	if not filtered or want_templates:
		for template_id: String in DirAccess.get_directories_at("res://content/templates"):
			if not FileAccess.file_exists("res://content/templates/%s/command_table.json" % template_id):continue
			checked_templates.append(template_id)
			var table := UfeContentDatabase.template_commands(template_id)
			var paths := UfeContentDatabase.template_moves(template_id)
			var moves: Dictionary = {}
			for entry in table:
				var move_id := str(entry.move)
				if (int(entry.buttons) & UfeInputFrame.RANGED) == 0 or moves.has(move_id):continue
				if paths.has(move_id) and FileAccess.file_exists(str(paths[move_id])):
					moves[move_id] = UfeContentDatabase.read_json(str(paths[move_id]))
			template_moves += check_i_ranged_table("template/" + template_id, table, moves, effects)
	if not filtered or not requested_fighters.is_empty():
		check(not checked_fighters.is_empty(), "I远程契约必须覆盖开放角色")
	if not filtered or want_templates:
		check(not checked_templates.is_empty(), "I远程契约必须覆盖模板")
	check_i_ranged_negative_cases(effects)
	if not filtered or "zoffy" in checked_fighters:
		check_zoffy_i_ranged_hit()
	print("I_RANGED_CONTRACT " + JSON.stringify({"fighters": checked_fighters, "fighter_moves": fighter_moves, "templates": checked_templates, "template_moves": template_moves, "failures": failures}))

func check_i_ranged_table(scope: String, table: Array, moves: Dictionary, effects: Dictionary, fighter_id: String = "") -> int:
	var seen: Dictionary = {}
	for entry in table:
		if (int(entry.buttons) & UfeInputFrame.RANGED) == 0:continue
		var move_id := str(entry.move)
		if seen.has(move_id):continue
		seen[move_id] = true
		var label := "%s/%s" % [scope, move_id]
		check(moves.has(move_id), label + " I绑定没有实际招式")
		if not moves.has(move_id):continue
		var move: Dictionary = moves[move_id]
		var issues := i_ranged_move_issues(move, effects)
		for issue in issues:check(false, label + " " + issue)
		if not fighter_id.is_empty() and issues.is_empty():
			var pure_guard: bool = str(move.get("kind", "")) == "guard" and move.frames.any(func(frame): return str(frame.get("projectile_guard", "")) in ["block", "reflect"])
			var defensive: bool = pure_guard or move.frames.any(func(frame): return not frame.get("counter_shot", {}).is_empty() or frame.get("shots", []).any(func(shot): return bool(shot.get("wall", false))))
			if defensive:check_i_ranged_defense(fighter_id, move_id, table)
	check(not seen.is_empty(), scope + " 不能以空I命令集合通过")
	return seen.size()

func i_ranged_move_issues(move: Dictionary, effects: Dictionary) -> Array[String]:
	var issues: Array[String] = []
	if not UfeMoveData.validate(move):
		issues.append("基础招式协议无效")
		return issues
	if str(move.get("kind", "")) not in ["projectile", "guard"]:
		issues.append("kind不是远程或远程防护：" + str(move.get("kind", "")))
	var hit_ticks: Array[int] = []
	var target_ticks: Array[int] = []
	var emissions := 0
	var absorb_available := false
	for tick in range(move.frames.size()):
		var frame: Dictionary = move.frames[tick]
		if not frame.hitboxes.is_empty():hit_ticks.append(tick)
		if not frame.get("target", {}).is_empty():target_ticks.append(tick)
		for shot in frame.get("shots", []):
			if i_ranged_shot_valid(shot, tick, move.frames.size(), effects):emissions += 1
			elif not bool(shot.get("no_hit", false)):issues.append("shots[%d]不能产生可交互远程" % tick)
		var counter: Dictionary = frame.get("counter_shot", {})
		if not counter.is_empty():
			if absorb_available and i_ranged_shot_valid(counter, tick, move.frames.size(), effects):emissions += 1
			else:issues.append("counter_shot[%d]没有在前有效吸收窗口或真实回射" % tick)
		var guard_mode := str(frame.get("projectile_guard", ""))
		if guard_mode == "absorb" and UfeMoveData.valid_guard_box(frame.get("guard_box", [])):
			absorb_available = true
		elif str(move.get("kind", "")) == "guard" and guard_mode in ["block", "reflect"] and UfeMoveData.valid_guard_box(frame.get("guard_box", [])):
			emissions += 1
	if not hit_ticks.is_empty():issues.append("近战hitboxes必须为空，现用tick=" + str(hit_ticks))
	if not target_ticks.is_empty():issues.append("不得保留贴身投技target，现用tick=" + str(target_ticks))
	if emissions == 0:issues.append("缺少显式可交互shots/counter_shot/wall，kind或纯表现不能代替发射")
	return issues

func i_ranged_shot_valid(shot: Dictionary, tick: int, frame_count: int, effects: Dictionary) -> bool:
	if shot.is_empty() or bool(shot.get("no_hit", false)) or not UfeMoveData.valid_projectile(shot, frame_count):return false
	if not UfeMoveData.explicit_weapon_point(shot.get("spawn", null), true) or not UfeMoveData.valid_guard_box(shot.get("box", null)):return false
	var pose_clock := str(shot.get("tick_clock", "")) == "pose"
	if int(shot.get("life", 0)) < (1 if pose_clock else 2):return false
	if bool(shot.get("beam", false)) and ((not pose_clock and tick >= frame_count - 1) or int(shot.get("length", 260)) <= 0):return false
	if pose_clock and tick == 0:return false
	var clip: Dictionary = effects.get(str(shot.get("effect", "")), {})
	if not FileAccess.file_exists(str(clip.get("texture", ""))):return false
	var moving := int(shot.get("speed", 8)) != 0 or int(shot.get("vy", 0)) != 0
	var path: Array = shot.get("integer_path", [])
	if not path.is_empty():moving = path.any(func(point): return point is Array and point.size() == 2 and (int(point[0]) != 0 or int(point[1]) != 0))
	var expanding: bool = not shot.get("frame_boxes", []).is_empty() or not shot.get("frame_hitboxes", []).is_empty()
	return moving or expanding or bool(shot.get("beam", false)) or bool(shot.get("wall", false))

func check_i_ranged_negative_cases(effects: Dictionary) -> void:
	var source: Dictionary = UfeContentDatabase.read_json("res://content/fighters/zoffy/moves/pulse.json")
	check(i_ranged_move_issues(source, effects).is_empty(), "I远程门正例：已装显式掌弹")
	var shot: Dictionary = {}
	var shot_tick := -1
	for tick in range(source.frames.size()):
		if not source.frames[tick].get("shots", []).is_empty():
			shot = source.frames[tick].shots[0].duplicate(true)
			shot_tick = tick
			break
	check(shot_tick >= 0, "I远程门夹具必须有真实shots")
	if shot_tick < 0:return
	for mutation in ["kind_only", "legacy_only", "melee", "throw", "no_hit", "expired", "missing_effect", "counter_without_absorb", "guard_without_box"]:
		var changed := source.duplicate(true)
		if mutation in ["kind_only", "legacy_only", "counter_without_absorb", "guard_without_box"]:
			for frame in changed.frames:frame.erase("shots")
		if mutation == "legacy_only":changed.projectile = shot.duplicate(true)
		elif mutation == "melee":changed.frames[shot_tick].hitboxes = [[20, 60, 20, 20]]
		elif mutation == "throw":changed.kind = "throw"
		elif mutation == "no_hit":changed.frames[shot_tick].shots[0].no_hit = true
		elif mutation == "expired":changed.frames[shot_tick].shots[0].life = 0
		elif mutation == "missing_effect":changed.frames[shot_tick].shots[0].effect = "__missing_i_ranged_effect__"
		elif mutation == "counter_without_absorb":changed.frames[shot_tick].counter_shot = shot.duplicate(true)
		elif mutation == "guard_without_box":changed.kind = "guard"
		check(not i_ranged_move_issues(changed, effects).is_empty(), "I远程门必须拒绝反例：" + mutation)

func i_ranged_ground_input(table: Array, move_id: String, facing: int) -> UfeInputFrame:
	for entry in table:
		if str(entry.move) != move_id or (int(entry.buttons) & UfeInputFrame.RANGED) == 0 or "idle" not in entry.states:continue
		var direction := int(entry.directions[0])
		if direction == 0:direction = 5
		return UfeInputFrame.make(((direction - 1) % 3 - 1) * facing, floori(float(direction - 1) / 3.0) - 1, int(entry.buttons))
	return null

func check_i_ranged_defense(fighter_id: String, move_id: String, table: Array) -> void:
	for facing in [1, -1]:
		var command := i_ranged_ground_input(table, move_id, facing)
		var label := "%s/%s/%d/远程防护" % [fighter_id, move_id, facing]
		check(command != null, label + " 必须有可达的真实地面I输入")
		if command == null:continue
		for incoming in [false, true]:
			var sim := UfeContentDatabase.match_for(fighter_id, "ultraman", true)
			var actor := sim.fighters[0]
			var opponent := sim.fighters[1]
			actor.x = 640 - facing * 140
			opponent.x = actor.x + facing * 280
			actor.facing = facing
			opponent.facing = -facing
			actor.stats.energy = 3000
			var move: Dictionary = actor.definition.moves[move_id]
			var has_counter: bool = move.frames.any(func(frame): return not frame.get("counter_shot", {}).is_empty())
			var has_wall: bool = move.frames.any(func(frame): return frame.get("shots", []).any(func(shot): return bool(shot.get("wall", false))))
			var has_reflect: bool = move.frames.any(func(frame): return str(frame.get("projectile_guard", "")) == "reflect")
			var defense_mode := "counter" if has_counter else ("wall" if has_wall else ("reflect" if has_reflect else "block"))
			var started := false
			var injected := false
			var intercepted := 0
			var absorbed := 0
			var returned := 0
			var blocked := 0
			var reflected := 0
			var remote_hits := 0
			for tick in range(240):
				if incoming and not injected and actor.move_id == move_id:
					var point: Variant = null
					if defense_mode == "counter" and str(actor.frame().get("projectile_guard", "")) == "absorb":
						point = UfeHitResolver.world_box(actor, actor.frame().guard_box).get_center()
					elif defense_mode in ["reflect", "block"] and str(actor.frame().get("projectile_guard", "")) == defense_mode:
						point = UfeHitResolver.world_box(actor, actor.frame().guard_box).get_center()
					elif defense_mode == "wall":
						for projectile in sim.projectiles:
							if int(projectile.owner) != 0 or str(projectile.move) != move_id or not bool(projectile.get("wall", false)):continue
							var boxes := UfeProjectileResolver.world_hitboxes(projectile)
							if not boxes.is_empty():
								var wall_box: Rect2i = boxes[0]
								point = Vector2i(wall_box.end.x - 2 if facing > 0 else wall_box.position.x + 1, wall_box.get_center().y)
					if point != null:
						UfeProjectileResolver.spawn(sim, 1, {"effect": "pulse", "spawn": [(int(point.x) - opponent.x) * opponent.facing, int(point.y)], "speed": 0, "life": 12, "box": [-1, -1, 2, 2]}, "pulse")
						injected = true
				sim.step([command if tick == 0 else UfeInputFrame.make(), UfeInputFrame.make()])
				started = started or actor.move_id == move_id
				for event in sim.events:
					if int(event.get("player", -1)) != 0 or str(event.get("move", "")) != move_id:continue
					if event.kind == "wall_intercept":intercepted += 1
					if event.kind == "projectile_absorb":absorbed += 1
					if event.kind == "absorb_counter":returned += 1
					if event.kind == "projectile_block":blocked += 1
					if event.kind == "projectile_reflect":reflected += 1
					if event.kind in ["hit", "block"]:
						check(bool(event.get("projectile", false)), label + " 防护不能偷偷结算近战")
						if event.kind == "hit" and bool(event.get("projectile", false)):remote_hits += 1
			check(started and actor.stats.hp == actor.definition.max_health, label + " 真实输入进入防护且未被来弹打中")
			if not incoming:
				check(returned == 0 and remote_hits == 0 and opponent.stats.hp == opponent.definition.max_health, label + " 无来弹不得凭空反击")
			elif defense_mode == "counter":
				check(injected and absorbed == 1 and returned == 1 and remote_hits == 1 and opponent.stats.hp < opponent.definition.max_health, label + " 吸收一次后回射并命中280px对手")
			elif defense_mode == "reflect":
				check(injected and reflected == 1 and remote_hits == 0 and opponent.stats.hp == opponent.definition.max_health, label + " 实际光壁反射一次来弹且不近战伤人")
			elif defense_mode == "block":
				check(injected and blocked == 1 and remote_hits == 0 and opponent.stats.hp == opponent.definition.max_health, label + " 实际光壁阻挡一次来弹且不伤人")
			else:
				check(injected and intercepted == 1 and remote_hits == 0 and opponent.stats.hp == opponent.definition.max_health, label + " 实际光壁仅拦截一次来弹且不伤人")

func check_zoffy_i_ranged_hit() -> void:
	var results: Dictionary = {}
	var effects: Dictionary = UfeContentDatabase.read_json("res://content/presentation/phase3_projectiles.json")
	for facing in [1, -1]:
		var sim := UfeContentDatabase.match_for("zoffy", "ultraman", true)
		var actor := sim.fighters[0]
		var victim := sim.fighters[1]
		actor.x = 640 - facing * 140
		victim.x = actor.x + facing * 280
		actor.facing = facing
		victim.facing = -facing
		actor.stats.energy = 3000
		var starts := 0
		var emitted := false
		var separated := false
		var hits := 0
		var label := "zoffy/motion_236/%d/280px" % facing
		check(i_ranged_move_issues(actor.definition.moves.motion_236, effects).is_empty(), label + " 必须保持无近战框的显式远程协议")
		for tick in range(180):
			var input := UfeInputFrame.make(facing, 1, UfeInputFrame.RANGED) if tick == 0 else UfeInputFrame.make()
			var previous_move := actor.move_id
			sim.step([input, UfeInputFrame.make()])
			if actor.move_id == "motion_236" and previous_move != actor.move_id:starts += 1
			for projectile in sim.projectiles:
				if int(projectile.owner) != 0 or str(projectile.move) != "motion_236":continue
				emitted = true
				check(int(projectile.facing) == facing, label + " 实际弹体朝向与输入一致")
				for box in UfeProjectileResolver.world_hitboxes(projectile):
					var far_x: int = box.end.x - actor.x if facing > 0 else actor.x - box.position.x
					separated = separated or far_x >= 160
			for event in sim.events:
				if int(event.get("player", -1)) != 0 or str(event.get("move", "")) != "motion_236" or event.kind not in ["hit", "block"]:continue
				check(bool(event.get("projectile", false)), label + " 禁止实体打击替代远程接触")
				check(facing * (int(event.get("x", actor.x)) - actor.x) >= 160, label + " 命中点仍在人物前方远处")
				if event.kind == "hit" and bool(event.get("projectile", false)):hits += 1
		var damage := victim.definition.max_health - victim.stats.hp
		check(starts == 1 and emitted and separated and hits == 1 and damage > 0, label + " 真实I+前上只启动一次远程并命中分离对手")
		results[facing] = {"hits": hits, "damage": damage}
	check(results[1] == results[-1], "zoffy/motion_236 双朝向远程命中与伤害一致")

func check_air_runtime(id: String, definition: UfeFighterDefinition, manifest: Dictionary) -> void:
	var clips: Dictionary = manifest.clips
	var pairs := {"vertical": "vertical_jump", "diagonal": "flip_forward", "backward": "flip_back", "chase": "chase_takeoff"}
	var view := UfeSideView.new()
	for kind in pairs:
		var alias: String = str(kind) + "_air"
		var clip_key: String = pairs[kind]
		var rows: Array = definition.state_frames.get(alias, [])
		var source: Array = definition.state_frames.get(clip_key, [])
		var clip: Dictionary = clips.get(clip_key, {})
		check(not rows.is_empty() and not source.is_empty() and not clip.is_empty(), "%s/%s 本人空中轨迹与源姿势存在" % [id, alias])
		if rows.is_empty() or source.is_empty() or clip.is_empty():continue
		if kind != "chase":check(rows.size() == definition.jump_speed * 2, "%s/%s 保持完整普通跳跃周期" % [id, alias])
		var facing_samples: Array = []
		for player in range(2):
			var sim := UfeContentDatabase.match_for(id, id, true)
			var actor := sim.fighters[player]
			if kind == "chase":
				actor.enter("air")
				actor.motion.jump_kind = "chase"
				actor.vy = 18
			var seen: Dictionary = {}
			var samples: Array = []
			var last_air_age := -1
			var last_air_sprite := -1
			var landed := false
			for tick in range(80):
				var inputs: Array = [UfeInputFrame.make(), UfeInputFrame.make()]
				if tick == 0 and kind != "chase":
					var direction: int = 1 if kind == "diagonal" else -1 if kind == "backward" else 0
					inputs[player] = UfeInputFrame.make(direction * actor.facing, 0, UfeInputFrame.JUMP)
				sim.step(inputs)
				if actor.state == "air":
					var frame := actor.frame()
					var shown := view._animation(actor, manifest)
					var age := actor.definition.jump_speed - actor.vy
					var sprite := int(frame.get("sprite", -1))
					check(int(shown.get("index", -1)) == sprite - int(clip.get("simulation_sprite_offset", 0)), "%s/%s/%d/%d 双向显示帧与受击姿势一致" % [id, alias, player, tick])
					check(source.any(func(pose): return int(pose.sprite) == sprite and pose.hurtboxes == frame.hurtboxes), "%s/%s/%d/%d 复用本人同姿势受击框" % [id, alias, player, tick])
					if kind == "chase":
						check(age < rows.size(), "%s/%s/%d/%d 追击轨迹覆盖实际下降索引" % [id, alias, player, tick])
						check(sprite == int(source[-1].sprite), "%s/%s 保持本人追击末姿势" % [id, alias])
					seen[sprite] = true
					samples.append([age, sprite, frame.hurtboxes])
					last_air_age = age
					last_air_sprite = sprite
				elif actor.state == "land":
					landed = true
					break
			check(landed and not samples.is_empty(), "%s/%s/%d 从实际飞行落地" % [id, alias, player])
			check(last_air_sprite == int(source[-1].sprite), "%s/%s/%d 落地前最后tick使用末姿势" % [id, alias, player])
			if kind != "chase":
				check(last_air_age == definition.jump_speed * 2, "%s/%s/%d 不改变普通跳跃物理时长" % [id, alias, player])
				check(seen.size() == clip.rects.size(), "%s/%s/%d 整条本人空中图均可达" % [id, alias, player])
			facing_samples.append(samples)
		check(facing_samples[0] == facing_samples[1], "%s/%s 原生左右朝向共用相同姿势与受击框" % [id, alias])
	view.free()

# 佐菲连贯性契约：计时表按 tick 展开，受投表仍按姿势索引；不作美术验收。
func zoffy_clip_sprites(clip: Dictionary, offset: int = 0) -> Array[int]:
	var result: Array[int] = []
	var durations: Array = clip.get("ticks", [])
	for sprite in range(durations.size()):
		for _tick in range(int(durations[sprite])):
			result.append(sprite + offset)
	return result

func check_zoffy_data(definition: UfeFighterDefinition, clips: Dictionary) -> void:
	var dash_sprites: Array[int] = []
	var dash_sizes := [2, 4, 3]
	var dash_offset := 0
	for part in range(3):
		var key: String = ["dash_start", "dash", "dash_stop"][part]
		var clip: Dictionary = clips.get(key, {})
		check(clip.get("rects", []).size() == dash_sizes[part], "zoffy/%s 九图冲刺分段" % key)
		check(not bool(clip.get("loop", true)), "zoffy/%s 冲刺分段不循环" % key)
		check(int(clip.get("simulation_sprite_offset", -1)) == dash_offset, "zoffy/%s 模拟全局 sprite 偏移" % key)
		for duration in clip.get("ticks", []):
			check(int(duration) >= 2 and int(duration) <= 4, "zoffy/%s 每格 2..4 tick" % key)
		dash_sprites.append_array(zoffy_clip_sprites(clip, dash_offset))
		dash_offset += int(dash_sizes[part])
	check(dash_sprites.size() == 22, "zoffy/dash 三段总长仍为 22 tick")
	for key in definition.state_frames:
		if not clips.has(key): continue
		var rows: Array = definition.state_frames[key]
		var clip: Dictionary = clips[key]
		check(clip.get("ticks", []).size() == clip.rects.size(), "zoffy/%s 图片与时长一一对应" % key)
		for duration in clip.get("ticks", []):
			check(int(duration) > 0, "zoffy/%s 每张图时长为正" % key)
		var actual: Array[int] = []
		for row in rows: actual.append(int(row.get("sprite", -1)))
		if str(key) == "grabbed" or str(key).begins_with("thrown_"):
			check(rows.size() == clip.rects.size(), "zoffy/%s 每姿势一行，不按 ticks 扩展" % key)
			for index in range(rows.size()):
				check(int(rows[index].get("sprite", -1)) == index, "zoffy/%s 保留姿势编号 %d" % [key, index])
				var points: Dictionary = rows[index].get("grab_points", {})
				check(points.has("waist"), "zoffy/%s/%d 有旧式 hold 腰抓点" % [key, index])
				for point in points:
					check(UfeThrowResolver.HoldPoints.point_valid(points[point]), "zoffy/%s/%d/%s 抓点为合法整数坐标" % [key, index, point])
			continue
		var expected := dash_sprites if str(key) == "dash" else zoffy_clip_sprites(clip, int(clip.get("simulation_sprite_offset", 0)))
		check(actual == expected and not expected.is_empty(), "zoffy/%s sprite 逐 tick 展开等于 clip.ticks" % key)
	check(definition.state_frames.get("idle", []).size() == 60, "zoffy/idle 完整周期为 60 tick 而不是 6 tick")
	# 这里只覆盖普通跳跃；chase_takeoff/追击空中不使用此轨迹协议。
	for pair in [["vertical_air", "vertical_jump"], ["diagonal_air", "flip_forward"], ["backward_air", "flip_back"]]:
		var clip: Dictionary = clips.get(pair[1], {})
		check(bool(clip.get("trajectory_driven", false)), "zoffy/%s 按轨迹驱动" % pair[1])
		check(zoffy_clip_sprites(clip).size() == 32, "zoffy/%s 普通跳跃总长 32 tick" % pair[1])
		var trajectory: Array = definition.state_frames.get(pair[0], [])
		check(trajectory.size() == 32 and trajectory == definition.state_frames.get(pair[1], []), "zoffy/%s 轨迹表与跳跃姿势及受击框一致" % pair[0])
	check_zoffy_normals(definition, clips)
	check_zoffy_skills_and_supers(definition)

func check_zoffy_normals(definition: UfeFighterDefinition, clips: Dictionary) -> void:
	# 2026-11-23 多键多路线连段重制：锁住轻一至轻五、重击一至三段、下劈踢、升击、突进、扫腿时长、有效窗、伤害、取消分支与逐 tick 图索引。
	var cancel_windows := {
		"light1": [10, 18, ["light2", "heavy", "launcher", "spin_heavy", "axe_kick", "crouch_light", "sweep", "slide", "tackle", "throw_forward", "throw_back", "jump"]],
		"light2": [10, 18, ["light3", "heavy", "launcher", "spin_heavy", "axe_kick", "crouch_light", "sweep", "slide", "tackle", "throw_forward", "throw_back", "jump"]],
		"light3": [11, 19, ["light4", "heavy", "launcher", "spin_heavy", "axe_kick", "crouch_light", "sweep", "slide", "crush", "tackle", "throw_forward", "throw_back"]],
		"light4": [10, 19, ["light5", "heavy", "launcher", "spin_heavy", "axe_kick", "crouch_light", "sweep", "slide", "crush", "tackle", "throw_forward", "throw_back"]],
		"heavy": [14, 23, ["heavy2", "light2", "launcher", "spin_heavy", "axe_kick", "crouch_light", "sweep", "slide", "crush", "tackle", "throw_forward", "throw_back", "jump"]],
		"heavy2": [8, 16, ["heavy3", "launcher", "axe_kick", "crouch_light", "sweep", "slide", "crush", "throw_forward", "throw_back", "jump"]],
		"axe_kick": [11, 20, ["heavy2", "light2", "launcher", "crouch_light", "sweep", "slide", "crush", "throw_forward", "throw_back", "jump"]],
		"tackle": [7, 19, ["heavy2", "light2", "launcher", "axe_kick", "crouch_light", "sweep", "slide", "crush", "throw_forward", "throw_back"]],
		"crouch_light": [6, 15, ["crouch_light2", "light2", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "slide", "crush", "tackle", "low_pulse", "throw_forward", "throw_back", "jump"]],
		"crouch_light2": [6, 16, ["light3", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "slide", "crush", "tackle", "low_pulse", "throw_forward", "throw_back", "jump"]],
		"sweep": [9, 22, ["slide", "low_pulse"]],
		"chase_light1": [5, 19, ["chase_light2", "chase_end", "air_crush", "dive", "air_pulse", "air_special"]],
		"chase_light2": [5, 14, ["chase_end", "air_crush", "dive", "air_pulse", "air_special"]],
	}
	for baseline in [
		["light1", 10, 3, 7, 65],
		["light2", 10, 3, 7, 65],
		["light3", 11, 3, 6, 70],
		["light4", 10, 3, 9, 75],
		["light5", 12, 4, 10, 95],
		["heavy", 14, 4, 10, 100],
		["heavy2", 8, 3, 9, 90],
		["heavy3", 10, 4, 10, 115],
		["axe_kick", 11, 4, 9, 95],
		["launcher", 7, 3, 13, 75],
		["tackle", 7, 6, 13, 100],
		["sweep", 9, 12, 7, 65],
	]:
		var key := str(baseline[0])
		var move: Dictionary = definition.moves[key]
		var clip: Dictionary = clips.get(key, {})
		var sprite_count: int = clip.get("rects", []).size()
		check(sprite_count > 1 and sprite_count <= 8, "zoffy/%s 使用 2..8 张真实图" % key)
		check(clip.get("ticks", []).size() == sprite_count, "zoffy/%s 图片与时长一一对应" % key)
		for duration in clip.get("ticks", []):
			check(int(duration) > 0, "zoffy/%s 每张攻击图均可达" % key)
		check([int(move.startup), int(move.active), int(move.recovery), int(move.damage)] == [int(baseline[1]), int(baseline[2]), int(baseline[3]), UfeFeelRules.scaled_damage(int(baseline[4]))], "zoffy/%s 帧数据与伤害" % key)
		check(move.frames.size() == int(baseline[1]) + int(baseline[2]) + int(baseline[3]), "zoffy/%s 总时长" % key)
		if key in ["light5", "heavy3", "sweep"]:
			check(bool(move.get("knockdown", false)), "zoffy/%s 为倒地收尾技" % key)
		if key == "axe_kick":
			check(str(move.get("level", "")) == "overhead", "zoffy/axe_kick 为 overhead 中上段判定")
		if key == "launcher":
			check(bool(move.get("launch", false)), "zoffy/launcher 为浮空起手技")
		var sprites: Array[int] = []
		for tick in range(move.frames.size()):
			var row: Dictionary = move.frames[tick]
			sprites.append(int(row.sprite))
			check((not row.hitboxes.is_empty()) == (tick >= int(baseline[1]) and tick < int(baseline[1]) + int(baseline[2])), "zoffy/%s/%d active 窗口" % [key, tick])
			var expected_cancel: Array = []
			if cancel_windows.has(key):
				var spec: Array = cancel_windows[key]
				if tick >= int(spec[0]) and tick <= int(spec[1]):
					expected_cancel = spec[2]
			var cancel: Array = row.cancel
			check(cancel.size() == expected_cancel.size() and expected_cancel.all(func(target: String) -> bool: return cancel.has(target)), "zoffy/%s/%d 取消列表完整" % [key, tick])
		check(sprites == zoffy_clip_sprites(clip), "zoffy/%s 招式 sprite 与真实图时长逐 tick 对应" % key)
	check_zoffy_five_hit_combo()
	check_zoffy_multi_combo_routes()
	check_zoffy_air_linkage_routes(definition)

func check_zoffy_five_hit_combo() -> void:
	var sim := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zoffy: UfeFighter = sim.fighters[0]
	var defender: UfeFighter = sim.fighters[1]
	zoffy.x = 500
	defender.x = 568
	zoffy.facing = 1
	defender.facing = -1
	var hits: Array[String] = []
	var sent := {"light1": false, "light2": false, "light3": false, "light4": false, "light5": false}
	var downed := false
	for tick in range(220):
		var btn := 0
		if tick == 0 and not sent["light1"]:
			btn = UfeInputFrame.LIGHT
			sent["light1"] = true
		elif zoffy.combat.confirmed and sim.hitstop == 0:
			var cur := zoffy.move_id
			var next_map := {"light1": "light2", "light2": "light3", "light3": "light4", "light4": "light5"}
			if next_map.has(cur) and not bool(sent[str(next_map[cur])]):
				btn = UfeInputFrame.LIGHT
				sent[str(next_map[cur])] = true
		sim.step([UfeInputFrame.make(0, 0, btn), UfeInputFrame.make()])
		for ev in sim.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				hits.append(str(ev.get("move", "")))
		if defender.state == "down":
			downed = true
	check(hits == ["light1", "light2", "light3", "light4", "light5"], "zoffy 五段轻连段实机全命中：" + str(hits))
	check(downed, "zoffy light5 收尾触发倒地 down 状态")
	# 验证 light5 命中后可按 P 取消接一级必杀 special
	var sim2 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z2: UfeFighter = sim2.fighters[0]
	var d2: UfeFighter = sim2.fighters[1]
	z2.x = 500
	d2.x = 568
	z2.facing = 1
	d2.facing = -1
	z2.stats.energy = 1000
	var s2 := {"light1": false, "light2": false, "light3": false, "light4": false, "light5": false, "special": false}
	var cancelled_to_special := false
	for tick in range(220):
		var btn := 0
		if tick == 0 and not s2["light1"]:
			btn = UfeInputFrame.LIGHT
			s2["light1"] = true
		elif z2.combat.confirmed and sim2.hitstop == 0:
			var cur := z2.move_id
			var next_map := {"light1": "light2", "light2": "light3", "light3": "light4", "light4": "light5"}
			if next_map.has(cur) and not bool(s2[str(next_map[cur])]):
				btn = UfeInputFrame.LIGHT
				s2[str(next_map[cur])] = true
			elif cur == "light5" and not s2["special"]:
				btn = UfeInputFrame.SPECIAL
				s2["special"] = true
		sim2.step([UfeInputFrame.make(0, 0, btn), UfeInputFrame.make()])
		if z2.move_id == "special":
			cancelled_to_special = true
	check(cancelled_to_special, "zoffy light5 命中可取消接 special 必杀")

func _run_zoffy_scripted_route(label: String, expected_hits: Array[String], start_input: Array, transitions: Dictionary, require_down: bool = false, start_energy: int = 0) -> void:
	var sim := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zoffy: UfeFighter = sim.fighters[0]
	var defender: UfeFighter = sim.fighters[1]
	zoffy.x = 500
	defender.x = 568
	zoffy.facing = 1
	defender.facing = -1
	zoffy.stats.energy = start_energy
	var hits: Array[String] = []
	var fired := {}
	var downed := false
	for tick in range(260):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(int(start_input[0]), int(start_input[1]), int(start_input[2]))
		elif not zoffy.move_id.is_empty() and zoffy.combat.confirmed and sim.hitstop == 0:
			var cur := zoffy.move_id
			if transitions.has(cur) and not bool(fired.get(cur, false)):
				var step_arr: Array = transitions[cur]
				inp = UfeInputFrame.make(int(step_arr[0]), int(step_arr[1]), int(step_arr[2]))
				fired[cur] = true
		sim.step([inp, UfeInputFrame.make()])
		for ev in sim.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				hits.append(str(ev.get("move", "")))
		if defender.state == "down":
			downed = true
	check(hits == expected_hits, "zoffy %s 全命中：%s (期望 %s)" % [label, str(hits), str(expected_hits)])
	if require_down:
		check(downed, "zoffy %s 触发倒地 down 状态" % label)

func check_zoffy_multi_combo_routes() -> void:
	# 2. K×3: heavy -> heavy2 -> heavy3（倒地）+ heavy3 接 special
	_run_zoffy_scripted_route(
		"K×3 重击三连",
		["heavy", "heavy2", "heavy3"],
		[0, 0, UfeInputFrame.HEAVY],
		{"heavy": [0, 0, UfeInputFrame.HEAVY], "heavy2": [0, 0, UfeInputFrame.HEAVY]},
		true
	)
	var sim_ks := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zk: UfeFighter = sim_ks.fighters[0]
	var dk: UfeFighter = sim_ks.fighters[1]
	zk.x = 500; dk.x = 568; zk.facing = 1; dk.facing = -1; zk.stats.energy = 1000
	var fk := {}
	var k_to_special := false
	for tick in range(260):
		var inp := UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY) if tick == 0 else UfeInputFrame.make()
		if tick > 0 and zk.combat.confirmed and sim_ks.hitstop == 0:
			if zk.move_id == "heavy" and not bool(fk.get("heavy", false)):
				inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); fk["heavy"] = true
			elif zk.move_id == "heavy2" and not bool(fk.get("heavy2", false)):
				inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); fk["heavy2"] = true
			elif zk.move_id == "heavy3" and not bool(fk.get("heavy3", false)):
				inp = UfeInputFrame.make(0, 0, UfeInputFrame.SPECIAL); fk["heavy3"] = true
		sim_ks.step([inp, UfeInputFrame.make()])
		if zk.move_id == "special":
			k_to_special = true
	check(k_to_special, "zoffy K×3 heavy3 命中可取消接 special 必杀")

	# 3. J→J→K→K→K: light1 -> light2 -> heavy -> heavy2 -> heavy3
	_run_zoffy_scripted_route(
		"J→J→K→K→K 轻转重五连",
		["light1", "light2", "heavy", "heavy2", "heavy3"],
		[0, 0, UfeInputFrame.LIGHT],
		{
			"light1": [0, 0, UfeInputFrame.LIGHT],
			"light2": [0, 0, UfeInputFrame.HEAVY],
			"heavy": [0, 0, UfeInputFrame.HEAVY],
			"heavy2": [0, 0, UfeInputFrame.HEAVY],
		},
		true
	)

	# 4. K→J→J→J→J: heavy -> light2 -> light3 -> light4 -> light5
	_run_zoffy_scripted_route(
		"K→J×4 重起手转轻五连",
		["heavy", "light2", "light3", "light4", "light5"],
		[0, 0, UfeInputFrame.HEAVY],
		{
			"heavy": [0, 0, UfeInputFrame.LIGHT],
			"light2": [0, 0, UfeInputFrame.LIGHT],
			"light3": [0, 0, UfeInputFrame.LIGHT],
			"light4": [0, 0, UfeInputFrame.LIGHT],
		},
		true
	)

	# 5. J→W+K→K→K: light1 -> axe_kick -> heavy2 -> heavy3
	_run_zoffy_scripted_route(
		"J→W+K→K→K 下劈踢衔接重击",
		["light1", "axe_kick", "heavy2", "heavy3"],
		[0, 0, UfeInputFrame.LIGHT],
		{
			"light1": [0, 1, UfeInputFrame.HEAVY],
			"axe_kick": [0, 0, UfeInputFrame.HEAVY],
			"heavy2": [0, 0, UfeInputFrame.HEAVY],
		},
		true
	)

	# 6. →+O→K→K: tackle -> heavy2 -> heavy3
	_run_zoffy_scripted_route(
		"→+O→K→K 突进肩撞连段",
		["tackle", "heavy2", "heavy3"],
		[1, 0, UfeInputFrame.CRUSH],
		{
			"tackle": [0, 0, UfeInputFrame.HEAVY],
			"heavy2": [0, 0, UfeInputFrame.HEAVY],
		},
		true
	)

	# 7. ←+K→K→K: spin_heavy -> heavy2 -> heavy3
	_run_zoffy_scripted_route(
		"←+K→K→K 回旋肘起手连段",
		["spin_heavy", "heavy2", "heavy3"],
		[-1, 0, UfeInputFrame.HEAVY],
		{
			"spin_heavy": [0, 0, UfeInputFrame.HEAVY],
			"heavy2": [0, 0, UfeInputFrame.HEAVY],
		},
		true
	)

	# 8. S+J→J→K: crouch_light -> crouch_light2 -> sweep
	var sim_low := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zl: UfeFighter = sim_low.fighters[0]
	var dl: UfeFighter = sim_low.fighters[1]
	zl.x = 500; dl.x = 568; zl.facing = 1; dl.facing = -1
	var low_hits: Array[String] = []
	var fl := {}
	var low_downed := false
	for tick in range(200):
		var inp := UfeInputFrame.make(0, -1, 0)
		if tick == 2:
			inp = UfeInputFrame.make(0, -1, UfeInputFrame.LIGHT)
		elif zl.combat.confirmed and sim_low.hitstop == 0:
			if zl.move_id == "crouch_light" and not bool(fl.get("cl1", false)):
				inp = UfeInputFrame.make(0, -1, UfeInputFrame.LIGHT); fl["cl1"] = true
			elif zl.move_id == "crouch_light2" and not bool(fl.get("cl2", false)):
				inp = UfeInputFrame.make(0, -1, UfeInputFrame.HEAVY); fl["cl2"] = true
		sim_low.step([inp, UfeInputFrame.make()])
		for ev in sim_low.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				low_hits.append(str(ev.get("move", "")))
		if dl.state == "down":
			low_downed = true
	check(low_hits == ["crouch_light", "crouch_light2", "sweep"], "zoffy S+J→J→K 下段三连全命中：" + str(low_hits))
	check(low_downed, "zoffy sweep 触发倒地 down 状态")

	# 9. →+K→Space→J→J→K: launcher -> chase_light1 -> chase_light2 -> chase_end
	var sim_air := UfeContentDatabase.match_for("zoffy", "ultraman")
	var za: UfeFighter = sim_air.fighters[0]
	var da: UfeFighter = sim_air.fighters[1]
	za.x = 500; da.x = 568; za.facing = 1; da.facing = -1
	var air_hits: Array[String] = []
	var fa := {}
	for tick in range(240):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.HEAVY)
		elif za.move_id == "launcher" and za.combat.confirmed and za.motion.chase_window > 0 and sim_air.hitstop == 0 and not bool(fa.get("jump", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.JUMP); fa["jump"] = true
		elif za.state == "air" and za.motion.jump_kind == "chase" and za.move_id.is_empty() and not bool(fa.get("c1", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); fa["c1"] = true
		elif za.move_id == "chase_light1" and za.combat.confirmed and sim_air.hitstop == 0 and not bool(fa.get("c2", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); fa["c2"] = true
		elif za.move_id == "chase_light2" and za.combat.confirmed and sim_air.hitstop == 0 and not bool(fa.get("end", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); fa["end"] = true
		sim_air.step([inp, UfeInputFrame.make()])
		for ev in sim_air.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				air_hits.append(str(ev.get("move", "")))
	check(air_hits == ["launcher", "chase_light1", "chase_light2", "chase_end"], "zoffy →+K→Space→J→J→K 浮空追击全命中：" + str(air_hits))

	# 10. S+J→S+J→S+O: crouch_light -> crouch_light2 -> slide
	var _run_crouch_seq := func(label: String, expected_hits: Array, transitions: Dictionary, require_down: bool = false, check_thrown: bool = false) -> void:
		var s := UfeContentDatabase.match_for("zoffy", "ultraman")
		var z: UfeFighter = s.fighters[0]
		var d: UfeFighter = s.fighters[1]
		z.x = 500; d.x = 568; z.facing = 1; d.facing = -1
		var got_hits: Array = []
		var sent := {}
		var downed := false
		var captured := false
		for tick in range(240):
			var inp := UfeInputFrame.make(0, -1, 0) if tick < 3 else UfeInputFrame.make()
			if tick == 2:
				inp = UfeInputFrame.make(0, -1, UfeInputFrame.LIGHT)
			elif not z.move_id.is_empty() and z.combat.confirmed and s.hitstop == 0:
				var cur := z.move_id
				if transitions.has(cur) and not bool(sent.get(cur, false)):
					var arr: Array = transitions[cur]
					inp = UfeInputFrame.make(int(arr[0]), int(arr[1]), int(arr[2]))
					sent[cur] = true
			s.step([inp, UfeInputFrame.make()])
			for ev in s.events:
				if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
					got_hits.append(str(ev.get("move", "")))
			if d.state == "down":
				downed = true
			if d.state == "thrown":
				captured = true
		check(got_hits == expected_hits, "zoffy %s 全命中：%s (期望 %s)" % [label, str(got_hits), str(expected_hits)])
		if require_down:
			check(downed, "zoffy %s 触发倒地 down 状态" % label)
		if check_thrown:
			check(captured, "zoffy %s 成功捕获对手进入 thrown 状态" % label)

	_run_crouch_seq.call("S+J→S+J→S+O 蹲轻二段接滑铲", ["crouch_light", "crouch_light2", "slide"], {
		"crouch_light": [0, -1, UfeInputFrame.LIGHT],
		"crouch_light2": [0, -1, UfeInputFrame.CRUSH],
	}, true)

	# 11. S+J→J→J→J→J: crouch_light -> light2 -> light3 -> light4 -> light5
	_run_crouch_seq.call("S+J→J×4 蹲轻转站立轻五连", ["crouch_light", "light2", "light3", "light4", "light5"], {
		"crouch_light": [0, 0, UfeInputFrame.LIGHT],
		"light2": [0, 0, UfeInputFrame.LIGHT],
		"light3": [0, 0, UfeInputFrame.LIGHT],
		"light4": [0, 0, UfeInputFrame.LIGHT],
	}, true)

	# 12. S+J→K→K→K: crouch_light -> heavy -> heavy2 -> heavy3
	_run_crouch_seq.call("S+J→K×3 蹲轻转站立重三连", ["crouch_light", "heavy", "heavy2", "heavy3"], {
		"crouch_light": [0, 0, UfeInputFrame.HEAVY],
		"heavy": [0, 0, UfeInputFrame.HEAVY],
		"heavy2": [0, 0, UfeInputFrame.HEAVY],
	}, true)

	# 13. J→S+J→S+J→S+K: light1 -> crouch_light -> crouch_light2 -> sweep
	_run_zoffy_scripted_route(
		"J→S+J×2→S+K 站轻转下蹲三连",
		["light1", "crouch_light", "crouch_light2", "sweep"],
		[0, 0, UfeInputFrame.LIGHT],
		{
			"light1": [0, -1, UfeInputFrame.LIGHT],
			"crouch_light": [0, -1, UfeInputFrame.LIGHT],
			"crouch_light2": [0, -1, UfeInputFrame.HEAVY],
		},
		true
	)

	# 14. J→K→L: light1 -> heavy -> throw_forward
	var sim_jkl := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zjkl: UfeFighter = sim_jkl.fighters[0]
	var djkl: UfeFighter = sim_jkl.fighters[1]
	zjkl.x = 500; djkl.x = 568; zjkl.facing = 1; djkl.facing = -1
	var jkl_hits: Array[String] = []
	var jkl_fired := {}
	var jkl_thrown := false
	for tick in range(220):
		var inp := UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT) if tick == 0 else UfeInputFrame.make()
		if tick > 0 and not zjkl.move_id.is_empty() and zjkl.combat.confirmed and sim_jkl.hitstop == 0:
			if zjkl.move_id == "light1" and not bool(jkl_fired.get("light1", false)):
				inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); jkl_fired["light1"] = true
			elif zjkl.move_id == "heavy" and not bool(jkl_fired.get("heavy", false)):
				inp = UfeInputFrame.make(0, 0, UfeInputFrame.THROW); jkl_fired["heavy"] = true
		sim_jkl.step([inp, UfeInputFrame.make()])
		for ev in sim_jkl.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				jkl_hits.append(str(ev.get("move", "")))
		if djkl.state == "thrown":
			jkl_thrown = true
	check(jkl_hits == ["light1", "heavy", "throw_forward"] and jkl_thrown, "zoffy J→K→L 连携抓投触发：%s thrown=%s" % [str(jkl_hits), str(jkl_thrown)])

	# 15. S+J→L: crouch_light -> throw_forward
	_run_crouch_seq.call("S+J→L 蹲轻接抓投", ["crouch_light", "throw_forward"], {
		"crouch_light": [0, 0, UfeInputFrame.THROW],
	}, true, true)

	# 16. S+L from crouch -> throw_forward
	var sim_cl := UfeContentDatabase.match_for("zoffy", "ultraman")
	var zcl: UfeFighter = sim_cl.fighters[0]
	var dcl: UfeFighter = sim_cl.fighters[1]
	zcl.x = 500; dcl.x = 568; zcl.facing = 1; dcl.facing = -1
	var cl_started := false
	var cl_thrown := false
	for tick in range(100):
		var inp := UfeInputFrame.make(0, -1, UfeInputFrame.THROW if tick == 2 else 0)
		sim_cl.step([inp, UfeInputFrame.make()])
		if zcl.move_id == "throw_forward": cl_started = true
		if dcl.state == "thrown": cl_thrown = true
	check(cl_started and cl_thrown, "zoffy 蹲姿 S+L 直接触发前投并抓取对手")

func check_zoffy_air_linkage_routes(definition: UfeFighterDefinition) -> void:
	for light_air in ["vertical_light", "diagonal_light"]:
		check(int(definition.moves[light_air].stamina_cost) == 0, "zoffy/%s 空中轻击体力消耗须为 0" % light_air)
	for air_id in ["air_crush", "dive", "vertical_light", "diagonal_light", "vertical_heavy", "diagonal_heavy", "chase_light1", "chase_light2", "chase_end", "air_throw", "air_pulse", "air_special"]:
		var m: Dictionary = definition.moves[air_id]
		check(bool(m.get("air_only", false)) and bool(m.get("air_allowed", false)), "zoffy/%s 声明 air_only+air_allowed" % air_id)

	# 1. D+Space -> J -> K -> O: diagonal_light -> diagonal_heavy -> air_crush
	var s1 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z1: UfeFighter = s1.fighters[0]; var d1: UfeFighter = s1.fighters[1]
	z1.x = 500; d1.x = 580; z1.facing = 1; d1.facing = -1
	var h1: Array[String] = []
	var f1 := {}
	var downed1 := false
	for tick in range(180):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.JUMP)
		elif z1.height > 0 and z1.state == "air" and z1.move_id.is_empty() and z1.state_tick >= 4 and not bool(f1.get("j", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f1["j"] = true
		elif z1.move_id == "diagonal_light" and z1.combat.confirmed and s1.hitstop == 0 and not bool(f1.get("k", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); f1["k"] = true
		elif z1.move_id == "diagonal_heavy" and z1.combat.confirmed and s1.hitstop == 0 and not bool(f1.get("o", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.CRUSH); f1["o"] = true
		s1.step([inp, UfeInputFrame.make()])
		for ev in s1.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h1.append(str(ev.get("move", "")))
		if d1.state == "down":
			downed1 = true
	check(h1 == ["diagonal_light", "diagonal_heavy", "air_crush"] and downed1, "zoffy D+Space→J→K→O 空中连段全命中并击倒：%s down=%s" % [str(h1), str(downed1)])

	# 2. Space -> O (air_crush FE3 horizontal flying kick)
	var s2 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z2: UfeFighter = s2.fighters[0]; var d2: UfeFighter = s2.fighters[1]
	z2.x = 480; d2.x = 585; z2.facing = 1; d2.facing = -1
	var start_x := 0
	var max_x := 0
	var h2: Array[String] = []
	var downed2 := false
	for tick in range(140):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.JUMP)
		elif tick == 4:
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.CRUSH)
		s2.step([inp, UfeInputFrame.make()])
		if z2.move_id == "air_crush":
			if start_x == 0: start_x = z2.x
			max_x = maxi(max_x, z2.x)
		for ev in s2.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h2.append(str(ev.get("move", "")))
		if d2.state == "down":
			downed2 = true
	var delta_x := max_x - start_x
	check(h2 == ["air_crush"] and downed2 and delta_x >= 45, "zoffy Space→O 空中飞踢横向突进(%dpx)命中并击倒：%s" % [delta_x, str(h2)])

	# 3. D+Space -> S+K (dive real diagonal dive kick)
	var s3 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z3: UfeFighter = s3.fighters[0]; var d3: UfeFighter = s3.fighters[1]
	z3.x = 480; d3.x = 585; z3.facing = 1; d3.facing = -1
	var min_vy := 999
	var h3: Array[String] = []
	for tick in range(140):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.JUMP)
		elif tick == 6:
			inp = UfeInputFrame.make(0, -1, UfeInputFrame.HEAVY)
		s3.step([inp, UfeInputFrame.make()])
		if z3.move_id == "dive":
			min_vy = mini(min_vy, z3.vy)
		for ev in s3.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h3.append(str(ev.get("move", "")))
	check(h3 == ["dive"] and min_vy <= -9, "zoffy D+Space→S+K 俯冲踢真实下冲(vy=%d)并命中：%s" % [min_vy, str(h3)])

	# 4. J -> D+Space -> J -> K -> O (Jump Cancel air combo)
	var s4 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z4: UfeFighter = s4.fighters[0]; var d4: UfeFighter = s4.fighters[1]
	z4.x = 500; d4.x = 562; z4.facing = 1; d4.facing = -1
	var h4: Array[String] = []
	var f4 := {}
	var jc_takeoff := false
	for tick in range(200):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT)
		elif z4.move_id == "light1" and z4.combat.confirmed and s4.hitstop == 0 and not bool(f4.get("jc", false)):
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.JUMP); f4["jc"] = true
		elif jc_takeoff and z4.height > 0 and z4.state == "air" and z4.move_id.is_empty() and not bool(f4.get("aj", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f4["aj"] = true
		elif z4.move_id == "diagonal_light" and z4.combat.confirmed and s4.hitstop == 0 and not bool(f4.get("ak", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); f4["ak"] = true
		elif z4.move_id == "diagonal_heavy" and z4.combat.confirmed and s4.hitstop == 0 and not bool(f4.get("ao", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.CRUSH); f4["ao"] = true
		s4.step([inp, UfeInputFrame.make()])
		if z4.state == "takeoff" and bool(f4.get("jc", false)):
			jc_takeoff = true
		for ev in s4.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h4.append(str(ev.get("move", "")))
	check(jc_takeoff and h4 == ["light1", "diagonal_light", "diagonal_heavy", "air_crush"], "zoffy J→D+Space→J→K→O 跳取消空连全命中：%s" % str(h4))

	# 5. J -> 6+K -> Space -> J -> J -> O (light -> launcher -> chase -> air_crush bounce)
	var s5 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z5: UfeFighter = s5.fighters[0]; var d5: UfeFighter = s5.fighters[1]
	z5.x = 500; d5.x = 562; z5.facing = 1; d5.facing = -1
	var h5: Array[String] = []
	var f5 := {}
	var bounced5 := false
	for tick in range(240):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT)
		elif z5.move_id == "light1" and z5.combat.confirmed and s5.hitstop == 0 and not bool(f5.get("la", false)):
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.HEAVY); f5["la"] = true
		elif z5.move_id == "launcher" and z5.combat.confirmed and z5.motion.chase_window > 0 and s5.hitstop == 0 and not bool(f5.get("ch", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.JUMP); f5["ch"] = true
		elif z5.state == "air" and z5.motion.jump_kind == "chase" and z5.move_id.is_empty() and not bool(f5.get("c1", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f5["c1"] = true
		elif z5.move_id == "chase_light1" and z5.combat.confirmed and s5.hitstop == 0 and not bool(f5.get("c2", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f5["c2"] = true
		elif z5.move_id == "chase_light2" and z5.combat.confirmed and s5.hitstop == 0 and not bool(f5.get("ao", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.CRUSH); f5["ao"] = true
		s5.step([inp, UfeInputFrame.make()])
		for ev in s5.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h5.append(str(ev.get("move", "")))
		if d5.state == "bounce":
			bounced5 = true
	check(bounced5 and h5 == ["light1", "launcher", "chase_light1", "chase_light2", "air_crush"], "zoffy J→6+K→Space→J→J→O 浮空追击飞踢弹地：%s bounce=%s" % [str(h5), str(bounced5)])

	# 6. D+Space -> K -> land -> J -> J -> K (jump-in to ground combo)
	var s6 := UfeContentDatabase.match_for("zoffy", "ultraman")
	var z6: UfeFighter = s6.fighters[0]; var d6: UfeFighter = s6.fighters[1]
	z6.x = 460; d6.x = 580; z6.facing = 1; d6.facing = -1
	var h6: Array[String] = []
	var f6 := {}
	var air_hit := false
	for tick in range(200):
		var inp := UfeInputFrame.make()
		if tick == 0:
			inp = UfeInputFrame.make(1, 0, UfeInputFrame.JUMP)
		elif z6.height > 0 and z6.vy <= -7 and z6.state == "air" and z6.move_id.is_empty() and not bool(f6.get("dk", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); f6["dk"] = true
		elif air_hit and z6.height == 0 and z6.state == "idle" and z6.move_id.is_empty() and not bool(f6.get("gl1", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f6["gl1"] = true
		elif z6.move_id == "light1" and z6.combat.confirmed and s6.hitstop == 0 and not bool(f6.get("gl2", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT); f6["gl2"] = true
		elif z6.move_id == "light2" and z6.combat.confirmed and s6.hitstop == 0 and not bool(f6.get("gh", false)):
			inp = UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY); f6["gh"] = true
		s6.step([inp, UfeInputFrame.make()])
		if d6.state == "hit" and "diagonal_heavy" in h6:
			air_hit = true
		for ev in s6.events:
			if str(ev.get("kind", "")) == "hit" and int(ev.get("player", -1)) == 0:
				h6.append(str(ev.get("move", "")))
	check(h6 == ["diagonal_heavy", "light1", "light2", "heavy"], "zoffy D+Space→K→落地→J→J→K 跳入接地面连段全命中：%s" % str(h6))

func check_zoffy_skills_and_supers(definition: UfeFighterDefinition) -> void:
	for move_id in ["pulse", "ranged_forward", "low_pulse", "air_pulse", "motion_236", "motion_623", "motion_214", "motion_22", "motion_41236"]:
		check(definition.moves.has(move_id), "zoffy 缺 I 远程技能：" + move_id)
		if not definition.moves.has(move_id):
			continue
		var move: Dictionary = definition.moves[move_id]
		check(str(move.get("kind", "")) in ["projectile", "guard"], "zoffy/%s 必须为远程或护壁类" % move_id)
		for tick in range(move.get("frames", []).size()):
			var frame: Dictionary = move.frames[tick]
			check(frame.get("hitboxes", []).is_empty(), "zoffy/%s tick %d 不得含近战框" % [move_id, tick])
			check(not frame.has("target"), "zoffy/%s tick %d 不得含抓投 target" % [move_id, tick])
	var s1_shots: Array[String] = []
	var s2_effects: Array[String] = []
	var s3_shots: Array[String] = []
	var s3_portrait := false
	for frame in definition.moves.get("special", {}).get("frames", []):
		for shot in frame.get("shots", []): s1_shots.append(str(shot.get("effect", "")))
	for frame in definition.moves.get("special2", {}).get("frames", []):
		for shot in frame.get("shots", []): s2_effects.append(str(shot.get("effect", "")))
		for att in frame.get("attachments", []): s2_effects.append(str(att.get("effect", "")))
	var s3_move: Dictionary = definition.moves.get("special3", {})
	for frame in s3_move.get("frames", []):
		if str(frame.get("cinematic_stage", "")) == "portrait": s3_portrait = true
		for shot in frame.get("shots", []): s3_shots.append(str(shot.get("effect", "")))
	check(s1_shots.has("zoffy_fx_zap_beam"), "zoffy special 须使用 zoffy_fx_zap_beam")
	check(s2_effects.has("zoffy_fx_frost_flight") and s2_effects.has("zoffy_fx_frost_cone"), "zoffy special2 须使用 zoffy_fx_frost_flight 与 zoffy_fx_frost_cone")
	check(s3_shots.has("zoffy_fx_m87_beam"), "zoffy special3 须使用 zoffy_fx_m87_beam")
	check(s3_portrait and str(s3_move.get("feedback", {}).get("finish_effect", "")) == "zoffy_fx_m87_hit", "zoffy special3 须带 portrait 阶段与 finish_effect=zoffy_fx_m87_hit")
	var burst_wave := false
	var burst_q := false
	for frame in definition.moves.get("burst", {}).get("frames", []):
		for att in frame.get("attachments", []):
			var eid := str(att.get("effect", ""))
			if eid == "zoffy_fx_burst_wave": burst_wave = true
			if eid.begins_with("zoffy_fx_q_charge"): burst_q = true
	check(burst_wave and not burst_q, "zoffy burst 须挂载 zoffy_fx_burst_wave 且零 Q 蓄气圈")
