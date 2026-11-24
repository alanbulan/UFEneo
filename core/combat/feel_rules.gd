class_name UfeFeelRules
extends RefCounted
## 全角色共用的手感分档。招式 JSON 仍是逐帧真源；这里只改模板复制出来的
## 硬直/推退/停顿，并给出普通技接必杀的取消路线。不按角色名分支。
const REVISION := 6
const GLOBAL_DAMAGE_PERCENT := 20
const WAKE_INVULNERABLE_TICKS := 28
const AIR_TECH_INVULNERABLE_TICKS := 18
const COMBO_ESCAPE_HITS := 8
const HIT_LOCK_ESCAPE_TICKS := 140
const ESCAPE_BLOWBACK_VX := 5
const ESCAPE_BLOWBACK_VY := 13
const ESCAPE_BLOWBACK_INVULNERABLE_TICKS := 36
## 站立 O（crush）点按不足 4 tick：按下的同一 tick 出原招，不延迟。
## 连续按住满 4 tick 才离开已走出的起手，进入蓄力。
const CRUSH_TAP_TICKS := 4
const CRUSH_HOLD_TIER2 := 20
const CRUSH_HOLD_AUTO := 40
## 满档仍是破防。对方正在防御时进入更长的破防硬直，不改成击倒。
const CRUSH_BREAK_TICKS := 50
const SCALE_START := 3
const SCALE_NUMERATOR := 90
const SCALE_FLOOR := 30

static func simulation_data() -> Array:
	return [REVISION, GLOBAL_DAMAGE_PERCENT, WAKE_INVULNERABLE_TICKS, AIR_TECH_INVULNERABLE_TICKS, COMBO_ESCAPE_HITS, HIT_LOCK_ESCAPE_TICKS, ESCAPE_BLOWBACK_VX, ESCAPE_BLOWBACK_VY, ESCAPE_BLOWBACK_INVULNERABLE_TICKS]

static func scaled_damage(raw: int) -> int:
	if raw <= 0:
		return 0
	@warning_ignore("integer_division") # 全局伤害统一按百分比整数下取整，最低保留 1 点。
	return maxi(1, raw * GLOBAL_DAMAGE_PERCENT / 100)

static func scaled_stamina_cost(move_id: String, raw: int) -> int:
	if raw <= 0 or move_id in ["burst", "taunt"]:
		return raw
	if move_id in ["special", "special2", "special3", "super_special3", "air_special"]:
		return clampi(raw * 5, 160, 320)
	if move_id.begins_with("motion_") or move_id in ["pulse", "low_pulse", "air_pulse", "ranged_forward"]:
		return clampi(raw * 5, 140, 240)
	return clampi(raw * 3, 75, 140)

# 初速按本游戏尺度取：走路 2px/tick、轻击打距约 70px。
# 报告里的 6/10 滑完是 21/55px，会把轻击连段和防反带出判定，所以改成 4/5/6。
const _LIGHT := {
	"hitstop": 7, "block_adv": 1, "hit_adv": 5, "push": 4,
	"shake": 2, "shake_ticks": 6, "flash": 2, "weight": "light",
}
const _MEDIUM := {
	"hitstop": 9, "block_adv": 0, "hit_adv": 6, "push": 5,
	"shake": 4, "shake_ticks": 8, "flash": 2, "weight": "heavy",
}
const _HEAVY := {
	"hitstop": 12, "block_adv": -3, "hit_adv": 4, "push": 6,
	"shake": 6, "shake_ticks": 12, "flash": 3, "weight": "heavy",
}
const _SPECIAL := {
	"hitstop": 14, "block_adv": -4, "hit_adv": 2, "push": 6,
	"shake": 6, "shake_ticks": 12, "flash": 3, "weight": "heavy",
}
const _SUPER := {
	"hitstop": 16, "block_adv": -6, "hit_adv": 4, "push": 8,
	"shake": 6, "shake_ticks": 14, "flash": 3, "weight": "heavy",
}

const NORMAL_ROUTES := ["motion_236", "motion_623", "motion_214", "motion_22", "motion_41236", "special", "special2", "special3"]
const SPECIAL_ROUTES := ["special", "special2", "special3"]

static var _tiers: Dictionary = {}
static var _normals: Dictionary = {}

static func _ensure() -> void:
	if not _tiers.is_empty():
		return
	var groups := {
		"light1": _LIGHT, "light2": _LIGHT, "crouch_light": _LIGHT, "crouch_light2": _LIGHT,
		"dash_light": _LIGHT, "diagonal_light": _LIGHT, "vertical_light": _LIGHT, "chase_light1": _LIGHT,
		"light3": _MEDIUM, "light4": _MEDIUM, "sweep": _MEDIUM,
		"heavy": _HEAVY, "heavy2": _HEAVY, "heavy3": _HEAVY, "axe_kick": _HEAVY,
		"light5": _HEAVY, "spin_heavy": _HEAVY, "launcher": _HEAVY, "dash_heavy": _HEAVY,
		"crush": _HEAVY, "slide": _HEAVY, "tackle": _HEAVY, "diagonal_heavy": _HEAVY,
		"vertical_heavy": _HEAVY, "dive": _HEAVY, "wake_mid": _HEAVY, "wake_low": _HEAVY,
		"back_counter": _HEAVY, "guard_counter": _HEAVY, "dodge_counter": _HEAVY,
		"air_crush": _HEAVY, "chase_end": _HEAVY, "chase_light2": _HEAVY,
		"motion_236": _SPECIAL, "motion_623": _SPECIAL, "motion_214": _SPECIAL,
		"motion_22": _SPECIAL, "motion_41236": _SPECIAL, "pulse": _SPECIAL, "low_pulse": _SPECIAL,
		"air_pulse": _SPECIAL, "ranged_forward": _SPECIAL, "special": _SPECIAL,
		"special2": _SPECIAL, "air_special": _SPECIAL,
		"special3": _SUPER,
	}
	_tiers = groups
	for id in ["light1", "light2", "light3", "light4", "light5", "heavy", "heavy2", "heavy3", "axe_kick", "crouch_light", "crouch_light2", "sweep", "spin_heavy", "launcher", "dash_light", "dash_heavy", "crush", "slide", "tackle", "wake_low", "wake_mid", "diagonal_light", "vertical_light", "diagonal_heavy", "vertical_heavy"]:
		_normals[id] = true

static func tier(move_id: String) -> Dictionary:
	_ensure()
	return _tiers.get(move_id, {})

static func allows_route(move_id: String, target: String) -> bool:
	_ensure()
	if move_id.is_empty() or target.is_empty() or move_id == target:
		return false
	if _normals.has(move_id):
		return target in NORMAL_ROUTES
	if move_id.begins_with("motion_"):
		return target in SPECIAL_ROUTES
	return false

## 第 3 下起每下 ×0.9，整数百分比，下限 30。
static func scale_percent(hit_index: int) -> int:
	if hit_index < SCALE_START:
		return 100
	var percent := 100
	for _i in range(hit_index - (SCALE_START - 1)):
		@warning_ignore("integer_division") # 整数百分比连段补正，向下取整。
		percent = maxi(SCALE_FLOOR, percent * SCALE_NUMERATOR / 100)
	return percent

static func default_body_radius(template: String, target_height: int) -> int:
	if template == "biped_tail":
		var tail_height := target_height if target_height > 0 else 190
		return clampi(int(round(float(tail_height) * 0.26)), 46, 56)
	var height := target_height if target_height > 0 else 170
	return clampi(int(round(float(height) * 0.17)), 28, 40)

## 只改内存中的招式副本。模板值（受击 20 / 防御 12 / 推退 8）换成档位；
## 已经写过的推退距离换成初速，使滑动距离仍接近原作者写的像素。
static func apply_move(move: Dictionary) -> void:
	if bool(move.get("_feel_applied", false)):
		return
	move["_feel_applied"] = true
	var id := str(move.get("id", ""))
	if int(move.get("damage", 0)) > 0:
		move["damage"] = scaled_damage(int(move["damage"]))
	if int(move.get("chip_damage", 0)) > 0:
		move["chip_damage"] = scaled_damage(int(move["chip_damage"]))
	var hit_groups_raw: Variant = move.get("hit_groups", null)
	if hit_groups_raw is Dictionary and not (hit_groups_raw as Dictionary).is_empty():
		var hit_groups: Dictionary = (hit_groups_raw as Dictionary).duplicate(true)
		for group_key: Variant in hit_groups:
			var group_entry: Variant = hit_groups[group_key]
			if group_entry is Dictionary:
				var gdict: Dictionary = group_entry as Dictionary
				if int(gdict.get("damage", 0)) > 0:
					gdict["damage"] = scaled_damage(int(gdict["damage"]))
				if int(gdict.get("chip_damage", 0)) > 0:
					gdict["chip_damage"] = scaled_damage(int(gdict["chip_damage"]))
		move["hit_groups"] = hit_groups
	var frames_raw: Variant = move.get("frames", null)
	if frames_raw is Array:
		var frames: Array = frames_raw as Array
		for f_var: Variant in frames:
			if not (f_var is Dictionary):
				continue
			var fdict: Dictionary = f_var as Dictionary
			var shots_raw: Variant = fdict.get("shots", null)
			if not (shots_raw is Array):
				continue
			for s_var: Variant in (shots_raw as Array):
				if not (s_var is Dictionary):
					continue
				var sdict: Dictionary = s_var as Dictionary
				var ov_raw: Variant = sdict.get("hit_overrides", null)
				if ov_raw is Dictionary:
					var ov: Dictionary = ov_raw as Dictionary
					if int(ov.get("damage", 0)) > 0:
						ov["damage"] = scaled_damage(int(ov["damage"]))
					if int(ov.get("chip_damage", 0)) > 0:
						ov["chip_damage"] = scaled_damage(int(ov["chip_damage"]))
	if move.has("stamina_cost") and int(move["stamina_cost"]) > 0:
		move["stamina_cost"] = scaled_stamina_cost(id, int(move["stamina_cost"]))
	var row := tier(id)
	if not row.is_empty():
		var feedback: Dictionary = move.get("feedback", {}).duplicate(true)
		feedback["hitstop"] = int(row.hitstop)
		feedback["blockstop"] = maxi(3, int(row.hitstop) - 2)
		feedback["shake"] = int(row.shake)
		feedback["shake_ticks"] = int(row.shake_ticks)
		feedback["flash"] = int(row.flash)
		feedback["impact_weight"] = str(row.weight)
		move["feedback"] = feedback
		var recovery := _recovery_after_first_hit(move)
		if recovery >= 0 and int(move.get("hitstun", -1)) == 20 and int(move.get("blockstun", -1)) == 12:
			move["blockstun"] = maxi(4, recovery + int(row.block_adv))
			move["hitstun"] = maxi(int(move.blockstun) + 2, recovery + int(row.hit_adv))
	if str(move.get("kind", "")) == "throw":
		return
	var push := int(move.get("pushback", 0))
	if push <= 0:
		return
	if not row.is_empty() and (push == 8 or push == int(row.push)):
		move["pushback"] = int(row.push)
	else:
		move["pushback"] = _speed_for_distance(push)

static func crush_charge_tier(hold: int) -> int:
	if hold >= CRUSH_HOLD_AUTO:
		return 3
	if hold >= CRUSH_HOLD_TIER2:
		return 2
	return 1

## 1 档就是原来的 crush。2、3 档从它复制，伤害 140% / 180%，停顿和推退各升一档。
static func ensure_crush_charge(moves: Dictionary) -> void:
	if moves.has("crush_charge_2") or not moves.has("crush"):
		return
	var base: Dictionary = moves["crush"]
	var rows := [
		{"tier": 2, "num": 14, "hitstop": 14, "block_adv": -4, "hit_adv": 2, "push": 8, "shake": 6, "shake_ticks": 14, "flash": 3, "break": 0},
		{"tier": 3, "num": 18, "hitstop": 16, "block_adv": -6, "hit_adv": 4, "push": 10, "shake": 8, "shake_ticks": 16, "flash": 4, "break": CRUSH_BREAK_TICKS},
	]
	for row in rows:
		var move: Dictionary = base.duplicate(true)
		var id := "crush_charge_%d" % int(row.tier)
		move["id"] = id
		move["display_name"] = "超重击%d档" % int(row.tier)
		move["unblockable"] = bool(base.get("unblockable", true))
		move["launch"] = false
		move["bounce"] = false
		move["knockdown"] = false
		move["energy_cost"] = 0
		if int(row.break) > 0:
			move["enhanced_guard_break"] = int(row.break)
		@warning_ignore("integer_division")
		move["damage"] = maxi(1, int(base.get("damage", 100)) * int(row.num) / 10)
		move["pushback"] = int(row.push)
		var recovery := _recovery_after_first_hit(move)
		if recovery >= 0:
			var blockstun := maxi(4, recovery + int(row.block_adv))
			move["blockstun"] = blockstun
			move["hitstun"] = maxi(blockstun + 2, recovery + int(row.hit_adv))
		var feedback: Dictionary = move.get("feedback", {}).duplicate(true)
		feedback["hitstop"] = int(row.hitstop)
		feedback["blockstop"] = maxi(3, int(row.hitstop) - 2)
		feedback["shake"] = int(row.shake)
		feedback["shake_ticks"] = int(row.shake_ticks)
		feedback["flash"] = int(row.flash)
		feedback["impact_weight"] = "heavy"
		move["feedback"] = feedback
		move["_feel_applied"] = true
		moves[id] = move

static func block_push(hit_push: int) -> int:
	if hit_push <= 0:
		return 0
	@warning_ignore("integer_division") # 被防推退按 1.3 倍整数取整。
	return maxi(hit_push, hit_push * 13 / 10)

static func _recovery_after_first_hit(move: Dictionary) -> int:
	var frames: Array = move.get("frames", [])
	for index in range(frames.size()):
		var boxes: Array = frames[index].get("hitboxes", [])
		if not boxes.is_empty():
			return frames.size() - index - 1
	return -1

## 最小初速，使 1+2+…+k 不小于原来的一次性推退距离。
static func _speed_for_distance(distance: int) -> int:
	var speed := 1
	@warning_ignore("integer_division") # 连续整数求和 n*(n+1)/2 必为整数。
	while speed < 18 and speed * (speed + 1) / 2 < distance:
		speed += 1
	return speed
