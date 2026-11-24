extends SceneTree
## 站立 O：点按不延迟，按住蓄力分档，满档强化破防，回放确定。
var errors: Array = []

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool, label: String) -> void:
	if not ok:
		errors.append(label)
		printerr("FAIL " + label)

func crush_input(held: bool) -> UfeInputFrame:
	return UfeInputFrame.make(0, 0, UfeInputFrame.CRUSH if held else 0)

func fresh() -> UfeMatchDirector:
	var sim := UfeContentDatabase.match_for("ultraseven", "ultraseven")
	sim.fighters[0].x = 400
	sim.fighters[1].x = 470
	sim.fighters[0].facing = 1
	sim.fighters[1].facing = -1
	return sim

func hold_crush(sim: UfeMatchDirector, ticks: int) -> void:
	for _i in ticks:
		sim.step([crush_input(true), UfeInputFrame.make()])

func test_loaded_numbers() -> void:
	var sim := fresh()
	var moves: Dictionary = sim.fighters[0].definition.moves
	var original: Dictionary = moves.crush
	check(bool(original.unblockable) and not bool(original.knockdown), "原超重击仍是破防，不是击倒")
	check(moves.has("crush_charge_2") and moves.has("crush_charge_3") and not moves.has("power_crush_1"), "只从原超重击派生二档和三档")
	@warning_ignore("integer_division") # 140% 整数伤害断言，与 feel_rules 同口径。
	check(int(moves.crush_charge_2.damage) == int(original.damage) * 14 / 10, "二档伤害为原招的 140%")
	@warning_ignore("integer_division") # 180% 整数伤害断言，与 feel_rules 同口径。
	check(int(moves.crush_charge_3.damage) == int(original.damage) * 18 / 10, "三档伤害为原招的 180%")
	check(int(moves.crush_charge_2.feedback.hitstop) == int(original.feedback.hitstop) + 2, "二档停顿升一档")
	check(int(moves.crush_charge_2.pushback) == int(original.pushback) + 2, "二档推退升一档")
	check(int(moves.crush_charge_3.feedback.hitstop) == int(original.feedback.hitstop) + 4, "三档停顿再升一档")
	check(int(moves.crush_charge_3.pushback) == int(original.pushback) + 4, "三档推退再升一档")
	check(bool(moves.crush_charge_3.unblockable) and not bool(moves.crush_charge_3.knockdown), "满档保持破防，不改成击倒")
	check(int(moves.crush_charge_3.enhanced_guard_break) == UfeFeelRules.CRUSH_BREAK_TICKS, "满档破防硬直加长")
	check(int(moves.crush_charge_2.energy_cost) == 0 and int(moves.crush_charge_3.energy_cost) == 0, "不消耗能量槽")
	check(UfeContentDatabase.fighter("ultraman").moves.has("crush_charge_3"), "其他角色的站立超重击也能蓄力")
	check(UfeInputFrame.ALL_BUTTONS == 2047 and not ("power_crush" in UfeInputRouter.ACTIONS), "没有新增按键")

func test_tap_is_immediate() -> void:
	var tapped := fresh()
	tapped.step([crush_input(true), UfeInputFrame.make()])
	var heavy := fresh()
	heavy.step([UfeInputFrame.make(0, 0, UfeInputFrame.HEAVY), UfeInputFrame.make()])
	check(tapped.fighters[0].move_id == "crush" and tapped.fighters[0].move_tick == heavy.fighters[0].move_tick, "点按与重击同一 tick 出招")
	tapped.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(tapped.fighters[0].move_id == "crush" and tapped.fighters[0].state != "crush_charge", "松开后原超重击继续，不进入蓄力")
	var three := fresh()
	hold_crush(three, 3)
	three.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(three.fighters[0].move_id == "crush" and three.fighters[0].state != "crush_charge", "按住 3 tick 后松开仍是原招")

func test_tiers() -> void:
	var entered := fresh()
	hold_crush(entered, 4)
	check(entered.fighters[0].state == "crush_charge" and int(entered.fighters[0].motion.crush_hold) == 4, "按住满 4 tick 进入蓄力")
	var tier1 := fresh()
	hold_crush(tier1, 4)
	hold_crush(tier1, 15)
	var before := int(tier1.fighters[0].stats.stamina)
	tier1.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(tier1.fighters[0].move_id == "crush", "累计 19 tick 松开仍出原超重击")
	check(int(tier1.fighters[0].stats.stamina) == before - int(tier1.fighters[0].definition.moves.crush.stamina_cost), "出手只扣一次原招体力")
	var tier2 := fresh()
	hold_crush(tier2, 4 + 16)
	tier2.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(tier2.fighters[0].move_id == "crush_charge_2", "累计 20 tick 松开是 2 档")
	var tier39 := fresh()
	hold_crush(tier39, 4 + 35)
	tier39.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(tier39.fighters[0].move_id == "crush_charge_2", "累计 39 tick 松开仍是 2 档")
	var auto := fresh()
	var energy := int(auto.fighters[0].stats.energy)
	hold_crush(auto, 4 + 36)
	check(auto.fighters[0].move_id == "crush_charge_3", "累计 40 tick 自动出 3 档")
	check(int(auto.fighters[0].stats.energy) == energy, "出手不改变能量槽")

func test_other_buttons_and_cancel() -> void:
	var slide := fresh()
	slide.step([UfeInputFrame.make(0, -1, UfeInputFrame.CRUSH), UfeInputFrame.make()])
	check(slide.fighters[0].move_id == "slide" and slide.fighters[0].state != "crush_charge", "下段 O 仍是滑铲")
	var air := fresh()
	air.fighters[0].state = "air"
	air.fighters[0].height = 40
	air.fighters[0].motion.jump_kind = "vertical"
	air.step([crush_input(true), UfeInputFrame.make()])
	check(air.fighters[0].move_id == "air_crush" and air.fighters[0].state != "crush_charge", "空中 O 仍是下砸")
	var guard := fresh()
	hold_crush(guard, 6)
	guard.step([UfeInputFrame.make(0, 0, UfeInputFrame.GUARD), UfeInputFrame.make()])
	check(guard.fighters[0].state == "guard" and guard.fighters[0].move_id.is_empty(), "防御取消蓄力")
	var dodge := fresh()
	hold_crush(dodge, 6)
	dodge.step([UfeInputFrame.make(0, 0, UfeInputFrame.DODGE), UfeInputFrame.make()])
	check(dodge.fighters[0].state == "dodge" and dodge.fighters[0].move_id.is_empty(), "闪避取消蓄力")
	var charge := fresh()
	charge.step([UfeInputFrame.make(0, 0, UfeInputFrame.CHARGE), UfeInputFrame.make()])
	check(charge.fighters[0].state == "charge_start", "Q 蓄能不进入超重击蓄力")
	var hit := fresh()
	hold_crush(hit, 6)
	hit.fighters[0].x = 400
	hit.fighters[1].x = 470
	hit.step([crush_input(true), UfeInputFrame.make(0, 0, UfeInputFrame.LIGHT)])
	var interrupted := false
	for _i in 16:
		if hit.fighters[0].state == "hit":
			interrupted = true
			break
		hit.step([crush_input(true), UfeInputFrame.make()])
	check(interrupted and hit.fighters[0].move_id.is_empty(), "被打中断蓄力且不出招")

func test_guard_break_and_overlay() -> void:
	var sim := fresh()
	var charged: Dictionary = sim.fighters[0].definition.moves.crush_charge_3
	var original: Dictionary = sim.fighters[0].definition.moves.crush
	check(UfeHitResolver.apply(sim.fighters[0], sim.fighters[1], charged, true, sim.rules) == "hit", "满档打在防御上仍然命中")
	check(sim.fighters[1].state == "guardbreak" and int(sim.fighters[1].motion.duration) == UfeFeelRules.CRUSH_BREAK_TICKS, "满档把防御打成更长的破防")
	var open := fresh()
	check(UfeHitResolver.apply(open.fighters[0], open.fighters[1], open.fighters[0].definition.moves.crush_charge_3, false, open.rules) == "hit", "满档打空防是命中")
	check(open.fighters[1].state == "hit", "没有防御时不满档击倒")
	var plain := fresh()
	check(UfeHitResolver.apply(plain.fighters[0], plain.fighters[1], original, true, plain.rules) == "hit", "点按超重击仍然打穿防御")
	check(plain.fighters[1].state == "hit", "点按不进入加长破防")
	var shown := fresh()
	hold_crush(shown, 8)
	var overlay := UfeTrainingOverlay.new()
	root.add_child(overlay)
	overlay.update_match(shown)
	check(str(overlay.info[0].text).contains("超重击") and str(overlay.info[0].text).contains("1档"), "训练模式显示当前档位")

func snapshot_run() -> Array:
	var sim := fresh()
	var rows: Array = []
	hold_crush(sim, 4 + 16)
	sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	for _i in 4:
		sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
		rows.append(JSON.stringify(sim.fighters[0].snapshot()))
	rows.append(sim.content_fingerprint)
	return rows

func test_replay() -> void:
	var first := snapshot_run()
	var second := snapshot_run()
	check(first == second, "同一输入两次快照与指纹一致")
	check(str(first[-1]).length() == 64, "内容指纹稳定")

func approach_zoffy_contact(sim: UfeMatchDirector, facing: int, at_wall: bool) -> void:
	var actor := sim.fighters[0]
	var victim := sim.fighters[1]
	victim.x = (UfeStateRules.STAGE_RIGHT if facing > 0 else UfeStateRules.STAGE_LEFT) if at_wall else 640 + facing * 80
	actor.x = victim.x - facing * 160
	actor.facing = facing; victim.facing = -facing
	# 从明确的远距连续步行接触；不把双方直接摆到期望命中的根距。
	for _tick in range(100): sim.step([UfeInputFrame.make(facing), UfeInputFrame.make()])
	for _tick in range(8): sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(actor.state == "idle" and victim.state == "idle", "真实贴身后双方回到待机")
	var gap := absi(actor.x - victim.x)
	for _tick in range(8): sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
	check(absi(actor.x - victim.x) == gap, "行走转待机不把双方弹开")
	check(gap == actor.definition.body_radius + victim.definition.body_radius, "行走达到生产推挤边界且不穿身")

func test_zoffy_real_contacts() -> void:
	# 正式角色、真实步行和O输入；中央及贴墙均须经几何结算，不直接调用apply。
	var zoffy_crush: Dictionary = UfeContentDatabase.fighter("zoffy").moves.crush
	var total_dx := 0
	for frame_data: Variant in zoffy_crush.get("frames", []):
		total_dx += int((frame_data as Dictionary).get("dx", 0))
	check(total_dx >= 24, "佐菲超重击具备真实前冲突进位移(total_dx>=24)")
	for opponent in ["ultraman", "zoffy"]:
		for facing in [1, -1]:
			for at_wall in [false, true]:
				for held_ticks in [1, 20, 40]:
					for extra_gap in [0, 60, 160]:
						var sim := UfeContentDatabase.match_for("zoffy", str(opponent))
						approach_zoffy_contact(sim, facing, at_wall)
						var actor := sim.fighters[0]
						var victim := sim.fighters[1]
						for _tick in range(floori(float(extra_gap) / actor.definition.walk_speed)): sim.step([UfeInputFrame.make(-facing), UfeInputFrame.make()])
						sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
						var move_id := "crush" if held_ticks == 1 else "crush_charge_2" if held_ticks == 20 else "crush_charge_3"
						var label := "佐菲真实超重击/%s/%d/%s/%d/%d" % [opponent, facing, str(at_wall), held_ticks, extra_gap]
						var started := false
						var hits: Array = []
						for tick in range(120):
							sim.step([crush_input(tick < held_ticks), UfeInputFrame.make()])
							started = started or actor.move_id == move_id
							for event in sim.events:
								if event.kind == "hit" and int(event.player) == 0: hits.append(str(event.move))
						check(started, label + "/真实输入按档启动")
						var should_hit := int(extra_gap) <= 60
						var expected: Array = [move_id] if should_hit else []
						check(hits == expected, label + "/近中距突进仅命中一次而远距落空")
						var damage := int(actor.definition.moves[move_id].damage) if should_hit else 0
						check(victim.stats.hp == victim.definition.max_health - damage, label + "/真实几何结算档位伤害")

func test_zoffy_crush_charge_view_alignment() -> void:
	for facing in [1, -1]:
		var sim := UfeContentDatabase.match_for("zoffy", "ultraman")
		var actor := sim.fighters[0]
		actor.facing = facing
		var view := UfeSideView.new()
		view.bind_match(sim)
		root.add_child(view)
		hold_crush(sim, 4)
		var manifest: Dictionary = view.manifests[0]
		var clip: Dictionary = manifest.clips.crush_charge
		var points: Array = clip.power_points
		var expected := [[4, 0], [22, 1], [35, 2]]
		var saw_tier2_dust := false
		var saw_tier3_dust := false
		for pair_idx in range(expected.size()):
			var target_hold: int = int(expected[pair_idx][0])
			var expected_idx: int = int(expected[pair_idx][1])
			while int(actor.motion.crush_hold) < target_hold:
				sim.step([crush_input(true), UfeInputFrame.make()])
				view.feedback.advance_effects(1)
				view.update_view()
				for pv: Variant in view.feedback.particles:
					var pd: Dictionary = pv as Dictionary
					var fx_key := str(pd.get("id", ""))
					if fx_key == "dust":
						check(int(pd.get("track_crush_player", -1)) == -1, "扬尘特效不被误标为蓄力追踪/%d" % facing)
						if int(actor.motion.crush_hold) >= 20 and int(actor.motion.crush_hold) < 32:
							saw_tier2_dust = true
						elif int(actor.motion.crush_hold) >= 32:
							saw_tier3_dust = true
			view.feedback.advance_effects(1)
			view.update_view()
			var anim: Dictionary = view._animation(actor, manifest)
			check(actor.state == "crush_charge" and str(anim.key) == "crush_charge" and int(anim.index) == expected_idx, "佐菲蓄力画面随时间推进至对应帧/%d/%d" % [facing, expected_idx])
			var rect: Array = anim.rect
			var anc: Array = anim.anchor
			var expected_off_x: float = float(-int(anc[0])) if facing >= 0 else float(int(anc[0]) - int(rect[2]))
			check(view.fighters[0].flip_h == (facing < 0) and is_equal_approx(view.fighters[0].offset.x, expected_off_x), "佐菲偏心蓄力精灵双向围绕锚点镜像/%d/%d" % [facing, expected_idx])
			var pp: Array = points[expected_idx]
			var tracked := view.feedback.particles.filter(func(p: Variant): return int((p as Dictionary).get("track_crush_player", -1)) == 0)
			check(tracked.size() == 1, "佐菲蓄力低中高档均保持单枚闪烁追踪/%d/%d" % [facing, expected_idx])
			if not tracked.is_empty():
				var p: Dictionary = tracked[0] as Dictionary
				check(int(p.x) == actor.x + facing * int(pp[0]) and int(p.height) == actor.height + int(pp[1]), "追踪闪星严密对齐拳心坐标/%d/%d" % [facing, expected_idx])
		check(saw_tier2_dust and saw_tier3_dust, "佐菲蓄力升档触发地面扬尘/%d" % facing)
		sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
		view.feedback.advance_effects(1)
		view.update_view()
		var leftover := view.feedback.particles.filter(func(p: Variant): return int((p as Dictionary).get("track_crush_player", -1)) == 0)
		check(leftover.is_empty(), "松开蓄力后拳心闪星立即清除/%d" % facing)
		var saw_wave := false
		for _t in range(20):
			sim.step([UfeInputFrame.make(), UfeInputFrame.make()])
			view.feedback.advance_effects(1)
			view.update_view()
			if actor.move_tick == 12:
				var waves := view.feedback.particles.filter(func(p: Variant): return str((p as Dictionary).get("id", "")) == "zoffy_fx_crush_wave")
				if not waves.is_empty():
					var w: Dictionary = waves.back() as Dictionary
					check(int(w.x) == actor.x + facing * 78 and int(w.height) == actor.height + 84, "超重击冲击波在拳前精准触发/%d" % facing)
					saw_wave = true
				break
		check(saw_wave, "佐菲蓄力超重击出手触发zoffy_fx_crush_wave/%d" % facing)
		root.remove_child(view)
		view.free()

func run() -> void:
	test_loaded_numbers()
	test_tap_is_immediate()
	test_tiers()
	test_other_buttons_and_cancel()
	test_guard_break_and_overlay()
	test_replay()
	test_zoffy_real_contacts()
	test_zoffy_crush_charge_view_alignment()
	print("POWER_CRUSH " + ("PASS" if errors.is_empty() else str(errors)))
	quit(0 if errors.is_empty() else 1)
