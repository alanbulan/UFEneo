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
	print("ROSTER_DATA_INTEGRITY " + ("PASS" if failures.is_empty() else str(failures)))
	print("  checked " + str(fighters.size()) + " fighters / " + str(required_moves.size()) + " required moves")
	quit(0 if failures.is_empty() else 1)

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
		"light1": [10, 18, ["light2", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "tackle"]],
		"light2": [10, 18, ["light3", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "tackle"]],
		"light3": [11, 19, ["light4", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "crush", "tackle"]],
		"light4": [10, 19, ["light5", "heavy", "launcher", "spin_heavy", "axe_kick", "sweep", "crush", "tackle"]],
		"heavy": [14, 23, ["heavy2", "light2", "launcher", "spin_heavy", "axe_kick", "sweep", "crush", "tackle"]],
		"heavy2": [8, 16, ["heavy3", "launcher", "axe_kick", "sweep", "crush"]],
		"axe_kick": [11, 20, ["heavy2", "light2", "launcher", "sweep", "crush"]],
		"tackle": [7, 19, ["heavy2", "light2", "launcher", "axe_kick", "sweep", "crush"]],
		"crouch_light": [6, 15, ["crouch_light2", "sweep", "slide"]],
		"crouch_light2": [6, 16, ["sweep", "slide"]],
		"chase_light1": [5, 19, ["chase_light2", "chase_end"]],
		"chase_light2": [5, 14, ["chase_end"]],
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
		check([int(move.startup), int(move.active), int(move.recovery), int(move.damage)] == baseline.slice(1), "zoffy/%s 帧数据与伤害" % key)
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
