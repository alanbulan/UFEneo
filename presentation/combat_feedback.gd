class_name UfeCombatFeedback
extends Node2D
const PROJECTILE_EXPIRY = preload("res://presentation/projectile_expiry.gd")
## 事件每模拟tick消费一次；闪白由真实呈现帧推进，不受KO/暂停/命中停顿影响。
var clips: Dictionary = {}
var particles: Array = []
var flash: Array = [0,0]
var shake_ticks: int = 0
var shake_amp: int = 2
var shake_duration: int = 1
var last_tick: int = -1
var previous: Array = []
var shake := Vector2.ZERO
var projectile_observations:Array=[]
## 每个角色 definition.json 里登记的专属命中火花；按角色 id 缓存，命中时不读盘。
var spark_overrides:Dictionary={}
var crush_charge_overrides: Dictionary = {}
var crush_release_overrides: Dictionary = {}

func advance_flash(advance_fx: bool = true) -> Array:
	# 闪白按模拟 tick 计，呈现帧不再把它缩短。
	var flash_snapshot:=flash.duplicate()
	if advance_fx:advance_effects(1) # 保留既有离线消费者接口；主游戏显式传false。
	return flash_snapshot

func advance_effects(ticks: int, hold_shake: bool = false) -> void:
	if not hold_shake:
		shake_ticks=maxi(0,shake_ticks-maxi(0,ticks))
	for p in particles:p.age=int(p.age)+maxi(0,ticks)
	_compose_shake()

func reset_match() -> void:
	for p in particles:p.node.queue_free()
	particles.clear();projectile_observations.clear();previous.clear();spark_overrides.clear();crush_charge_overrides.clear();crush_release_overrides.clear()
	flash=[0,0];shake_ticks=0;shake_amp=2;shake_duration=1;last_tick=-1;shake=Vector2.ZERO

func _ready() -> void:
	z_index=5
	clips=UfeContentDatabase.read_json("res://content/presentation/impact_effects.json")
	# 旧命中名册优先；角色特效名册提供专属命中与终结的回退查询。
	clips.merge(UfeContentDatabase.read_json("res://content/presentation/phase3_projectiles.json"),false)

func spawn(id: String, x: int, height: int, tint: Array = [1,1,1,1], facing: int = 1) -> void:
	if not clips.has(id):return
	var s:=Sprite2D.new()
	var clip: Dictionary=clips[id]
	s.scale=UfeEffectGeometry.scale_for(clip)
	s.texture=load(clip.texture)
	s.region_enabled=true
	s.centered=false
	UfeEffectGeometry.apply_anchor(s,clip,clip.rects[0],facing)
	# 新普通火花使用生成的原色；原有专属/防御的材质路径保持。
	if not bool(clip.get("ordinary_melee_only",false)) or bool(clip.get("color_parameter",true)):
		var mat:=ShaderMaterial.new()
		mat.shader=preload("res://presentation/effect_palette.gdshader")
		mat.set_shader_parameter("palette_tint",Color(float(tint[0]),float(tint[1]),float(tint[2]),float(tint[3])))
		s.material=mat
	add_child(s)
	particles.append({"id":id,"node":s,"clip":clip,"age":0,"x":x,"height":height})

## 角色在自己的定义里登记 presentation.impact_sparks（light/medium/heavy/crush/guard）；
## 只换像素名，不换档位、不换判定。没登记的角色继续用共享火花。
func _fighter_spark(sim:UfeMatchDirector,player:int,kind:String,event:Dictionary,fb:Dictionary,default_id:String) -> String:
	var fighter_id:=str(sim.fighters[player].definition.id)
	if not spark_overrides.has(fighter_id):
		var data:Dictionary=UfeContentDatabase.read_json("res://content/fighters/%s/definition.json"%fighter_id)
		spark_overrides[fighter_id]=data.get("presentation",{}).get("impact_sparks",{})
	var overrides:Dictionary=spark_overrides[fighter_id]
	if overrides.is_empty():return default_id
	var key:=str(UfeImpactFeedbackPolicy.tier(event,str(fb.get("spark","")))) if kind=="hit" else "guard"
	var chosen:=str(overrides.get(key,""))
	return chosen if clips.has(chosen) else default_id

func _crush_charge_effect(sim: UfeMatchDirector, player: int) -> String:
	var fighter_id: String = str(sim.fighters[player].definition.id)
	if not crush_charge_overrides.has(fighter_id):
		var data: Dictionary = UfeContentDatabase.read_json("res://content/fighters/%s/definition.json" % fighter_id)
		crush_charge_overrides[fighter_id] = str(data.get("presentation", {}).get("crush_charge_effect", ""))
	var chosen: String = str(crush_charge_overrides[fighter_id])
	return chosen if (not chosen.is_empty() and clips.has(chosen)) else "crush_charge_pulse"

func _crush_release_effect(sim: UfeMatchDirector, player: int) -> String:
	var fighter_id: String = str(sim.fighters[player].definition.id)
	if not crush_release_overrides.has(fighter_id):
		var data: Dictionary = UfeContentDatabase.read_json("res://content/fighters/%s/definition.json" % fighter_id)
		crush_release_overrides[fighter_id] = str(data.get("presentation", {}).get("crush_release_effect", ""))
	var chosen: String = str(crush_release_overrides[fighter_id])
	return chosen if (not chosen.is_empty() and clips.has(chosen)) else ""

func _trigger_shake(amp: int, dur: int) -> void:
	if dur > shake_ticks or (dur == shake_ticks and amp > shake_amp):
		shake_ticks = dur
		shake_amp = maxi(amp, 1 if dur > 0 else 0)
		shake_duration = maxi(dur, 1)

func impact_id(sim:UfeMatchDirector,event:Dictionary) -> String:
	var fb:Dictionary=event.feedback
	var fallback:=str(fb.spark)
	var mapping:Dictionary=fb.get("projectile_impacts",{})
	if mapping.is_empty() or not bool(event.get("projectile",false)):
		var selected:=UfeImpactFeedbackPolicy.impact_id(event,fallback)
		return selected if clips.has(selected) else fallback
	var point:=Vector2i(int(event.x),int(event.height))
	var best_distance:float=INF
	var best_effect:String=""
	# 上次观察保留原弹体引用，命中后即使从模拟数组移除，仍能读到真实最终碰撞位置。
	for p in projectile_observations+sim.projectiles:
		if int(p.owner)!=int(event.player) or str(p.move)!=str(event.move) or not mapping.has(str(p.effect)):continue
		if not bool(p.get("connected",false)):continue
		var box:=UfeMatchDirector.projectile_box(p)
		if not box.grow(1).has_point(point):continue
		var distance:float=Vector2(box.get_center()).distance_squared_to(Vector2(point))
		if distance<best_distance:
			best_distance=distance
			best_effect=str(p.effect)
	if not best_effect.is_empty():return str(mapping[best_effect])
	# 出生同tick即接触的弹体没有上一帧引用；只读本tick实际发射帧的显示字段。
	var f:=sim.fighters[int(event.player)]
	var move:Dictionary=f.definition.moves.get(str(event.move),{})
	var shots:Array=[]
	if f.move_id==str(event.move) and not move.get("frames",[]).is_empty():
		shots=move.frames[clampi(f.move_tick-1,0,move.frames.size()-1)].get("shots",[]).duplicate()
	if move.has("projectile"):shots.append(move.projectile)
	for shot in shots:
		var effect:=str(shot.get("effect",""))
		if not mapping.has(effect):continue
		var at:Array=shot.get("spawn",[45,75])
		var x:int=f.x+f.facing*(int(at[0])+int(shot.get("speed",8)))
		var y:int=f.height+int(at[1])+int(shot.get("vy",0))
		var distance:float=Vector2(x,y).distance_squared_to(Vector2(point))
		if distance<best_distance:
			best_distance=distance
			best_effect=effect
	return str(mapping.get(best_effect,fallback))

func finish(sim:UfeMatchDirector,event:Dictionary,fb:Dictionary,trigger:String) -> void:
	if fb.has("finish_effect"):
		if str(fb.get("finish_trigger","hit"))!=trigger:return
		var key:=str(fb.finish_effect)
		if not key.is_empty():spawn(key,int(event.x),int(event.height),[1,1,1,1],sim.fighters[int(event.player)].facing)
	elif trigger=="hit" or int(sim.fighters[1-int(event.player)].stats.hp)==0:
		spawn("explosion",int(event.x),int(event.height) if trigger=="hit" else 40)

func sync(sim: UfeMatchDirector, camera_x: int, camera_y: int, animation_manifests: Array = []) -> void:
	if last_tick!=sim.tick:
		if last_tick>=0:
			for i in range(2):flash[i]=maxi(0,int(flash[i])-1)
		last_tick=sim.tick
		for e in sim.events:
			var kind:=str(e.kind)
			if kind in ["hit","block"] and e.has("feedback"):
				var fb: Dictionary=e.feedback
				var tint:Array=fb.get("block_color",fb.get("color",[1,1,1,1])) if kind=="block" else fb.get("color",[1,1,1,1])
				var default_spark:=str(fb.block_spark) if kind=="block" else impact_id(sim,e)
				spawn(_fighter_spark(sim,int(e.player),kind,e,fb,default_spark),int(e.x),int(e.height),tint,int(e.get("effect_facing",sim.fighters[int(e.player)].facing)))
				if kind=="hit":
					flash[1-int(e.player)]=clampi(int(fb.get("flash",2)),1,3)
					var amp := int(fb.get("shake",0))
					var dur := int(fb.get("shake_ticks", amp))
					_trigger_shake(amp, dur)
					var hit_move := str(e.get("move", ""))
					if hit_move in ["crush_charge_2", "crush_charge_3"]:
						var hit_attacker: UfeFighter = sim.fighters[int(e.player)]
						var hit_defender: UfeFighter = sim.fighters[1 - int(e.player)]
						spawn("dust", hit_defender.x, 0, [1, 1, 1, 1], -hit_attacker.facing)
						if hit_move == "crush_charge_3":
							var hit_release_fx := _crush_release_effect(sim, int(e.player))
							if not hit_release_fx.is_empty():
								spawn(hit_release_fx, int(e.x), int(e.height), [1, 1, 1, 1], hit_attacker.facing)
					if hit_move == "special3" or int(sim.fighters[1-int(e.player)].stats.hp)==0:
						finish(sim,e,fb,"hit")
			elif kind in ["weapon_launch","weapon_return","reveal","reveal_block"] and e.has("effect"):
				spawn(str(e.effect),int(e.x),int(e.height),[1,1,1,1],int(e.get("effect_facing",1)))
			elif kind=="throw_slam":
				spawn("dust",int(e.x),0)
				shake_ticks=4
				var move:Dictionary=sim.fighters[int(e.player)].definition.moves.get(str(e.get("move","")),{})
				var fb:Dictionary=move.get("feedback",{})
				if not str(fb.get("slam_spark","")).is_empty():spawn(str(fb.slam_spark),int(e.x),int(e.height),fb.get("color",[1,1,1,1]),sim.fighters[int(e.player)].facing)
				if fb.has("finish_effect") or int(sim.fighters[1-int(e.player)].stats.hp)==0:finish(sim,e,fb,"throw_slam")
			elif kind in ["projectile_block","projectile_absorb","projectile_reflect"]:
				var f:=sim.fighters[int(e.player)]
				spawn(str(e.get("guard_effect","impact_guard")),int(e.get("x",f.x+f.facing*35)),int(e.get("height",f.height+80)),[1,1,1,1],int(e.get("effect_facing",1)))
		for i in range(2):
			var charger: UfeFighter = sim.fighters[i]
			if charger.state != "crush_charge":
				continue
			var hold: int = charger.motion.crush_hold
			var trigger := false
			if hold >= 32:
				trigger = (hold == 32) or (charger.state_tick % 4 == 0)
			elif hold >= 20:
				trigger = (hold == 20) or (charger.state_tick % 6 == 0)
			else:
				trigger = (hold == 4) or (charger.state_tick % 8 == 0)
			if hold == 20:
				spawn("dust", charger.x, 0, [1, 1, 1, 1], charger.facing)
				_trigger_shake(2, 4)
			elif hold == 32:
				spawn("dust", charger.x, 0, [1, 1, 1, 1], charger.facing)
				_trigger_shake(3, 6)
			if not trigger:
				continue
			for existing_variant: Variant in particles:
				var existing: Dictionary = existing_variant as Dictionary
				if int(existing.get("track_crush_player", -1)) == i:
					existing["age"] = UfeEffectTimeline.length(existing["clip"] as Dictionary)
					if existing.has("node") and existing["node"] is Sprite2D:
						(existing["node"] as Sprite2D).visible = false
			var fx_id := _crush_charge_effect(sim, i)
			var point := _crush_charge_power_point(charger, i, animation_manifests)
			var tint: Array = [1.0, 0.82, 0.35, 1.0] if fx_id == "crush_charge_pulse" else ([1.0, 0.96, 0.88, 1.0] if hold >= 32 else [1.0, 1.0, 1.0, 1.0])
			spawn(fx_id, charger.x + charger.facing * point.x, charger.height + point.y, tint, charger.facing)
			if not particles.is_empty():
				particles.back()["track_crush_player"] = i
		for i in range(2):
			var attacker: UfeFighter = sim.fighters[i]
			if sim.hitstop > 0 or attacker.state != "attack" or not (attacker.move_id in ["crush", "crush_charge_2", "crush_charge_3"]):
				continue
			var release_spec: Dictionary = _crush_release_spec(i, animation_manifests)
			var release_tick: int = int(release_spec.get("tick", 12))
			var release_pt: Vector2i = release_spec.get("point", Vector2i(78, 84)) as Vector2i
			if attacker.move_tick == 8:
				spawn("dust", attacker.x, 0, [1, 1, 1, 1], attacker.facing)
				if attacker.move_id == "crush_charge_2":
					_trigger_shake(2, 3)
				elif attacker.move_id == "crush_charge_3":
					_trigger_shake(3, 4)
			elif attacker.move_tick == release_tick:
				var release_fx := _crush_release_effect(sim, i)
				if not release_fx.is_empty():
					spawn(release_fx, attacker.x + attacker.facing * release_pt.x, attacker.height + release_pt.y, [1, 1, 1, 1], attacker.facing)
				if attacker.move_id in ["crush_charge_2", "crush_charge_3"]:
					spawn("dust", attacker.x + attacker.facing * 24, 0, [1, 1, 1, 1], attacker.facing)
				if attacker.move_id == "crush":
					_trigger_shake(2, 4)
				elif attacker.move_id == "crush_charge_2":
					_trigger_shake(3, 6)
				else:
					_trigger_shake(5, 8)
		for i in range(2):
			var f:=sim.fighters[i]
			if previous.size()==2:
				var old: Dictionary=previous[i]
				if (int(old.height)>0 and f.height==0) or (f.state=="down" and old.state!="down"):
					spawn("dust",f.x,0)
					if f.state in ["down","bounce"]:shake_ticks=maxi(shake_ticks,3)
		previous=[]
		for f in sim.fighters:previous.append({"height":f.height,"state":f.state})
		for expired in PROJECTILE_EXPIRY.collect(projectile_observations,sim.projectiles,clips,sim.finished):
			spawn(str(expired.id),int(expired.x),int(expired.height),[1,1,1,1],int(expired.facing))
		projectile_observations=sim.projectiles.duplicate()
	for p in particles:
		var clip: Dictionary=p.clip
		var track_owner: int = int(p.get("track_crush_player", -1))
		if track_owner >= 0 and track_owner < sim.fighters.size():
			var tracked_fighter: UfeFighter = sim.fighters[track_owner]
			if tracked_fighter.state != "crush_charge":
				p.age = UfeEffectTimeline.length(clip)
			else:
				var tracked_pt := _crush_charge_power_point(tracked_fighter, track_owner, animation_manifests)
				p.x = tracked_fighter.x + tracked_fighter.facing * tracked_pt.x
				p.height = tracked_fighter.height + tracked_pt.y
				p.node.flip_h = tracked_fighter.facing < 0
		if int(p.age)>=UfeEffectTimeline.length(clip):
			p.node.queue_free()
			continue
		var index:=UfeEffectTimeline.phase(clip,int(p.age),false)
		var r: Array=clip.rects[index]
		p.node.region_rect=Rect2(r[0],r[1],r[2],r[3])
		UfeEffectGeometry.apply_anchor(p.node,clip,r,-1 if p.node.flip_h else 1)
		p.node.position=Vector2(int(p.x)-camera_x+320,304-int(p.height)+camera_y)
	particles=particles.filter(func(p):return int(p.age)<UfeEffectTimeline.length(p.clip))
	_compose_shake()

func _crush_release_spec(fighter_index: int, animation_manifests: Array) -> Dictionary:
	var fallback := {"tick": 12, "point": Vector2i(78, 84)}
	if fighter_index >= 0 and fighter_index < animation_manifests.size():
		var manifest_variant: Variant = animation_manifests[fighter_index]
		if manifest_variant is Dictionary:
			var clips_variant: Variant = (manifest_variant as Dictionary).get("clips", {})
			if clips_variant is Dictionary:
				var clip_variant: Variant = (clips_variant as Dictionary).get("crush", {})
				if clip_variant is Dictionary:
					var clip_dict: Dictionary = clip_variant as Dictionary
					var tick: int = int(clip_dict.get("crush_release_tick", 12))
					var pt_variant: Variant = clip_dict.get("crush_release_point", [])
					if pt_variant is Array and (pt_variant as Array).size() >= 2:
						var pt_arr: Array = pt_variant as Array
						return {"tick": tick, "point": Vector2i(int(pt_arr[0]), int(pt_arr[1]))}
					return {"tick": tick, "point": Vector2i(78, 84)}
	return fallback

func _crush_charge_power_point(f: UfeFighter, fighter_index: int, animation_manifests: Array) -> Vector2i:
	# 蓄力闪烁点随当前 crush_charge 整帧的头标中心走；旧数组只作未登记角色的回退。
	var fallback: Array = [[32, 126], [38, 124], [50, 104]]
	var hold := f.motion.crush_hold
	var frame_index := 0 if hold < 20 else 1 if hold < 32 else 2
	if fighter_index >= 0 and fighter_index < animation_manifests.size():
		var manifest_variant: Variant = animation_manifests[fighter_index]
		if manifest_variant is Dictionary:
			var clips_variant: Variant = manifest_variant.get("clips", {})
			if clips_variant is Dictionary:
				var clip_variant: Variant = clips_variant.get("crush_charge", {})
				if clip_variant is Dictionary:
					var points_variant: Variant = clip_variant.get("power_points", [])
					if points_variant is Array and frame_index < points_variant.size():
						var point_variant: Variant = points_variant[frame_index]
						if point_variant is Array and point_variant.size() >= 2:
							return Vector2i(int(point_variant[0]), int(point_variant[1]))
	var point: Array = fallback[frame_index]
	return Vector2i(int(point[0]), int(point[1]))

func _compose_shake() -> void:
	if shake_ticks<=0:
		shake=Vector2.ZERO
		return
	@warning_ignore("integer_division") # 震屏幅度按剩余 tick 取整衰减。
	var amp := maxi(1, shake_amp * shake_ticks / maxi(1, shake_duration))
	var shake_dir := 1 if shake_ticks%2==0 else -1
	@warning_ignore("integer_division") # 竖向震屏取半像素整数。
	shake=Vector2(shake_dir*amp, shake_dir*maxi(0, amp/2))
