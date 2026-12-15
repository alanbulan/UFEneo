class_name UfeBattleEffects
extends RefCounted

const REGISTRY := "res://content/presentation/phase3_projectiles.json"
const PALETTE := preload("res://presentation/effect_palette.gdshader")
const WHITE := [1, 1, 1, 1]

var clips: Dictionary = {}
var projectile_sprites: Array[Sprite2D] = []
var weapon_trails: Array[Sprite2D] = []
var attached_slots: Array[Array] = []
var status_overlays: Array[Sprite2D] = []
var _parent: Node2D
var _textures: Dictionary[String, Texture2D] = {}
var _projectile_history := UfeProjectileHistory.new()
var _attachment_history: Dictionary = {}


func setup(parent: Node2D) -> void:
	_parent = parent
	if FileAccess.file_exists(REGISTRY):
		clips = UfeContentDatabase.read_json(REGISTRY)


func add_fighter() -> void:
	attached_slots.append([_new_sprite()])
	status_overlays.append(_new_sprite())


func reset_match() -> void:
	_projectile_history.clear()
	_attachment_history.clear()
	for pool in [projectile_sprites, weapon_trails, status_overlays] + attached_slots:
		for sprite in pool:
			sprite.visible = false


func sync_chill(index: int, sprite: Sprite2D, point: Vector2, tick: int, amount: float) -> void:
	var overlay := status_overlays[index]
	overlay.visible = amount > 0.0 and sprite.visible and clips.has("fx_status_chill")
	if not overlay.visible:
		return
	var clip: Dictionary = clips.fx_status_chill
	var phase := UfeEffectTimeline.phase(clip, tick, bool(clip.get("loop", true)))
	_apply_frame(overlay, clip, phase, -1 if sprite.flip_h else 1, WHITE)
	overlay.position = point
	overlay.z_index = sprite.z_index + 1
	overlay.modulate.a = amount


func sync(simulation: UfeMatchDirector, origin: Vector2, attachments: Array[Array]) -> Array[Sprite2D]:
	_sync_projectiles(simulation, origin)
	_sync_trails(simulation, origin, attachments)
	var held: Array[Sprite2D] = []
	for index in range(attachments.size()):
		_sync_attachments(simulation.fighters[index], origin, attachments[index], attached_slots[index], held)
	return held


func _new_sprite() -> Sprite2D:
	var sprite := Sprite2D.new()
	var material := ShaderMaterial.new()
	material.shader = PALETTE
	sprite.material = material
	sprite.visible = false
	sprite.region_enabled = true
	_parent.add_child(sprite)
	return sprite


func _apply_frame(sprite: Sprite2D, clip: Dictionary, phase: int, facing: int, tint: Array, anchored: bool = true) -> void:
	var path: String = clip.texture
	if not _textures.has(path):
		_textures[path] = load(path)
	sprite.texture = _textures[path]
	var rect: Array = clip.rects[phase]
	sprite.region_rect = Rect2(rect[0], rect[1], rect[2], rect[3])
	if anchored:
		UfeEffectGeometry.apply_anchor(sprite, clip, rect, facing)
	else:
		sprite.offset = Vector2.ZERO
		sprite.flip_h = facing < 0
	sprite.scale = UfeEffectGeometry.scale_for(clip)
	var color := Color(float(tint[0]), float(tint[1]), float(tint[2]), float(tint[3]))
	(sprite.material as ShaderMaterial).set_shader_parameter("palette_tint", color)


func _sync_projectiles(simulation: UfeMatchDirector, origin: Vector2) -> void:
	while projectile_sprites.size() < simulation.projectiles.size():
		projectile_sprites.append(_new_sprite())
	for index in range(projectile_sprites.size()):
		var sprite := projectile_sprites[index]
		sprite.visible = not simulation.finished and index < simulation.projectiles.size()
		if not sprite.visible:
			continue
		var projectile: Dictionary = simulation.projectiles[index]
		if bool(projectile.get("beam", false)) or not clips.has(projectile.effect):
			sprite.visible = false
			continue
		var base: Dictionary = clips[projectile.effect]
		var clip := UfeEffectGeometry.variant(base, int(projectile.get("level", 1)))
		var facing := int(projectile.facing)
		@warning_ignore("integer_division")
		var phase: int = (int(projectile.age) / int(clip.ticks)) % clip.rects.size()
		_apply_frame(sprite, clip, phase, facing, projectile.get("color", WHITE))
		sprite.modulate.a = float(projectile.get("end_alpha", 1000)) / 1000.0
		sprite.position = origin + Vector2(int(projectile.x), -int(projectile.height))
		var diagonal := str(clip.get("orientation", "")) != "authored" and int(projectile.get("vy", 0)) < 0
		sprite.rotation = PI / 4 * (1 if facing > 0 else -1) if diagonal else 0.0
		sprite.scale *= UfeEffectGeometry.scale_for(projectile)
		sprite.z_index = 1 if bool(base.get("behind_fighter", false)) else 3


func _sync_attachments(fighter: UfeFighter, origin: Vector2, attachments: Array, slots: Array, held: Array[Sprite2D]) -> void:
	while slots.size() < attachments.size():
		slots.append(_new_sprite())
	for slot in range(slots.size()):
		var sprite: Sprite2D = slots[slot]
		sprite.visible = slot < attachments.size() and clips.has(attachments[slot].effect)
		if not sprite.visible:
			continue
		var attachment: Dictionary = attachments[slot]
		var clip: Dictionary = clips[attachment.effect]
		var facing := int(attachment.get("facing", fighter.facing))
		_apply_frame(sprite, clip, int(attachment.sprite) % clip.rects.size(), facing, attachment.get("color", WHITE))
		sprite.scale *= UfeEffectGeometry.scale_for(attachment)
		var behind := bool(attachment.get("behind_fighter", clip.get("behind_fighter", false)))
		sprite.z_index = int(attachment.get("z_index", 1 if behind else 3))
		sprite.position = origin + _attachment_point(fighter, attachment)
		if UfeBattleFraming.is_held_entity(attachment, clip):
			held.append(sprite)


func _attachment_point(fighter: UfeFighter, attachment: Dictionary) -> Vector2:
	return Vector2(fighter.x + int(attachment.anchor[0]) * fighter.facing, -fighter.height - int(attachment.anchor[1]))


func _sync_trails(simulation: UfeMatchDirector, origin: Vector2, attachments: Array[Array]) -> void:
	_projectile_history.sync(simulation)
	var entries: Array[Dictionary] = []
	if simulation.finished:
		_attachment_history.clear()
	else:
		_collect_projectile_trails(simulation, entries)
		_collect_attachment_trails(simulation, attachments, entries)
	while weapon_trails.size() < entries.size():
		weapon_trails.append(_new_sprite())
	for index in range(weapon_trails.size()):
		var sprite := weapon_trails[index]
		sprite.visible = index < entries.size()
		if not sprite.visible:
			continue
		var entry := entries[index]
		var clip: Dictionary = clips[entry.key]
		var phase_index := int(entry.get("legacy_index", index))
		var native := not entry.has("legacy_index")
		@warning_ignore("integer_division")
		var age_phase := UfeEffectTimeline.phase(clip, int(entry.age)) if native else int(entry.age) / int(clip.ticks)
		_apply_frame(sprite, clip, (age_phase + phase_index) % clip.rects.size(), int(entry.facing), entry.color, native)
		sprite.z_index = 1 if bool(clip.get("behind_fighter", false)) else 2
		sprite.position = origin + entry.point
		sprite.modulate.a = 0.35 + 0.15 * (phase_index % 4)


func _collect_projectile_trails(simulation: UfeMatchDirector, entries: Array[Dictionary]) -> void:
	var legacy_index := 0
	for projectile in simulation.projectiles:
		var pair_key := str(projectile.get("pair_trail_effect", ""))
		var tint: Array = projectile.get("color", WHITE)
		if clips.has(pair_key):
			for peer in simulation.projectiles:
				if int(peer.owner) != int(projectile.owner) or str(peer.move) != str(projectile.move):
					continue
				if str(peer.get("weapon_id", "")) != str(projectile.get("pair_trail_peer_id", "")):
					continue
				if int(peer.life) <= 0 or is_same(peer, projectile):
					continue
				@warning_ignore("integer_division")
				var midpoint := Vector2((int(projectile.x) + int(peer.x)) / 2, -(int(projectile.height) + int(peer.height)) / 2)
				entries.append({"key": pair_key, "point": midpoint, "age": projectile.age, "facing": projectile.facing, "color": tint})
				break
		var key := str(projectile.get("trail_effect", ""))
		if not clips.has(key):
			continue
		var legacy: bool = projectile.has("trail_points")
		var points: Array = projectile.trail_points if legacy else _projectile_history.points_for(projectile)
		for point in points:
			var position := Vector2(int(point[0]), -int(point[1]))
			var entry := {"key": key, "point": position, "age": projectile.age, "facing": projectile.facing, "color": tint}
			if legacy:
				entry.legacy_index = legacy_index
				legacy_index += 1
			entries.append(entry)


func _collect_attachment_trails(simulation: UfeMatchDirector, attachments: Array[Array], entries: Array[Dictionary]) -> void:
	var active := {}
	for index in range(attachments.size()):
		var fighter := simulation.fighters[index]
		for slot in range(attachments[index].size()):
			var attachment: Dictionary = attachments[index][slot]
			var trail := str(attachment.get("trail_effect", ""))
			if not clips.has(trail):
				continue
			var key := "%d/%d/%s/%s" % [index, slot, fighter.move_id, attachment.effect]
			active[key] = true
			if not _attachment_history.has(key):
				_attachment_history[key] = {"points": [], "sample_tick": simulation.tick - 2, "facing": fighter.facing}
			var row: Dictionary = _attachment_history[key]
			if int(row.facing) != fighter.facing:
				row.points.clear()
				row.facing = fighter.facing
			if simulation.tick - int(row.sample_tick) >= 2:
				row.points.push_front(_attachment_point(fighter, attachment))
				row.sample_tick = simulation.tick
				if row.points.size() > 5:
					row.points.resize(5)
			for point in row.points.slice(1):
				entries.append({"key": trail, "point": point, "age": fighter.move_tick, "facing": fighter.facing, "color": attachment.get("color", WHITE)})
	for key in _attachment_history.keys():
		if not active.has(key):
			_attachment_history.erase(key)
