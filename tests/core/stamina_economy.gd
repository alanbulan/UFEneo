extends SceneTree
## 体力规则回归：基础拳脚免费；远程/必杀/闪避/格挡付费且不足不启动；
## 格挡按伤害四分之一扣体力；眩晕结束后有免疫，不能连续刷新。
const FREE_IDS := ["light1","light2","light3","crouch_light","crouch_light2",
	"throw_forward","throw_back","air_throw","dash_throw",
	"chase_light1","chase_light2","chase_end","wake_low","wake_mid"]
const GATED_IDS := ["pulse","low_pulse","air_pulse","ranged_forward","special","special2","special3","motion_236","motion_623","motion_214"]
var failed: Array[String] = []
func check(ok: bool, label: String) -> void:
	if not ok:
		failed.append(label)
		printerr("FAIL: "+label)

func denied(sim: UfeMatchDirector, reason: String) -> int:
	return sim.events.filter(func(e):return str(e.kind)=="move_denied" and str(e.get("reason",""))==reason).size()

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var definition := UfeContentDatabase.fighter("ultraman")
	for id in FREE_IDS:
		check(definition.moves.has(id) and int(definition.moves[id].stamina_cost)==0,"基础行动零体力消耗 "+id)
	for id in GATED_IDS:
		check(definition.moves.has(id) and int(definition.moves[id].stamina_cost)>0,"发力招保留体力代价 "+id)
	# 体力正好够时启动并扣费；差一点时明确拒绝且不启动。
	var sim := UfeContentDatabase.match_for("ultraman","zetton")
	var p1 := sim.fighters[0]
	var pulse_cost := int(p1.definition.moves.pulse.stamina_cost)
	check(pulse_cost >= 140,"远程缩放后体力消耗显著提高")
	p1.stats.stamina = pulse_cost - 1
	sim.step([UfeInputFrame.make(0,0,UfeInputFrame.RANGED),UfeInputFrame.make()])
	check(p1.move_id.is_empty() and denied(sim,"stamina")==1,"体力不足远程不启动")
	sim.step([UfeInputFrame.make(),UfeInputFrame.make()])
	p1.stats.stamina = pulse_cost
	sim.step([UfeInputFrame.make(0,0,UfeInputFrame.RANGED),UfeInputFrame.make()])
	check(p1.move_id=="pulse" and int(p1.stats.stamina)==0,"体力恰好够时正常启动并扣费")
	# 0 体力仍可出普通拳脚，不会失去基本行动。
	sim = UfeContentDatabase.match_for("ultraman","zetton")
	p1 = sim.fighters[0]
	p1.stats.stamina = 0
	sim.step([UfeInputFrame.make(0,0,UfeInputFrame.LIGHT),UfeInputFrame.make()])
	check(p1.move_id=="light1","0体力仍能出轻击")
	# 格挡按伤害四分之一扣体力，不再按全额伤害扣。
	sim = UfeContentDatabase.match_for("ultraman","zetton")
	var attacker := sim.fighters[0]
	var blocker := sim.fighters[1]
	blocker.state = "guard"
	blocker.stats.stamina = 1000
	var light: Dictionary = attacker.definition.moves.light1
	UfeHitResolver.apply(attacker,blocker,light,true,sim.rules)
	check(int(blocker.stats.stamina)==1000-UfeStaminaRules.block_cost(int(light.damage)),"格挡体力按伤害四分之一")
	# 眩晕免疫：免疫期内不再累积，免疫结束后恢复累积。
	sim = UfeContentDatabase.match_for("ultraman","zetton")
	attacker = sim.fighters[0]
	blocker = sim.fighters[1]
	blocker.stats.stun = sim.rules.stun_threshold-1
	UfeHitResolver.apply(attacker,blocker,light,false,sim.rules)
	check(blocker.state=="stun" and int(blocker.stats.stun_immune)>0,"达到阈值进入眩晕并开始免疫")
	blocker.state = "idle"
	blocker.stats.stun = sim.rules.stun_threshold-1
	UfeHitResolver.apply(attacker,blocker,light,false,sim.rules)
	check(blocker.state!="stun" and int(blocker.stats.stun)==sim.rules.stun_threshold-1,"免疫期内不再累积眩晕")
	blocker.stats.stun_immune = 0
	UfeHitResolver.apply(attacker,blocker,light,false,sim.rules)
	check(blocker.state=="stun","免疫结束后重新可被眩晕")
	# 连续远程：体力见底后会出现明确拒绝，且眩晕不会无限刷新。
	sim = UfeContentDatabase.match_for("ultraman","zetton")
	p1 = sim.fighters[0]
	var p2 := sim.fighters[1]
	var shots := 0
	var last_move := ""
	var stunned := 0
	var stun_entries := 0
	var stamina_denials := 0
	var last_state := p2.state
	for tick in range(1800):
		var press := tick % 27 == 0
		var before := int(p1.stats.stamina)
		p2.stats.hp = 1000 # 只观察体力与眩晕，不让对局提前结束。
		sim.step([UfeInputFrame.make(0,0,UfeInputFrame.RANGED) if press else UfeInputFrame.make(),UfeInputFrame.make()])
		stamina_denials += denied(sim,"stamina")
		if p1.move_id=="pulse" and last_move!="pulse":
			shots += 1
			check(before>=int(p1.definition.moves.pulse.stamina_cost),"每次远程启动都真实付得起体力")
		last_move=p1.move_id
		if p2.state=="stun": stunned += 1
		if p2.state=="stun" and last_state!="stun":
			stun_entries += 1
			check(int(p2.stats.stun_immune)>0,"眩晕开始时免疫窗口已生效")
		last_state=p2.state
	check(stamina_denials>0,"持续连打后体力不足会被明确拒绝")
	check(shots>0 and shots<60,"连续远程次数受体力预算约束")
	check(stun_entries<=4 and stunned<400,"眩晕不会无限刷新")
	# 守方持续后防：每次格挡只付伤害四分之一，攻方先耗尽体力，守方不先破防。
	sim = UfeContentDatabase.match_for("ultraman","zetton")
	p1 = sim.fighters[0]
	p2 = sim.fighters[1]
	var p2_min := 1000
	var guard_breaks := 0
	var p2_last := p2.state
	var guard_denials := 0
	for tick in range(1800):
		var press := tick % 27 == 0
		sim.step([UfeInputFrame.make(0,0,UfeInputFrame.RANGED) if press else UfeInputFrame.make(),UfeInputFrame.make(1,0,0)])
		guard_denials += denied(sim,"stamina")
		p2_min = mini(p2_min,int(p2.stats.stamina))
		if p2.state=="guardbreak" and p2_last!="guardbreak": guard_breaks += 1
		p2_last=p2.state
	check(int(p2.stats.stamina)>0 and guard_breaks==0,"持续后防不会被单发远程先打破防")
	check(int(p1.stats.stamina)<int(p2.stats.stamina) and guard_denials>0,"守方在体力战中不先耗尽")
	print("shots=%d denials=%d stunned=%d entries=%d final_stamina=%d | guard: p1=%d p2_min=%d breaks=%d" % [shots,stamina_denials,stunned,stun_entries,int(p1.stats.stamina),int(p1.stats.stamina),p2_min,guard_breaks])
	# 实战恢复优化：无须原地罚站；行走、冲刺、跳跃、后退与倒地起身均可按档自动恢复，零耗轻击与空举防只暂停不重置冷却。
	var sim_walk := UfeContentDatabase.match_for("ultraman","zetton")
	var fw := sim_walk.fighters[0]
	fw.stats.stamina = 400; fw.combat.stamina_delay = 0
	for _t in range(15): sim_walk.step([UfeInputFrame.make(1,0,0),UfeInputFrame.make()])
	check(fw.state == "walk" and int(fw.stats.stamina) == 400 + 15 * UfeStaminaRules.WALK_REGEN,"行走中按WALK_REGEN正常恢复体力")
	var sim_jump := UfeContentDatabase.match_for("ultraman","zetton")
	var fj := sim_jump.fighters[0]
	fj.stats.stamina = 400; fj.combat.stamina_delay = 0
	sim_jump.step([UfeInputFrame.make(0,0,UfeInputFrame.JUMP),UfeInputFrame.make()])
	for _t in range(10): sim_jump.step([UfeInputFrame.make(),UfeInputFrame.make()])
	check(fj.height > 0 and int(fj.stats.stamina) >= 400 + 10 * UfeStaminaRules.WALK_REGEN,"跳跃滞空中不锁定恢复")
	var sim_guard := UfeContentDatabase.match_for("ultraman","zetton")
	var fg := sim_guard.fighters[1]
	sim_guard.fighters[0].x = 400; fg.x = 500
	fg.stats.stamina = 400; fg.combat.stamina_delay = 0
	for _t in range(15): sim_guard.step([UfeInputFrame.make(),UfeInputFrame.make(1,0,0)])
	check(int(fg.stats.stamina) > 400,"拉后移动期间正常恢复体力")
	var sim_hold_guard := UfeContentDatabase.match_for("ultraman","zetton")
	var fhg := sim_hold_guard.fighters[1]
	fhg.stats.stamina = 400; fhg.combat.stamina_delay = 0
	for _t in range(10): sim_hold_guard.step([UfeInputFrame.make(),UfeInputFrame.make(0,0,UfeInputFrame.GUARD)])
	check(fhg.state == "guard" and int(fhg.stats.stamina) == 400 and int(fhg.combat.stamina_delay) == 0,"主动举防暂停回体保破防压制但不重置冷却")
	var sim_light := UfeContentDatabase.match_for("ultraman","zetton")
	var fl := sim_light.fighters[0]
	sim_light.fighters[0].x = 200; sim_light.fighters[1].x = 900
	fl.stats.stamina = 400; fl.combat.stamina_delay = 0
	sim_light.step([UfeInputFrame.make(0,0,UfeInputFrame.LIGHT),UfeInputFrame.make()])
	check(fl.move_id == "light1" and int(fl.stats.stamina) == 400 and int(fl.combat.stamina_delay) == 0,"零耗轻击出招期间暂停恢复且不重置冷却")
	for _t in range(40): sim_light.step([UfeInputFrame.make(),UfeInputFrame.make()])
	check(fl.move_id.is_empty() and int(fl.stats.stamina) > 400,"零耗轻击收招回中立后立即恢复体力无需重等冷却")
	var sim_down := UfeContentDatabase.match_for("ultraman","zetton")
	var fd := sim_down.fighters[0]
	fd.enter("down", 20); fd.stats.stamina = 400; fd.combat.stamina_delay = 0
	for _t in range(10): sim_down.step([UfeInputFrame.make(),UfeInputFrame.make()])
	check(int(fd.stats.stamina) == 400 + 10 * UfeStaminaRules.ACTIVE_REGEN,"倒地过程中缓慢恢复体力")
	var sim_pause := UfeContentDatabase.match_for("ultraman","zetton")
	var fp := sim_pause.fighters[0]
	fp.stats.stamina = 500
	sim_pause.step([UfeInputFrame.make(0,0,UfeInputFrame.HEAVY),UfeInputFrame.make()])
	var paid_stamina := int(fp.stats.stamina)
	check(paid_stamina < 500 and int(fp.combat.stamina_delay) == UfeStaminaRules.RECOVERY_DELAY,"耗体重击消耗体力并重置恢复延迟")
	for _t in range(5): sim_pause.step([UfeInputFrame.make(),UfeInputFrame.make()])
	check(int(fp.stats.stamina) == paid_stamina,"耗体招式收招尚未满冷却期间不偷跑恢复")
	print("STAMINA_ECONOMY "+("PASS" if failed.is_empty() else "FAIL: "+str(failed)))
	quit(0 if failed.is_empty() else 1)
