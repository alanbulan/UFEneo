extends SceneTree
var failures: Array[String]=[]
func check(ok: bool,message: String) -> void:
	if not ok:failures.append(message)
func _initialize() -> void:call_deferred("run")
func run() -> void:
	root.size=Vector2i(640,360)
	var front:=UfeFrontEnd.new();root.add_child(front)
	front.open("title")
	await process_frame
	var covers: Array=front.content.find_children("*","TextureRect",true,false).filter(func(n):return n.texture!=null and n.texture.resource_path=="res://assets/ui/title-cover/ensemble.png")
	check(covers.size()==1,"标题页使用唯一完整群像封面")
	for cover in covers:check(not cover.flip_h and cover.scale==Vector2.ONE,"标题完整群像保持原生朝向")
	for page in ["vs","select"]:
		front.open(page)
		for frame in range(6):await process_frame
		var players: Array=[]
		for node in front.content.find_children("*","TextureRect",true,false):
			if node.has_meta("display_player"):players.append(node)
		check(players.size()==2,page+"必须登记双人显示朝向")
		for player in range(players.size()):
			check(players[player].get_meta("display_player")==player,page+"左右玩家顺序")
			check(players[player].flip_h==(player==1),page+"右侧必须面朝左、左侧必须面朝右")
			check(players[player].scale==Vector2.ONE,page+"镜像不得使用负缩放移动容器")
		if page=="select":
			var features: Dictionary=UfeContentDatabase.read_json("res://content/presentation/supers.json")
			var locked:=PixelPanel.NEO_THEME.get_icon("locked","NeoKit")
			check(front.category=="playable" and front.model.filtered.size()>1,"首屏应为开放名单")
			for fighter_id in ["mother-of-ultra","ultraman-king","ultraman-justice","ultraman-gaia","ultraman-zero","ultraman-ace"]:
				for player in range(2):
					front.choose(player,front.model.index_of(fighter_id))
					var feature: PixelArt=front.previews[player].art
					check(feature.texture.resource_path==features[fighter_id].portrait and feature.flip_h==((player==1)!=(fighter_id!="ultraman-ace")),"换人后封面应面向对手 "+fighter_id+" "+str(player+1))
			var choice: PixelChoice=front.form_choices[1]
			check(choice.caption.get_global_rect().end.x<choice.arrow.get_global_rect().position.x,"形态文字与箭头有独立空间")
			front.form_choices[0].show_popup()
			await process_frame
			choice.show_popup()
			for frame in range(3):await process_frame
			check(not front.form_choices[0].popup.visible and PixelChoice.active_choice==choice,"两侧切换时只有新菜单持有输入")
			check(choice.popup.visible and choice.arrow.texture==choice.theme.get_icon("d8","NeoKit"),"弹出选项时箭头向上")
			choice.popup.hide()
			await process_frame
			check(not choice.popup.visible and choice.arrow.texture==choice.theme.get_icon("d2","NeoKit") and PixelChoice.active_choice==null,"收起选项时恢复箭头并释放输入")
			front.handle_key(KEY_X)
			check(front.active_player==0,"切换玩家与鼠标选择同步")
			for index in range(front.model.filtered.size()):
				var fighter_id:=str(front.model.filtered[index].id)
				front.choose(0,index)
				var display_id:=UfeFighterDisplay.resolved_id(fighter_id,front.selected_forms[0])
				var image: Texture2D=front.previews[0].art.texture
				check(not front.confirm_buttons[0].disabled and front.previews[0].current_form==display_id,"形态和确认状态应一致 "+fighter_id)
				check(image!=null and image!=locked and UfeFighterDisplay.portrait(display_id)!=locked,"已开放角色头像不可为锁 "+fighter_id)
				if features.has(fighter_id) and not features.has(display_id):
					check(image.resource_path==features[fighter_id].portrait,"共用本人头像的外观应展示本人立绘 "+fighter_id)
				elif features.has(display_id):
					check(image.resource_path==features[display_id].portrait,"应使用当前身份的大图 "+display_id)
			front.handle_key(KEY_TAB)
			check(front.model.filtered.size()==front.model.entries.size(),"Tab 能打开完整名册")
			front.series="missing-series"
			front._filter()
			front.handle_key(KEY_D)
			front.handle_key(KEY_J)
			check(front.grid.loaded_cells==0 and not front.confirmed[0] and front.confirm_buttons[0].disabled,"空筛选不能确认之前的角色")
		if page=="vs":
			var vs: PixelVS=front.content.get_child(1)
			vs.age=1;vs._process(0)
			var right: PixelArt=vs.portraits[1]
			var slot: Control=right.get_parent()
			var factor:=right.size.x/right.texture.get_width()
			var foot:=right.position+right.displayed_foot_anchor()*factor
			check(foot.is_equal_approx(Vector2(slot.size.x/2,slot.size.y)),"VS翻转后脚底仍在容器底部中央")
			var before:=foot
			right.flip_h=false;vs._process(0)
			foot=right.position+right.displayed_foot_anchor()*factor
			check(before.is_equal_approx(foot),"VS镜像前后脚底锚点不能漂移")
			right.face_player(1)
	for pair in [["eleking","black_king"],["ex_gomora","neronga"],["ultraman-zero","neronga"],["neronga","ultraman"]]:
		front.selections=pair
		front.selected_forms=["default","default"]
		front.vs_age=0
		front.open("vs")
		for frame in range(4):await process_frame
		var versus: PixelVS=front.content.get_child(1)
		check(versus.scale_factor==(0.5 if pair[0] in ["eleking","ex_gomora"] else 1.0),"VS按双方整段占宽确定比例 "+str(pair))
		for tick in range(22,72):
			versus.age=tick/60.0
			versus._process(0)
			var previous_end:=versus.global_position.x
			for feature: PixelArt in versus.portraits:
				var factor:=feature.size.x/feature.texture.get_width()
				var foot:=feature.global_position+feature.displayed_foot_anchor()*factor
				var sides: Vector2=feature.get_meta("side_extents")
				if feature.flip_h:sides=Vector2(sides.y,sides.x)
				var bounds:=Rect2(foot-Vector2(sides.x,versus.headroom)*factor,Vector2(sides.x+sides.y,versus.headroom+versus.footroom)*factor)
				check(factor==versus.scale_factor and versus.get_global_rect().grow(1).encloses(bounds),"VS完整轮廓不得溢出或改变比例 "+str(pair))
				check(bounds.position.x>=previous_end and not bounds.intersects(versus.symbol.get_global_rect()),"VS双方及标志不可相交 "+str(pair))
				previous_end=bounds.end.x
	front.open("archive")
	await process_frame
	# 有真帧待机动画的条目放的是 anim-strip，没有的仍是 model-native；两者都算档案形象。
	var archive_models:=front.content.find_children("*","Sprite2D",true,false).filter(func(n):return n.texture!=null and (n.texture.resource_path.contains("model-native") or n.texture.resource_path.contains("anim-strip")))
	check(archive_models.size()==1 and not archive_models[0].flip_h,"档案单人保持原生朝右")
	front.queue_free();await process_frame
	var hud:=UfeBattleHUD.new();root.add_child(hud);await process_frame
	check(not hud.portraits[0].picture.flip_h and hud.portraits[1].picture.flip_h,"HUD右侧头像朝左")
	var sim:=UfeContentDatabase.match_for()
	var stage: Dictionary=UfeBattleStageCatalog.entries().back()
	hud.set_stage(stage.id)
	hud.show_pause(true)
	hud.update_match(sim,"",0,false,true)
	for frame in range(4):await process_frame
	check(hud.dimmer.visible and hud.pause_stage.texture.resource_path==stage.thumbnail and hud.pause_stage_name.text==stage.name,"暂停展示当前场景")
	for player in range(2):
		var face:=hud.pause_faces[player]
		check(face.flip_h==(player==1) and face.texture.resource_path==UfeFighterDisplay.feature_data(hud.portraits[player].fighter_id).portrait,"暂停大图与对局身份一致")
		check(hud.pause_stage.get_global_rect().encloses(face.get_global_rect()),"暂停大图不溢出舞台 "+str(player+1))
	hud.reset_display()
	check(not hud.dimmer.visible and not hud.has_overlay(),"再战应清除暂停遮罩")
	sim.finished=true;sim.winner=0
	sim.fighters[0].enter("victory");sim.fighters[1].enter("defeat")
	var view:=UfeSideView.new();view.bind_match(sim);root.add_child(view);view.update_view()
	check(not view.fighters[0].flip_h and view.fighters[1].flip_h,"胜负画面延用对局中的面对面朝向")
	print("UI_FACING "+("PASS" if failures.is_empty() else str(failures)))
	quit(0 if failures.is_empty() else 1)
