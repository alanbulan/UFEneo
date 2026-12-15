class_name PixelVS
extends Control
signal sound_requested(id: String, owner: int)
## 位置由父容器分配；这里只对容器中的内容作0.36秒入场变换。
var age: float=0
var portraits: Array=[]
var symbol:=PixelArt.new("vs")
var row:=HBoxContainer.new()
var symbol_above:=false
var headroom:=0.0
var footroom:=0.0
var scale_factor:=1.0
const SIDE_PADDING:=4.0
const GAP:=6
var heights: Array=[144,166]
var intro_clips: Array=[{},{}]
var frame_atlases: Array=[[],[]]
func _init(ids: Array=["ultraman","zetton"], forms: Array=[]) -> void:
	size_flags_vertical=Control.SIZE_EXPAND_FILL
	size_flags_horizontal=Control.SIZE_EXPAND_FILL
	add_child(row)
	row.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(symbol)
	for i in range(2):
		var slot:=Control.new();slot.size_flags_horizontal=Control.SIZE_EXPAND_FILL;row.add_child(slot)
		slot.size_flags_vertical=Control.SIZE_SHRINK_CENTER
		var art:=PixelArt.new()
		var fighter_id:=str(ids[i])
		if i<forms.size():
			var display_id:=UfeFighterDisplay.resolved_id(fighter_id,str(forms[i]))
			if FileAccess.file_exists("res://assets/fighters/%s/animations/manifest.json"%display_id) and UfeFighterDisplay.model(display_id)!=null:
				fighter_id=display_id
		var texture: Texture2D=UfeFighterDisplay.model(fighter_id)
		# 同一像素倍率显示两个完整定稿：透明画布大小不参与人物身高匹配。
		var atlas:=AtlasTexture.new();atlas.atlas=texture
		var image:=texture.get_image();var bounds:=image.get_used_rect()
		atlas.region=bounds;art.texture=atlas
		art.set_meta("native_height",bounds.size.y)
		art.set_meta("foot_anchor",Vector2(texture.get_width()/2.0-bounds.position.x,bounds.size.y))
		art.set_meta("side_extents",Vector2(texture.get_width()/2.0-bounds.position.x,bounds.end.x-texture.get_width()/2.0))
		art.face_player(i)
		heights[i]=bounds.size.y
		slot.add_child(art);art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		portraits.append(art)
		# 有正式登场帧时在同一脚底锚点播放，仍保持两人的统一原生像素倍率。
		var manifest: Dictionary=UfeContentDatabase.read_json("res://assets/fighters/%s/animations/manifest.json"%fighter_id)
		if manifest.get("clips",{}).has("intro"):
			intro_clips[i]=manifest.clips.intro
			var clip: Dictionary=intro_clips[i]
			var clip_texture: Texture2D=load(clip.texture)
			var atlas_image: Image=clip_texture.get_image()
			for source_rect in clip.rects:
				var cached_frame:=AtlasTexture.new();cached_frame.atlas=clip_texture
				cached_frame.region=Rect2(source_rect[0],source_rect[1],source_rect[2],source_rect[3])
				frame_atlases[i].append(cached_frame)
			var extents:=Vector2.ZERO
			for index in range(clip.rects.size()):
				var rect: Array=clip.rects[index]
				var used:=atlas_image.get_region(Rect2i(rect[0],rect[1],rect[2],rect[3])).get_used_rect()
				@warning_ignore("integer_division")
				var anchor: Array=clip.anchors[index] if clip.has("anchors") else clip.get("anchor",[int(rect[2])/2,int(clip.anchor_y)])
				extents.x=maxf(extents.x,int(anchor[0])-used.position.x)
				extents.y=maxf(extents.y,used.end.x-int(anchor[0]))
				headroom=maxf(headroom,int(anchor[1])-used.position.y)
				footroom=maxf(footroom,used.end.y-int(anchor[1]))
			art.set_meta("side_extents",extents)
		else:
			headroom=maxf(headroom,bounds.size.y)
	resized.connect(_fit_pair)

func _fit_pair() -> void:
	if size.x<=0 or size.y<=0:return
	var total_width:=0.0
	for art in portraits:
		var sides: Vector2=art.get_meta("side_extents")
		total_width+=sides.x+sides.y
	var available:=size.x-2*GAP-4*SIDE_PADDING
	var native_height:=headroom+footroom
	var symbol_size:=symbol.texture.get_size()
	symbol_above=total_width<=available and total_width+symbol_size.x>available and size.y-native_height>=18
	if symbol_above:
		var height:=minf(symbol_size.y,size.y-native_height-4)
		symbol_size=(symbol_size*height/symbol_size.y).floor()
	else:
		available-=symbol_size.x
	symbol.size=symbol_size
	row.offset_top=symbol_size.y+4 if symbol_above else 0.0
	row.add_theme_constant_override("separation",2*GAP if symbol_above else 2*GAP+int(symbol_size.x))
	var ratio:=minf(available/maxf(total_width,1.0),(size.y-row.offset_top)/maxf(native_height,1.0))
	scale_factor=1.0 if ratio>=1 else 1.0/ceilf(1.0/maxf(ratio,0.01))
	for art in portraits:
		var sides: Vector2=art.get_meta("side_extents")
		var slot: Control=art.get_parent()
		slot.custom_minimum_size=Vector2(ceilf((sides.x+sides.y)*scale_factor)+2*SIDE_PADDING,ceilf((headroom+footroom)*scale_factor))

func _ready() -> void:
	_fit_pair()
	var shared_entry_played:bool=false
	for owner_index in range(intro_clips.size()):
		var clip:Dictionary=intro_clips[owner_index]
		for event in clip.get("audio_events",[]):
			if event.get("kind","")!="sound":continue
			var id:String=str(event.id)
			# entry是共用页面入场音；本人角色声仍按双方各自触发。
			if id=="entry":
				if shared_entry_played:continue
				shared_entry_played=true
			sound_requested.emit(id,owner_index)
func _process(delta: float) -> void:
	age+=delta
	var progress:=clampf(age/0.36,0,1)
	var eased:=1-pow(1-progress,3)
	for i in range(2):
		var art: PixelArt=portraits[i]
		if not intro_clips[i].is_empty():
			var clip: Dictionary=intro_clips[i];var total:=0
			for duration in clip.ticks:total+=int(duration)
			var tick:=mini(int(age*60),total-1);var index:=0
			for duration in clip.ticks:
				if tick<int(duration):break
				tick-=int(duration);index+=1
			index=mini(index,clip.rects.size()-1)
			art.texture=frame_atlases[i][index]
			var cell_width: int=int(clip.cell[0]) if clip.cell is Array else int(clip.cell)
			@warning_ignore("integer_division")
			var anchor: Array=clip.anchors[index] if clip.has("anchors") else clip.get("anchor",[cell_width/2,int(clip.anchor_y)])
			art.set_meta("foot_anchor",Vector2(int(anchor[0]),int(anchor[1])))
		var slot: Control=art.get_parent()
		var native: Vector2=art.texture.get_size()
		var display:=native*scale_factor
		var extents: Vector2=art.get_meta("side_extents")
		if art.flip_h:extents=Vector2(extents.y,extents.x)
		var center_x:=slot.size.x/2
		if scale_factor<1.0:center_x+=(extents.x-extents.y)*scale_factor/2
		var root_x:=clampf(center_x,extents.x*scale_factor+SIDE_PADDING,slot.size.x-extents.y*scale_factor-SIDE_PADDING)
		var base:=Vector2(root_x,slot.size.y-footroom*scale_factor)-art.displayed_foot_anchor()*scale_factor
		art.set_anchors_preset(Control.PRESET_TOP_LEFT)
		art.position=(base+Vector2((-1 if i==0 else 1)*slot.size.x*(1-eased),0)).round()
		art.size=display
		art.modulate.a=clampf(progress*3,0,1)
	symbol.pivot_offset=symbol.size/2
	var drop:=clampf((age-0.08)/0.24,0,1)
	symbol.scale=Vector2.ONE*lerpf(1.45,1.0,1-pow(1-drop,3))
	var left_slot: Control=portraits[0].get_parent()
	var rest:=Vector2((size.x-symbol.size.x)/2,0) if symbol_above else Vector2(left_slot.size.x+GAP,(size.y-symbol.size.y)/2)
	symbol.position=(rest-Vector2(0,36*(1-drop))).round()
	symbol.modulate=Color(1.7,1.7,1.7,1) if age>=0.26 and age<0.31 else Color.WHITE
