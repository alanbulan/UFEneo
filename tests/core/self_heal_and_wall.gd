extends SceneTree
## 自身回复与光壁拦截的整数规则；不涉画面与听感。
var errors: Array = []

func _initialize() -> void: call_deferred("run")

func check(ok: bool, label: String) -> void:
	if not ok:
		errors.append(label)
		printerr("FAIL " + label)

func fixture() -> UfeMatchDirector:
	var sim := UfeContentDatabase.match_for()
	sim.fighters[0].x = 500; sim.fighters[0].facing = 1
	sim.fighters[1].x = 600; sim.fighters[1].facing = -1
	return sim

func heal_move(sim: UfeMatchDirector) -> Dictionary:
	var f := sim.fighters[0]
	f.definition.moves = f.definition.moves.duplicate(true)
	var move: Dictionary = f.definition.moves.pulse.duplicate(true)
	move.stamina_cost = 0; move.energy_cost = 0
	move.self_heal = {"frame": 1, "amount": 120, "cleanse": true}
	f.definition.moves.heal_test = move
	return move

func test_self_heal() -> void:
	var sim := fixture()
	heal_move(sim)
	var f := sim.fighters[0]
	f.stats.hp = 900; f.stats.stun = 30
	sim._start(f, "heal_test")
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(f.stats.hp == 900, "声明帧之前不回血")
	check(int(f.stats.stun) > 0, "声明帧之前不清眩晕")
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(f.stats.hp == 1000, "回血按上限截断")
	check(f.stats.stun == 0, "回复帧清眩晕")
	var healed: Array = sim.events.filter(func(e): return str(e.get("kind", "")) == "self_heal")
	check(healed.size() == 1 and int(healed[0].amount) == 100, "回血事件只结算实际回复量")
	var before := int(f.stats.hp)
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(f.stats.hp == before, "同一招只结算一次")

func test_no_hit() -> void:
	var sim := fixture()
	var b := sim.fighters[1]
	var contacts: Array = []
	UfeProjectileResolver.spawn(sim, 0, {"spawn":[100,82],"box":[-12,-10,24,20],"speed":0,"life":6,"no_hit":true}, "special_rings")
	UfeProjectileResolver.advance(sim, contacts)
	check(contacts.is_empty(), "纯表现弹体不形成接触")
	check(b.stats.hp == 1000, "纯表现弹体不扣血")

func test_wall() -> void:
	var sim := fixture()
	var b := sim.fighters[1]
	var wall := {"spawn":[40,82],"box":[0,-65,88,130],"speed":0,"life":12,"wall":true}
	UfeProjectileResolver.spawn(sim, 0, wall, "motion_22")
	check(sim.projectiles[0].wall == true, "光壁标记进入弹体")
	var contacts: Array = []
	UfeProjectileResolver.advance(sim, contacts)
	check(contacts.is_empty(), "光壁不击中人物")
	check(b.stats.hp == 1000, "光壁不扣血")
	# 对手一发静止弹已与光壁相交：同 tick 被消去，光壁本身保留。
	UfeProjectileResolver.spawn(sim, 1, {"spawn":[10,82],"box":[-12,-10,24,20],"speed":0,"life":9}, "pulse")
	UfeProjectileResolver.advance(sim, contacts)
	var enemy_left := sim.projectiles.filter(func(p): return int(p.owner) == 1)
	check(enemy_left.is_empty(), "对方弹体被光壁消去")
	var wall_left := sim.projectiles.filter(func(p): return bool(p.get("wall", false)))
	check(wall_left.size() == 1, "光壁拦截后保留")
	check(not sim.events.filter(func(e): return str(e.get("kind", "")) == "wall_intercept").is_empty(), "记录光壁拦截事件")
	check(contacts.is_empty() and b.stats.hp == 1000, "拦截不产生人物伤害")

func test_validation() -> void:
	var move: Dictionary = UfeContentDatabase.fighter("ultraman").moves.pulse.duplicate(true)
	for value in [true, false]:
		var copy := move.duplicate(true); copy.frames[0].shots = [{"no_hit":value,"wall":value}]
		check(UfeMoveData.validate(copy), "no_hit/wall 布尔值合法/%s" % value)
	for value in [0, 1, "true", null]:
		var copy := move.duplicate(true); copy.frames[0].shots = [{"no_hit":value}]
		check(not UfeMoveData.validate(copy), "no_hit 非布尔被拒/%s" % value)
		copy = move.duplicate(true); copy.frames[0].shots = [{"wall":value}]
		check(not UfeMoveData.validate(copy), "wall 非布尔被拒/%s" % value)
	for heal in [{"frame":0,"amount":120}, {"frame":1,"amount":0,"cleanse":true}]:
		var copy := move.duplicate(true); copy.self_heal = heal
		check(UfeMoveData.validate(copy), "合法自身回复/%s" % heal)
	for heal in [{"amount":120}, {"frame":-1,"amount":120}, {"frame":0,"amount":1.5},
			{"frame":0,"amount":120,"cleanse":1}, {"frame":99,"amount":120},
			{"frame":0,"amount":120,"heal_over_ticks":180}, "120"]:
		var copy := move.duplicate(true); copy.self_heal = heal
		check(not UfeMoveData.validate(copy), "非法自身回复被拒/%s" % heal)

func reveal_fixture(shooter: int, opponent: String = "neronga") -> UfeMatchDirector:
	var sim := UfeContentDatabase.match_for("ultraman-king" if shooter == 0 else opponent,
		opponent if shooter == 0 else "ultraman-king")
	sim.fighters[shooter].stats.energy = 2000
	return sim

func observe_reveal(sim: UfeMatchDirector) -> Dictionary:
	return {"hash": sim.state_hash(), "events": sim.events.duplicate(true), "projectiles": sim.projectiles.duplicate(true)}

func check_reveal_visual(view: UfeSideView, sim: UfeMatchDirector, target: int, revealed: bool, label: String) -> void:
	var before := sim.state_hash()
	var opacity := float(sim.fighters[target].frame().get("opacity", 1.0))
	check(opacity < 1.0, label + "/实际透明化帧")
	view.update_view()
	check(is_equal_approx(view.fighters[target].self_modulate.a, 1.0 if revealed else opacity), label + "/正式精灵透明度")
	check(sim.state_hash() == before, label + "/表现只读")

func test_reveal_contact(shooter: int, guarding: bool) -> void:
	var sim := reveal_fixture(shooter)
	var actor := sim.fighters[shooter]
	var target := sim.fighters[1 - shooter]
	var label := "显形/%s/%s" % [shooter, "防御" if guarding else "透明化"]
	var view := UfeSideView.new()
	view.bind_match(sim)
	root.add_child(view)
	var record := UfeReplayRecorder.new()
	var rows: Array = []
	var reveals := 0
	var blocked := 0
	var expired := false
	var repeat_invisibility := -1
	var source_x := actor.x
	var target_x := target.x
	check(absi(source_x - target_x) == 280, label + "/正式远距站位")
	for step_index in range(280):
		var inputs: Array = [UfeInputFrame.make(), UfeInputFrame.make()]
		if step_index == 0: inputs[shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.SPECIAL)
		if guarding:
			inputs[1 - shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.GUARD)
		elif step_index == 28 or step_index == repeat_invisibility:
			inputs[1 - shooter] = UfeInputFrame.make(1 if shooter == 0 else -1, -1, UfeInputFrame.RANGED)
		var before_reveal := target.stats.reveal_ticks
		var before_move := target.move_id
		var before_move_tick := target.move_tick
		if before_reveal == 1:
			check_reveal_visual(view, sim, 1 - shooter, true, label + "/到期前末tick")
		sim.step(inputs)
		record.append(inputs, sim)
		rows.append(observe_reveal(sim))
		if step_index == 0: check(actor.move_id == "special2", label + "/真实P启动洗礼")
		check(actor.stats.hp == actor.definition.max_health and target.stats.hp == target.definition.max_health, label + "/零损血")
		check(actor.stats.energy == 0 and target.stats.energy == 0, label + "/无命中能量收益")
		check(actor.combat.combo == 0 and target.combat.combo == 0 and not actor.combat.confirmed and not actor.combat.blocked, label + "/无连击确认")
		check(sim.hitstop == 0 and actor.motion.push_vx == 0 and target.motion.push_vx == 0, label + "/零停顿推退")
		check(actor.x == source_x and target.x == target_x, label + "/不移动双方")
		check(target.stats.stun == 0 and target.state not in ["hit", "blockstun", "crouch_blockstun", "guardbreak", "down", "launch", "stun"], label + "/零伤害状态")
		check(sim.events.filter(func(event): return str(event.kind) in ["hit", "block"]).is_empty(), label + "/不发伤害事件")
		for event in sim.events:
			if str(event.kind) == "reveal":
				reveals += 1
				check(int(event.player) == shooter and int(event.target) == 1 - shooter and bool(event.projectile), label + "/实际远程归属")
				check(absi(int(event.x) - source_x) >= 160, label + "/离体远距接触")
				check(target.stats.reveal_ticks == 180 and int(event.ticks) == 180, label + "/180有效tick")
				check(before_move == "motion_214" and target.move_id == before_move and target.move_tick == before_move_tick + 1, label + "/不打断透明化")
				repeat_invisibility = sim.tick + 180 - 17
				check_reveal_visual(view, sim, 1 - shooter, true, label + "/接触显形")
			elif str(event.kind) == "reveal_block":
				blocked += 1
				check(target.stats.reveal_ticks == 0 and target.stats.stamina == 1000, label + "/普通防御无显形或扣体力")
		if before_reveal == 1 and target.stats.reveal_ticks == 0:
			expired = true
			check_reveal_visual(view, sim, 1 - shooter, false, label + "/到期恢复透明化")
	check(reveals == (0 if guarding else 1) and blocked == (1 if guarding else 0), label + "/只结算一次接触")
	check(guarding or expired, label + "/显形确实到期")
	var path := "user://self-heal-reveal-%s-%s.json" % [shooter, guarding]
	check(record.save_file(path) == OK, label + "/保存原始输入回放")
	var loaded := UfeReplayRecorder.load_file(path, sim.content_fingerprint)
	check(loaded != null, label + "/正式回放加载器")
	if loaded != null:
		var replay := reveal_fixture(shooter)
		for index in range(loaded.frames.size()):
			var pair: Array = loaded.frames[index]
			replay.step([UfeInputFrame.unpack(pair[0]), UfeInputFrame.unpack(pair[1])])
			check(observe_reveal(replay) == rows[index], label + "/逐tick原输入回放/%s" % index)
		check(replay.state_hash() == loaded.final_hash, label + "/回放末hash")
	check(DirAccess.remove_absolute(path) == OK, label + "/清理临时回放")
	root.remove_child(view)
	view.free()

func reveal_shot(sim: UfeMatchDirector, shooter: int) -> Dictionary:
	for frame in sim.fighters[shooter].definition.moves.special2.frames:
		if not frame.get("shots", []).is_empty(): return frame.shots[0].duplicate(true)
	return {}

func test_reveal_defenses(shooter: int) -> void:
	for mode in ["wall", "no_hit_wall", "reflect", "block", "absorb"]:
		var sim := reveal_fixture(shooter, "ultraman")
		var actor := sim.fighters[shooter]
		var target := sim.fighters[1 - shooter]
		var label := "显形防护/%s/%s" % [shooter, mode]
		if mode in ["wall", "no_hit_wall"]:
			UfeProjectileResolver.spawn(sim, 1 - shooter, {"spawn": [0, 61], "box": [-40, -25, 80, 50],
				"speed": 0, "life": 100, "wall": true, "no_hit": mode == "no_hit_wall"}, "motion_22")
		else:
			target.definition.state_frames = target.definition.state_frames.duplicate(true)
			for frame in target.definition.state_frames.idle:
				frame.projectile_guard = mode
				frame.guard_box = [25, 0, 45, 150]
		UfeProjectileResolver.spawn(sim, shooter, reveal_shot(sim, shooter), "special2")
		var emitted: Dictionary = sim.projectiles.back()
		var reveal_events: Array = []
		var protection_events := 0
		for _step_index in range(90):
			sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
			for event in sim.events:
				if str(event.kind) == "reveal": reveal_events.append(event.duplicate(true))
				if str(event.kind) in ["wall_intercept", "projectile_reflect", "projectile_block", "projectile_absorb"]:
					protection_events += 1
					if str(event.kind) == "wall_intercept":
						var overlaps_body := false
						for hurt in target.frame().hurtboxes:
							overlaps_body = overlaps_body or UfeProjectileResolver.contact_point(emitted, UfeHitResolver.world_box(target, hurt)) != null
						check(overlaps_body, label + "/墙与人物同tick相交仍挡住")
			check(actor.stats.hp == actor.definition.max_health and target.stats.hp == target.definition.max_health, label + "/零损血")
			check(actor.combat.combo == 0 and target.combat.combo == 0 and sim.hitstop == 0, label + "/无连击或停顿")
			check(actor.motion.push_vx == 0 and target.motion.push_vx == 0 and actor.stats.stun == 0 and target.stats.stun == 0, label + "/零推退眩晕")
			check(actor.state == "idle" and target.state == "idle", label + "/不产生硬直")
			check(sim.events.filter(func(event): return str(event.kind) in ["hit", "block"]).is_empty(), label + "/不发伤害事件")
		if mode == "reflect":
			check(protection_events == 1 and reveal_events.size() == 1, label + "/反射后实际接触")
			if reveal_events.size() == 1:
				check(int(reveal_events[0].player) == 1 - shooter and int(reveal_events[0].target) == shooter, label + "/反射归属与目标")
			check(actor.stats.reveal_ticks > 0 and target.stats.reveal_ticks == 0, label + "/原发射者显形")
		elif mode == "no_hit_wall":
			check(protection_events == 0 and reveal_events.size() == 1 and target.stats.reveal_ticks > 0, label + "/纯表现墙不拦截")
		else:
			check(protection_events == 1 and reveal_events.is_empty(), label + "/防护确实阻止显形")
			check(actor.stats.reveal_ticks == 0 and target.stats.reveal_ticks == 0, label + "/无绕过防护")

func test_reveal_wall_expiry() -> void:
	for wall_first in [true, false]:
		for wall_life in [1, 2]:
			var sim := reveal_fixture(0, "ultraman")
			var shot := reveal_shot(sim, 0)
			shot.spawn = [272, 61]
			var wall := {"spawn": [0, 61], "box": [-40, -25, 80, 50], "speed": 0, "life": wall_life, "wall": true}
			if wall_first: UfeProjectileResolver.spawn(sim, 1, wall, "motion_22")
			UfeProjectileResolver.spawn(sim, 0, shot, "special2")
			if not wall_first: UfeProjectileResolver.spawn(sim, 1, wall, "motion_22")
			sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
			var revealed := sim.events.filter(func(event): return str(event.kind) == "reveal").size()
			var intercepted := sim.events.filter(func(event): return str(event.kind) == "wall_intercept").size()
			check(revealed == (1 if wall_life == 1 else 0) and intercepted == (0 if wall_life == 1 else 1),
				"显形按本tick实际墙寿命判定且与弹体排序无关/%s/%s" % [wall_first, wall_life])

func test_reveal_preserves_form() -> void:
	var sim := UfeBattleFormCatalog.match_for("ultraman-king", "gomora")
	var target := sim.fighters[1]
	target.stats.energy = 3000
	target.stats.hp = int(target.definition.max_health * 0.5)
	sim.step([UfeInputFrame.make(), UfeInputFrame.make(0, 0, UfeInputFrame.TRANSFORM)])
	for _step_index in range(120): sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(target.definition.id == "ex_gomora" and target.form_id == "ex_gomora", "显形夹具装配真实EX形态")
	sim.fighters[0].stats.energy = 2000
	var identity := [target.definition, target.base_definition, target.form_id, target.transformed_this_round, target.battle_form.duplicate(true)]
	var reveals := 0
	for step_index in range(100):
		sim.step([UfeInputFrame.make(0, 0, UfeInputFrame.SPECIAL if step_index == 0 else 0), UfeInputFrame.make()])
		reveals += sim.events.filter(func(event): return str(event.kind) == "reveal").size()
		check(identity == [target.definition, target.base_definition, target.form_id, target.transformed_this_round, target.battle_form], "实际显形全程保留EX定义与变身规则")
	check(reveals == 1 and target.stats.reveal_ticks > 0, "洗礼实际远程接触EX且只显形一次")

func test_reveal_snapshot_and_freeze() -> void:
	var plain := UfeFighterStats.new()
	var original := plain.to_dict()
	check(not original.has("reveal_ticks") and UfeFighterStats.from_dict(original).reveal_ticks == 0, "未显形保持旧快照格式")
	plain.reveal_ticks = 7
	var copy := plain.duplicate_state()
	copy.reveal_ticks = 3
	check(plain.reveal_ticks == 7 and copy.reveal_ticks == 3, "显形数值独立深拷贝")
	var restored := UfeFighterStats.from_dict(JSON.parse_string(JSON.stringify(plain.to_dict())))
	check(restored.to_dict() == plain.to_dict(), "显形数值JSON往返")
	var sim := reveal_fixture(0)
	var before := sim.state_hash()
	var target := sim.fighters[1]
	target.stats.reveal_ticks = 2
	check(sim.state_hash() != before and int(target.snapshot()[10].reveal_ticks) == 2, "显形计时纳入角色快照与状态hash")
	target.stats.reveal_ticks = 0
	check(sim.state_hash() == before and target.stats.to_dict() == original, "归零不遗留旧快照字段")
	target.stats.reveal_ticks = 2
	sim.hitstop = 3
	for step_index in range(3):
		sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
		check(target.stats.reveal_ticks == 2, "命中停顿冻结显形/%s" % step_index)
	var identity := [target.definition, target.base_definition, target.form_id, target.transformed_this_round, target.battle_form.duplicate(true)]
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(target.stats.reveal_ticks == 1, "恢复推进后显形减一")
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(target.stats.reveal_ticks == 0, "显形准确归零")
	check(identity == [target.definition, target.base_definition, target.form_id, target.transformed_this_round, target.battle_form], "显形不改真实形态与护甲规则")
	var altered := UfeContentDatabase.fighter("ultraman-king")
	altered.moves.special2.reveal_ticks = 181
	var variant := UfeMatchDirector.new(altered, UfeContentDatabase.fighter("neronga"), sim.rules, UfeContentDatabase.states())
	check(sim.content_fingerprint != variant.content_fingerprint, "显形内容改变回放指纹")

func test_reveal_validation() -> void:
	var move: Dictionary = UfeContentDatabase.fighter("ultraman-king").moves.special2
	check(UfeMoveData.validate(move), "现装洗礼显形协议合法")
	for duration in [1, 180, 180.0]:
		var copy := move.duplicate(true)
		copy.reveal_ticks = duration
		check(UfeMoveData.validate(copy), "显形正整数合法/%s" % duration)
	for duration in [0, -1, 1.5, "180", true, null, INF, NAN]:
		var copy := move.duplicate(true)
		copy.reveal_ticks = duration
		check(not UfeMoveData.validate(copy), "显形非法时长拒绝/%s" % duration)
	for field in ["damage", "chip_damage", "hitstun", "blockstun", "pushback", "stun", "enhanced_guard_break"]:
		for value in [1, -1, true, "0"]:
			var copy := move.duplicate(true)
			copy[field] = value
			check(not UfeMoveData.validate(copy), "显形拒绝伤害硬直字段/%s/%s" % [field, value])
	for field in ["unblockable", "launch", "bounce", "knockdown"]:
		var copy := move.duplicate(true)
		copy[field] = true
		check(not UfeMoveData.validate(copy), "显形拒绝伤害标记/%s" % field)
	for field in ["target", "capture", "hit_groups", "chill", "self_heal"]:
		var copy := move.duplicate(true)
		copy[field] = {}
		check(not UfeMoveData.validate(copy), "显形拒绝混用字段/%s" % field)
	for kind in ["strike", "throw"]:
		var copy := move.duplicate(true)
		copy.kind = kind
		check(not UfeMoveData.validate(copy), "显形只允许显式远程/%s" % kind)
	var no_shots := move.duplicate(true)
	for frame in no_shots.frames: frame.erase("shots")
	check(not UfeMoveData.validate(no_shots), "只有projectile标签不构成显形")
	no_shots.projectile = reveal_shot(reveal_fixture(0), 0)
	check(not UfeMoveData.validate(no_shots), "旧隐式弹体不能冒充显形")
	for field in ["target", "hit_group", "counter_shot"]:
		var copy := move.duplicate(true)
		if field == "hit_group": copy.frames[0][field] = 1
		else: copy.frames[0][field] = {}
		check(not UfeMoveData.validate(copy), "显形拒绝逐帧附加交互/%s" % field)
	var melee := move.duplicate(true)
	melee.frames[0].hitboxes = [[20, 0, 30, 90]]
	check(not UfeMoveData.validate(melee), "显形拒绝任意tick近战框")
	for field in ["no_hit", "wall", "capture", "hit_overrides", "life", "spawn", "box", "effect"]:
		var copy := move.duplicate(true)
		for frame in copy.frames:
			for shot in frame.get("shots", []):
				if field == "hit_overrides": shot[field] = {"damage": 10}
				elif field in ["life", "effect"]: shot[field] = 0
				elif field in ["spawn", "box"]: shot[field] = []
				else: shot[field] = true
		check(not UfeMoveData.validate(copy), "显形拒绝无效或伤害弹体/%s" % field)

func support_fixture(fighter_id: String, shooter: int, energy: int, missing_health: int) -> UfeMatchDirector:
	var sim := UfeContentDatabase.match_for(fighter_id if shooter == 0 else "ultraman", "ultraman" if shooter == 0 else fighter_id)
	sim.fighters[0].x = 500
	sim.fighters[1].x = 580
	var actor := sim.fighters[shooter]
	actor.stats.energy = energy
	actor.stats.hp = actor.definition.max_health - missing_health
	return sim

func test_installed_support() -> void:
	var cases := [
		["ultraman-king", "special3", 3000, 32, 240],
		["father-of-ultra", "special3", 3000, 42, 150],
		["mother-of-ultra", "special", 1000, 24, 120],
		["mother-of-ultra", "special3", 3000, 32, 200],
	]
	for entry in cases:
		for shooter in [0, 1]:
			for missing_health in [400, 40]:
				var sim := support_fixture(str(entry[0]), shooter, int(entry[2]), missing_health)
				var actor := sim.fighters[shooter]
				var target := sim.fighters[1 - shooter]
				var label := "实装支援/%s/%s/%s/%s" % [entry[0], entry[1], shooter, missing_health]
				var move: Dictionary = actor.definition.moves[str(entry[1])]
				check(int(move.get("self_heal", {}).get("frame", -1)) == int(entry[3]), label + "/实装生效帧")
				check(int(move.get("self_heal", {}).get("amount", -1)) == int(entry[4]), label + "/实装回复量")
				var target_x := target.x
				var heals := 0
				var expected_heal := mini(missing_health, int(entry[4]))
				for step_index in range(move.frames.size() + 30):
					var inputs: Array = [UfeInputFrame.make(), UfeInputFrame.make()]
					if step_index == 0: inputs[shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.SPECIAL)
					if missing_health == 40: inputs[1 - shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.GUARD)
					sim.step(inputs)
					if step_index == 0: check(actor.move_id == str(entry[1]), label + "/真实P按槽启动")
					var expected_hp: int = actor.definition.max_health - int(missing_health) + (expected_heal if step_index >= int(entry[3]) else 0)
					check(actor.stats.hp == expected_hp, label + "/仅生效tick回复并截上限/%s" % step_index)
					for event in sim.events:
						if str(event.kind) == "self_heal":
							heals += 1
							check(step_index == int(entry[3]) and int(event.amount) == expected_heal and int(event.player) == shooter, label + "/实际回复事件")
					check(sim.events.filter(func(event): return str(event.kind) in ["hit", "block"]).is_empty(), label + "/近身无hit或block")
					check(target.stats.hp == target.definition.max_health and target.stats.stamina == 1000 and target.stats.energy == 0, label + "/对手资源不变")
					check(target.x == target_x and target.motion.push_vx == 0 and target.stats.stun == 0, label + "/对手无推退眩晕")
					check(target.state in ["idle", "guard"] and sim.hitstop == 0 and actor.combat.combo == 0, label + "/无硬直连击")
				check(heals == 1, label + "/全招只回复一次")
			var interrupted := support_fixture(str(entry[0]), shooter, int(entry[2]), 400)
			var healer := interrupted.fighters[shooter]
			var was_hit := false
			var interrupted_heals := 0
			for step_index in range(160):
				var inputs: Array = [UfeInputFrame.make(), UfeInputFrame.make()]
				if step_index == 0: inputs[1 - shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT)
				if step_index == 1: inputs[shooter] = UfeInputFrame.make(0, 0, UfeInputFrame.SPECIAL)
				interrupted.step(inputs)
				if step_index == 1: check(healer.move_id == str(entry[1]), "支援打断前真实启动/%s/%s" % [entry[0], shooter])
				for event in interrupted.events:
					if str(event.kind) == "hit" and int(event.player) == 1 - shooter: was_hit = true
					if str(event.kind) == "self_heal": interrupted_heals += 1
			check(was_hit and interrupted_heals == 0 and healer.stats.hp < healer.definition.max_health - 400,
				"真实轻击打断支援后不回复/%s/%s/%s" % [entry[0], entry[1], shooter])

func run() -> void:
	test_self_heal(); test_no_hit(); test_wall(); test_validation()
	test_reveal_validation(); test_reveal_snapshot_and_freeze(); test_reveal_wall_expiry(); test_reveal_preserves_form()
	for shooter in [0, 1]:
		test_reveal_contact(shooter, false)
		test_reveal_contact(shooter, true)
		test_reveal_defenses(shooter)
	test_installed_support()
	print("SELF_HEAL_AND_WALL " + ("PASS" if errors.is_empty() else str(errors)))
	quit(0 if errors.is_empty() else 1)
